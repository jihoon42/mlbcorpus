#!/usr/bin/env python3
"""질문 1(말의 묶음은 기록원의 사건 분류와 같은가)의 숫자가 얼마나 버티는지 본다.

lex_network.py 는 캡션 공출현 네트워크의 커뮤니티가 사건 종류와 얼마나 겹치는지를 NMI 로 재고, 사건을 주인공(타자,
야수, 투수, 주자)으로 다시 묶었을 때의 NMI 와 견준다. 그 결과가 Louvain 을 한 번 돌린 것에 달려 있지 않은지,
그리고 주인공으로 묶은 것이 아무렇게나 묶은 것보다 나은지를 여기서 따로 잰다.

  1. seed 를 바꿔 여러 번 돌린다. 그래프와 노드 순서는 lex_network.graph_stats 와 같게 만든다(노드는 정렬해서 넣고
     엣지는 cooc_cap_en.csv 의 줄 순서대로 넣는다). seed 7 의 결과가 nodes_en.csv 의 comm_cap 과 같은지도 확인한다.
  2. 실행마다 묶음의 내용을 센다. 안타와 홈런의 표현이 한 묶음에 모이는지, 범타의 표현이 두 묶음으로 갈리는지,
     삼진의 표현이 범타의 둘째 묶음과 같은 묶음에 드는지.
  3. 사건 종류를 주인공 대신 아무렇게나 네 무리로 묶어 본다. 종류를 묶으면 정보는 줄기만 하므로(MI 는 늘 수 없다),
     묶은 뒤에 남는 몫(MI 묶음 / MI 사건)을 주인공 묶음과 아무 묶음에서 견준다. NMI 는 분모가 같이 줄어서 묶기만
     해도 오를 수 있으니 이 몫을 같이 봐야 한다.

만드는 것: data/tables/lex/q1_robust.json
사용:      python3 analysis/lex_q1_robust.py [--seeds 50] [--draws 20000]
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lexlib as X  # noqa: E402
from lex_network import ARENA  # noqa: E402

HITS = ("single", "double", "triple", "home_run")
BASE_SEED = 7  # lex_network.graph_stats 가 쓰는 seed


def build_graph(lex: Path):
    import networkx as nx

    e = pd.read_csv(lex / "cooc_cap_en.csv")
    G = nx.Graph()
    G.add_nodes_from(sorted(set(e.a) | set(e.b)))
    for a, b, c, s in e.itertuples(index=False):
        G.add_edge(a, b, weight=s, count=c)
    return G.subgraph(max(nx.connected_components(G), key=len)).copy()


def mi(table: np.ndarray) -> float:
    """분할표의 상호정보량 (자연로그)."""
    p = table / table.sum()
    r, c = p.sum(1, keepdims=True), p.sum(0, keepdims=True)
    nz = p > 0
    return float((p[nz] * np.log(p[nz] / (r @ c)[nz])).sum())


def entropy(v: np.ndarray) -> float:
    p = v[v > 0] / v.sum()
    return float(-(p * np.log(p)).sum())


def nmi_of(table: np.ndarray) -> float:
    h = (entropy(table.sum(1)) + entropy(table.sum(0))) / 2
    return mi(table) / h if h > 0 else 0.0


def one_run(giant, nd: pd.DataFrame, seed: int) -> tuple[dict, pd.DataFrame]:
    import community as louvain
    from sklearn.metrics import adjusted_mutual_info_score, normalized_mutual_info_score

    part = louvain.best_partition(giant, weight="weight", random_state=seed)
    q = nd[nd.key.isin(part)].copy()
    q["comm"] = q.key.map(part)
    sizes = Counter(part.values())
    big = q.comm.value_counts()
    q = q[q.comm.isin(big[big >= 20].index)]
    hit = q[q.top_event_cap.isin(HITS)].comm.value_counts()
    fo = q[q.top_event_cap == "field_out"].comm.value_counts()
    so = q[q.top_event_cap == "strikeout"].comm.value_counts()
    out = {
        "seed": seed, "communities": len(sizes), "modularity": round(louvain.modularity(part, giant, weight="weight"), 4),
        "big4": sorted(sizes.values(), reverse=True)[:4], "q_nodes": int(len(q)), "q_comms": int(q.comm.nunique()),
        "nmi_event": round(float(normalized_mutual_info_score(q.top_event_cap, q.comm)), 4),
        "nmi_arena": round(float(normalized_mutual_info_score(q.arena, q.comm)), 4),
        "ami_event": round(float(adjusted_mutual_info_score(q.top_event_cap, q.comm)), 4),
        "ami_arena": round(float(adjusted_mutual_info_score(q.arena, q.comm)), 4),
        "hits_n": int(hit.sum()), "hits_top": round(float(hit.iloc[0] / hit.sum()), 4),
        "fo_n": int(fo.sum()), "fo_top": round(float(fo.iloc[0] / fo.sum()), 4),
        "fo_second": round(float(fo.iloc[1] / fo.sum()), 4) if len(fo) > 1 else 0.0,
        "so_n": int(so.sum()), "so_top": round(float(so.iloc[0] / so.sum()), 4),
        # 삼진의 표현이 가장 많이 든 묶음이 범타의 첫째 묶음(수비)이 아니라 둘째 묶음인가
        "so_with_fo_second": bool(len(fo) > 1 and so.index[0] == fo.index[1]),
        "hits_apart_from_fo": bool(hit.index[0] != fo.index[0]),
    }
    return out, q


def grouping_test(q: pd.DataFrame, draws: int) -> dict:
    """사건 종류를 네 무리로 묶었을 때 남는 정보의 몫. 주인공 묶음과 아무 묶음을 견준다."""
    tab = pd.crosstab(q.top_event_cap, q.comm)
    events = list(tab.index)
    T = tab.to_numpy(dtype=float)
    arena = [ARENA.get(e, "run") for e in events]
    groups = sorted(set(arena))
    gi = np.array([groups.index(a) for a in arena])

    def merged(assign: np.ndarray, k: int) -> np.ndarray:
        M = np.zeros((k, T.shape[1]))
        np.add.at(M, assign, T)
        return M[M.sum(1) > 0]

    mi_event = mi(T)
    A = merged(gi, len(groups))
    kept = mi(A) / mi_event
    # 무리의 크기(사건 종류 수)를 주인공 묶음과 같게 두고 가능한 묶음을 모두 센다
    sizes = [int((gi == g).sum()) for g in range(len(groups))]
    idx = list(range(len(events)))
    same_kept, same_nmi = [], []
    def rec(rest: list, g: int, assign: np.ndarray):
        if g == len(sizes) - 1:
            a = assign.copy()
            a[rest] = g
            M = merged(a, len(sizes))
            same_kept.append(mi(M) / mi_event)
            same_nmi.append(nmi_of(M))
            return
        for comb in itertools.combinations(rest, sizes[g]):
            a = assign.copy()
            a[list(comb)] = g
            rec([i for i in rest if i not in comb], g + 1, a)
    n_same, left = 1, len(events)
    for s in sizes[:-1]:
        n_same *= math.comb(left, s)
        left -= s
    if n_same <= 400000:  # 너무 많으면 건너뛰고 아래의 아무 묶음만 본다
        rec(idx, 0, np.zeros(len(events), dtype=int))
    # 무리의 크기를 정하지 않고 사건 종류마다 무리를 아무렇게나 고른다 (네 무리가 모두 쓰인 것만)
    rng = random.Random(0)
    free_kept, free_nmi = [], []
    while len(free_kept) < draws:
        a = np.array([rng.randrange(4) for _ in events])
        if len(set(a.tolist())) < 4:
            continue
        M = merged(a, 4)
        free_kept.append(mi(M) / mi_event)
        free_nmi.append(nmi_of(M))

    def place(vals: list, x: float) -> dict:
        v = np.array(vals)
        return {"n": int(len(v)), "mean": round(float(v.mean()), 4), "median": round(float(np.median(v)), 4),
                "p95": round(float(np.percentile(v, 95)), 4), "max": round(float(v.max()), 4),
                "share_at_or_above": round(float((v >= x - 1e-12).mean()), 5)}

    return {
        "event_types": len(events), "groups": {g: [e for e, a in zip(events, arena) if a == g] for g in groups},
        "mi_event": round(mi_event, 4), "mi_arena": round(mi(A), 4), "kept_arena": round(kept, 4),
        "nmi_event": round(nmi_of(T), 4), "nmi_arena": round(nmi_of(A), 4),
        "same_sizes": {"kept": place(same_kept, kept), "nmi": place(same_nmi, nmi_of(A))} if same_kept else None,
        "free": {"kept": place(free_kept, kept), "nmi": place(free_nmi, nmi_of(A))},
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--seeds", type=int, default=50)
    ap.add_argument("--draws", type=int, default=20000)
    a = ap.parse_args()
    lex = X.lex_dir(a.root)
    nodes = pd.read_csv(lex / "nodes_en.csv")
    nodes["key"] = nodes.unit + "|" + nodes.cls
    nd = nodes[(nodes.spec_cap >= 0.5) & ((nodes.f_capt + nodes.f_capd) >= 50)].copy()
    nd["arena"] = nd.top_event_cap.map(ARENA).fillna("run")
    giant = build_graph(lex)

    base, q_base = one_run(giant, nd, BASE_SEED)
    import community as louvain

    part = louvain.best_partition(giant, weight="weight", random_state=BASE_SEED)
    ref = nodes[nodes.comm_cap.notna()].set_index("key").comm_cap.astype(int)
    same = sum(1 for k, c in part.items() if k in ref.index and ref[k] == c)
    runs = [one_run(giant, nd, s)[0] for s in range(a.seeds)]
    df = pd.DataFrame(runs)
    num = ["communities", "modularity", "q_nodes", "q_comms", "nmi_event", "nmi_arena", "ami_event", "ami_arena",
           "hits_top", "fo_top", "fo_second", "so_top"]
    summary = {c: {"mean": round(float(df[c].mean()), 4), "sd": round(float(df[c].std()), 4),
                   "min": round(float(df[c].min()), 4), "max": round(float(df[c].max()), 4)} for c in num}
    summary["nmi_gap"] = {"mean": round(float((df.nmi_arena - df.nmi_event).mean()), 4),
                          "min": round(float((df.nmi_arena - df.nmi_event).min()), 4),
                          "max": round(float((df.nmi_arena - df.nmi_event).max()), 4),
                          "runs_arena_higher": int((df.nmi_arena > df.nmi_event).sum())}
    summary["ami_gap"] = {"mean": round(float((df.ami_arena - df.ami_event).mean()), 4),
                          "min": round(float((df.ami_arena - df.ami_event).min()), 4),
                          "max": round(float((df.ami_arena - df.ami_event).max()), 4),
                          "runs_arena_higher": int((df.ami_arena > df.ami_event).sum())}
    summary["runs_so_with_fo_second"] = int(df.so_with_fo_second.sum())
    summary["runs_hits_apart_from_fo"] = int(df.hits_apart_from_fo.sum())
    summary["runs_fo_second_ge_15pct"] = int((df.fo_second >= 0.15).sum())
    out = {
        "graph": {"nodes": giant.number_of_nodes(), "edges": giant.number_of_edges()},
        "base_seed": BASE_SEED, "base_matches_nodes_csv": f"{same}/{len(part)}", "base": base,
        "seeds": a.seeds, "summary": summary, "grouping": grouping_test(q_base, a.draws), "runs": runs,
    }
    (lex / "q1_robust.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("그래프", out["graph"], "| seed 7 이 nodes_en.csv 와 같은 노드", out["base_matches_nodes_csv"])
    print("기준 실행", {k: v for k, v in base.items() if k != "seed"})
    for c in num:
        print(f"  {c:12s}", summary[c])
    print("  NMI 차이(주인공 - 사건)", summary["nmi_gap"], "| AMI 차이", summary["ami_gap"])
    print("  삼진이 범타의 둘째 묶음과 같은 실행", summary["runs_so_with_fo_second"], "/", a.seeds,
          "| 안타와 범타가 다른 묶음", summary["runs_hits_apart_from_fo"], "| 범타의 둘째 묶음이 15% 이상", summary["runs_fo_second_ge_15pct"])
    g = out["grouping"]
    print("묶음 실험: 사건", g["event_types"], "종 | 남는 정보의 몫(주인공)", g["kept_arena"], "| NMI 사건", g["nmi_event"], "주인공", g["nmi_arena"])
    print("  같은 크기의 모든 묶음", g["same_sizes"])
    print("  아무 묶음", g["free"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
