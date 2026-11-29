#!/usr/bin/env python3
"""캡션 표현 네트워크를 브라우저에서 움직여 볼 수 있는 페이지 하나로 만든다.

그림 3(lex_figs.py)은 묶음마다 자주 나오는 표현 70개만 그린 정지 그림이다. 여기서는 네트워크에 든 표현을 모두 놓고,
표현을 찾거나 눌러서 이웃을 보고, 장면을 골라 그 장면의 표현이 어느 묶음에 있는지 볼 수 있게 한다. 큰 묶음 넷의
자리는 그림 3과 같다(왼쪽 위 타격·득점, 오른쪽 위 수비, 왼쪽 아래 투구·마무리, 오른쪽 아래 주루·판정).

페이지는 파일 하나다. 자료와 코드가 그 안에 들어 있고 바깥으로 나가는 요청이 없어서 더블클릭으로 열린다. 들어가는
것은 표현, 통계, 한국어 뜻뿐이고 문장 원문은 들어가지 않는다.

  1. 자리. 묶음마다 따로 spring_layout 을 돌리고(그림 3과 같은 방식), 원이 고르게 차도록 가운데에서의 거리를 다시
     매긴 뒤 겹친 점만 조금 밀어 뗀다. 노드를 넣는 순서를 고정해서 같은 기계에서는 실행할 때마다 같은 파일이 나온다. 기계가 바뀌면 소수 끝자리가
     달라져 자리가 조금 다를 수 있다. 자리는 분석 결과가 아니라 처음 열 때의 배치다.
  2. 확인. 표현과 선의 수가 net_en.json 과 같은지, '한 사건에 절반 이상 쓰이는 표현'을 묶음별로 센 표가
     net_en.json 의 q1.table_event 와 같은지 본다. 페이지가 보여 주는 숫자가 그림 3의 숫자와 같아야 하기 때문이다.
     다르면 파일을 쓰지 않고 멈춘다.

읽는 것:   data/tables/lex/nodes_en.csv, cooc_cap_en.csv, net_en.json, web/lexicon.json (한국어 뜻, 글에 나오는 꼴,
           사건의 한국어 이름), analysis/lex_net_page.html (페이지의 틀)
만드는 것: docs/figs/lexnet/net_cap_en.html (LEX_FIG_OUT=폴더 를 주면 그 폴더에 쓴다)
사용:      python3 analysis/lex_net_html.py
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lex_network import ARENA  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LEX = ROOT / "data" / "tables" / "lex"
OUT = Path(os.environ["LEX_FIG_OUT"]).resolve() if os.environ.get("LEX_FIG_OUT") else ROOT / "docs" / "figs" / "lexnet"
PAGE = Path(__file__).resolve().parent / "lex_net_page.html"

CLS = ("V", "N", "M")
# 큰 묶음 넷의 이름과 자리 (화면 좌표라 y 는 아래로 갈수록 커진다). 그림 3과 같은 배치다
SPOTS = {"타격·득점": (-1, -1), "수비": (1, -1), "투구·마무리": (-1, 1), "주루·판정": (1, 1)}
REST = "그 밖"
# web/lexicon.json 의 events 에 이름이 없는 사건
EVENT_KO_MORE = {"caught_stealing_home": "홈 도루 실패", "caught_stealing_3b": "3루 도루 실패", "pickoff_2b": "2루 견제사",
                 "pickoff_3b": "3루 견제사", "stolen_base_2b": "2루 도루", "stolen_base_3b": "3루 도루",
                 "stolen_base_home": "홈 도루", "wild_pitch": "폭투", "passed_ball": "포일", "balk": "보크"}


def name_groups(nd: pd.DataFrame, summary: dict) -> dict:
    """큰 묶음 넷에 이름을 붙인다. lex_figs.fig3 과 같은 규칙이다. 투구, 타격, 수비 차례로 그 주인공의 표현이
    가장 많이 든 묶음을 고르고, 남은 하나가 주루·판정이다."""
    arena = pd.DataFrame(summary["q1"]["table_arena"]).fillna(0)
    arena.index = arena.index.astype(int)
    big = nd.comm_cap.value_counts().index[:4].astype(int).tolist()
    names, left = {}, list(big)
    for label, col in (("투구·마무리", "pitch"), ("타격·득점", "bat"), ("수비", "field")):
        c = max(left, key=lambda k: arena.loc[k, col] if k in arena.index else 0)
        names[c] = label
        left.remove(c)
    names[left[0]] = "주루·판정"
    return names


def radius(f: float) -> float:
    """점의 반지름. 그림 3처럼 점의 넓이가 빈도의 제곱근을 따라 커진다."""
    return 1.25 * math.sqrt((26 + 7.0 * math.sqrt(f) / 3) / math.pi)


def place(keys: list, edges: list, big_r: float) -> dict:
    """한 묶음의 표현을 반지름 big_r 인 원에 놓는다. 묶음 안에서 NPMI 0.10 이상인 쌍이 서로 당긴다."""
    import networkx as nx

    names = sorted(keys)  # 넣는 순서를 고정한다. spring_layout 은 seed 가 같아도 이 순서에 따라 다른 배치를 낸다
    if len(names) == 1:
        return {names[0]: (0.0, 0.0)}
    inside = set(names)
    H = nx.Graph()
    H.add_nodes_from(names)
    for a, b, sc in edges:
        if a in inside and b in inside and sc >= 0.10:
            H.add_edge(a, b, weight=sc)
    p = nx.spring_layout(H, weight="weight", k=2.6 / math.sqrt(len(H)), iterations=300, seed=5)
    arr = np.array([p[n] for n in names], dtype=float)
    arr = arr - np.median(arr, 0)
    # spring_layout 은 이웃이 많은 표현을 가운데에 빽빽이 몰아 놓는다. 표현이 수백 개면 가운데는 읽을 수 없고 바깥은 빈다.
    # 그래서 방향과 가운데에서 가까운 순서는 그대로 두고, 원이 고르게 차도록 거리만 다시 매긴다
    r = np.hypot(arr[:, 0], arr[:, 1])
    th = np.arctan2(arr[:, 1], arr[:, 0])
    rank = np.argsort(np.argsort(r, kind="stable"), kind="stable")
    rr = np.sqrt((rank + 0.5) / len(names)) * big_r
    return {n: (float(d * math.cos(t)), float(d * math.sin(t))) for n, d, t in zip(names, rr, th)}


def spread(pts: np.ndarray, rad: np.ndarray, pad: float = 1.5, rounds: int = 150) -> np.ndarray:
    """겹친 점을 조금씩 밀어 뗀다. 난수 없이 계산해서 결과가 늘 같다."""
    pts = pts.copy()
    ang = np.arange(len(pts)) * 2.399963229728653  # 자리가 똑같은 두 점은 밀 방향이 없으니 번호에 따라 아주 조금 옮겨 놓고 시작한다
    pts += np.c_[np.cos(ang), np.sin(ang)] * 0.01
    need = rad[:, None] + rad[None, :] + pad
    for _ in range(rounds):
        d = pts[:, None, :] - pts[None, :, :]
        dist = np.hypot(d[..., 0], d[..., 1])
        np.fill_diagonal(dist, np.inf)
        over = np.clip(need - dist, 0, None)
        if not (over > 0).any():
            break
        pts += ((d / dist[..., None]) * (over[..., None] * 0.5)).sum(1) * 0.6
    return pts


def build() -> dict:
    nodes = pd.read_csv(LEX / "nodes_en.csv")
    cooc = pd.read_csv(LEX / "cooc_cap_en.csv")
    summary = json.loads((LEX / "net_en.json").read_text(encoding="utf-8"))
    lexicon = json.loads((ROOT / "web" / "lexicon.json").read_text(encoding="utf-8"))
    units = lexicon["en"]["units"]

    nd = nodes[nodes.comm_cap.notna()].copy()  # 가장 큰 연결 성분에 든 표현. lex_network 가 묶음을 붙인 것이 이 표현들이다
    nd["key"] = nd.unit + "|" + nd.cls
    nd["f"] = (nd.f_capt + nd.f_capd).astype(int)
    nd["comm"] = nd.comm_cap.astype(int)
    inside = set(nd.key)
    ed = cooc[cooc.a.isin(inside) & cooc.b.isin(inside)]
    st = summary["cooc_cap"]
    if len(nd) != st["giant_nodes"] or len(ed) != st["giant_edges"]:
        raise SystemExit(f"표현 {len(nd)}개, 선 {len(ed)}개가 net_en.json 의 {st['giant_nodes']}개, {st['giant_edges']}개와 다르다. 멈춘다.")

    # 묶음. 큰 넷은 이름을 붙이고 나머지는 '그 밖'으로 모은다
    names = name_groups(nd, summary)
    nd["gname"] = nd.comm.map(names).fillna(REST)
    order = [n for n in list(SPOTS) + [REST] if n in set(nd.gname)]
    nd["g"] = nd.gname.map({n: i for i, n in enumerate(order)})

    # 장면과 묶음을 견줄 때 세는 표현. lex_network 의 질문 1과 같은 기준이다: 한 사건에 절반 이상 쓰이고 50번 이상
    # 나온 표현 가운데, 그런 표현이 20개 이상 든 묶음의 것. 이렇게 센 표가 net_en.json 과 같아야 한다
    strong = nd[(nd.spec_cap >= 0.5) & (nd.f >= 50)]
    per_comm = strong.comm.value_counts()
    strong = strong[strong.comm.isin(per_comm[per_comm >= 20].index)]
    nd["q"] = nd.key.isin(set(strong.key)).astype(int)
    mine ={ev: {int(c): int(v) for c, v in col.items() if v} for ev, col in pd.crosstab(strong.comm, strong.top_event_cap).to_dict().items()}
    ref = {ev: {int(c): int(v) for c, v in col.items() if v} for ev, col in summary["q1"]["table_event"].items()}
    if mine != ref or len(strong) != summary["q1"]["nodes"]:
        raise SystemExit("사건과 묶음의 표가 net_en.json 의 q1.table_event 와 다르다. 멈춘다.")

    # 자리
    triples = list(zip(ed.a, ed.b, ed.npmi))
    members = {c: sorted(sub.key) for c, sub in nd.groupby("comm")}
    big_r = {c: 30 * math.sqrt(len(members[c])) for c in members}  # 원의 넓이가 표현의 수를 따라 커진다
    widest = max(big_r[c] for c in names)
    reach_x, reach_y = widest + 45, widest + 75  # 큰 묶음의 중심이 가운데에서 떨어진 거리. 위아래는 묶음의 이름을 적을 틈을 더 둔다
    centers = {c: (SPOTS[names[c]][0] * reach_x, SPOTS[names[c]][1] * reach_y) for c in names}
    rest = sorted((c for c in members if c not in names), key=lambda c: (-len(members[c]), c))
    if rest:  # 작은 묶음은 오른쪽에 세로로 늘어놓는다
        col_x = reach_x + widest + 90 + max(big_r[c] for c in rest)
        y = -reach_y - widest * 0.8
        for c in rest:
            y += big_r[c]
            centers[c] = (col_x, y)
            y += big_r[c] + 70
    pos = {}
    for c in sorted(members):
        for k, (x, y) in place(members[c], triples, big_r[c]).items():
            pos[k] = (centers[c][0] + x, centers[c][1] + y)

    nd = nd.sort_values(["g", "f", "key"], ascending=[True, False, True]).reset_index(drop=True)
    rad = np.array([radius(f) for f in nd.f])
    pts = spread(np.array([pos[k] for k in nd.key]), rad)
    nd["x"], nd["y"], nd["r"] = pts[:, 0], pts[:, 1], rad
    idx = {k: i for i, k in enumerate(nd.key)}

    # 사건. 표현이 많은 사건부터 놓는다
    ev_ko = {**lexicon.get("events", {}), **EVENT_KO_MORE}
    n_strong = nd[nd.q == 1].top_event_cap.value_counts()
    ev_keys = sorted(nd.top_event_cap.dropna().unique(), key=lambda e: (-int(n_strong.get(e, 0)), e))
    events = [{"key": e, "ko": ev_ko.get(e, e.replace("_", " ")), "arena": ARENA.get(e, "run"), "n": int(n_strong.get(e, 0))} for e in ev_keys]
    ev_idx = {e: i for i, e in enumerate(ev_keys)}

    out_nodes = []
    for r in nd.itertuples(index=False):
        u = units.get(r.key, {})
        forms = sorted({f.lower() for f in u.get("fm", [])} - {r.unit.lower()})
        has_ev = isinstance(r.top_event_cap, str)
        out_nodes.append([r.unit, CLS.index(r.cls), int(r.g), int(r.f), int(round(r.x)), int(round(r.y)), int(round(r.r * 10)),
                          ev_idx[r.top_event_cap] if has_ev else -1, int(round(r.spec_cap * 1000)) if has_ev else 0,
                          u.get("ko", ""), forms, int(r.q)])
    out_edges = sorted((min(idx[a], idx[b]), max(idx[a], idx[b]), int(round(sc * 10000)), int(cnt))  # NPMI 는 표의 소수 넷째 자리까지
                       for a, b, cnt, sc in ed.itertuples(index=False))

    groups, pad = [], 26
    for gi, gname in enumerate(order):
        sub = nd[nd.g == gi]
        x0, y0 = float((sub.x - sub.r).min()), float((sub.y - sub.r).min())
        x1, y1 = float((sub.x + sub.r).max()), float((sub.y + sub.r).max())
        groups.append({"name": gname, "n": int(len(sub)), "rest": int(gname == REST), "tx": int(round((x0 + x1) / 2)),
                       "ty": int(round(y0 - 30)), "box": [int(x0 - pad), int(y0 - 60), int(x1 + pad), int(y1 + pad)]})
    box = [min(g["box"][0] for g in groups), min(g["box"][1] for g in groups),
           max(g["box"][2] for g in groups), max(g["box"][3] for g in groups)]
    q = summary["q1"]
    meta = {"nodes": len(out_nodes), "edges": len(out_edges), "communities": int(st["communities"]),
            "modularity": st["modularity"], "avg_degree": st["avg_degree"], "avg_clustering": st["avg_clustering"],
            "capt": int(summary["rows"]["capt"]), "capd": int(summary["rows"]["capd"]), "holdout": summary["holdout_from"],
            "min_count": int(ed["count"].min()), "min_npmi": round(float(ed.npmi.min()), 2),
            "nmi_event": q["nmi_event"], "nmi_arena": q["nmi_arena"], "strong": int(q["nodes"])}
    return {"meta": meta, "groups": groups, "events": events, "box": box, "nodes": out_nodes, "edges": out_edges}


def main() -> int:
    data = build()
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = PAGE.read_text(encoding="utf-8")
    if page.count("__DATA__") != 1:
        raise SystemExit(f"{PAGE.name} 에 __DATA__ 가 한 번만 있어야 한다.")
    OUT.mkdir(parents=True, exist_ok=True)
    dst = OUT / "net_cap_en.html"
    dst.write_text(page.replace("__DATA__", blob), encoding="utf-8")
    m = data["meta"]
    print(f"표현 {m['nodes']}개, 선 {m['edges']}개, 묶음 {m['communities']}개 -> {dst} ({dst.stat().st_size:,} bytes)")
    print("묶음:", ", ".join(f"{g['name']} {g['n']}" for g in data["groups"]))
    print("한국어 뜻이 붙은 표현:", sum(1 for n in data["nodes"] if n[9]))
    missing = [e["key"] for e in data["events"] if e["ko"] == e["key"].replace("_", " ")]
    if missing:
        print("한국어 이름이 없는 사건:", ", ".join(missing))
    return 0


if __name__ == "__main__":
    sys.exit(main())
