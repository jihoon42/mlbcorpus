#!/usr/bin/env python3
"""KBO 자막 예비 분석의 그림. lex_kbo.py 가 만든 표(data/tables/kbo/)를 읽는다. 색과 글꼴은 lex_figs.py 를 따른다.

출력  docs/talk-1214/kbo_network.png   (LEX_FIG_OUT 을 주면 그 폴더)
사용:  python analysis/lex_kbo_figs.py
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lex_figs as F  # noqa: E402

import matplotlib.pyplot as plt  # noqa: E402
import networkx as nx  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
KBO = ROOT / "data" / "tables" / "kbo"
OUT = Path(os.environ["LEX_FIG_OUT"]).resolve() if os.environ.get("LEX_FIG_OUT") else ROOT / "docs" / "talk-1214"
# 묶음의 이름은 내용을 보고 붙인 것이다. 이 말이 든 묶음에 그 이름을 준다 (묶음 번호는 실행 조건에 따라 달라질 수 있어서)
ANCHORS = [("타구|N", "타구와 수비"), ("삼진|N", "삼진과 카운트"), ("주자|N", "주자와 득점"), ("타석|N", "타석의 승부와 출루"),
           ("시즌|N", "기록과 시즌"), ("선수|N", "해설의 평가 말"), ("마운드|N", "투수 교체")]


def main() -> int:
    F.setup_font()
    OUT.mkdir(parents=True, exist_ok=True)
    nodes = pd.read_csv(KBO / "kbo_nodes.csv")
    edges = pd.read_csv(KBO / "kbo_cooc.csv")
    info = json.loads((KBO / "kbo_summary.json").read_text(encoding="utf-8"))["network"]
    comm = dict(zip(nodes.unit, nodes.comm))
    freq = dict(zip(nodes.unit, nodes.freq))
    names = {}
    for unit, label in ANCHORS:
        c = comm.get(unit)
        if c is not None and c not in names:
            names[c] = label
    big = [c for c in sorted(set(nodes.comm)) if (nodes.comm == c).sum() >= 10][:7]
    cols, rows = 4, 2
    fig, ax = plt.subplots(figsize=(16, 9))
    fig.subplots_adjust(left=0.005, right=0.995, top=0.87, bottom=0.01)
    col = {"V": F.C1, "N": F.C2, "M": F.C3}
    for i, c in enumerate(big):
        cx, cy = (i % cols) * 2.5, -(i // cols) * 2.42
        sub = nodes[nodes.comm == c].sort_values(["freq", "unit"], ascending=[False, True]).head(28)
        keys = sub.unit.tolist()
        H = nx.Graph()
        H.add_nodes_from(sorted(keys))          # 넣는 순서를 고정한다 (lex_figs.fig3 과 같은 까닭)
        kset = set(keys)
        for a, b, cnt, w in edges.itertuples(index=False):
            if a in kset and b in kset and w >= 0.08:
                H.add_edge(a, b, weight=w)
        pos = nx.spring_layout(H, weight="weight", k=2.9 / math.sqrt(len(H)), iterations=400, seed=5)
        arr = np.array([pos[k] for k in sorted(keys)])
        arr = arr - np.median(arr, 0)
        arr = np.clip(arr / (np.percentile(np.abs(arr), 90, axis=0) + 1e-9) * 0.78, -1.0, 1.0)
        # 가운데에 몰린 점을 편다: 자리의 순위를 고르게 편 값과 반씩 섞는다 (가까운 것끼리 가깝다는 것만 남는다)
        rank = np.argsort(np.argsort(arr, axis=0), axis=0) / max(len(arr) - 1, 1) * 2 - 1
        arr = 0.45 * arr + 0.55 * rank * 0.95
        xy = {k: (cx + v[0] * 1.02, cy + v[1] * 0.86) for k, v in zip(sorted(keys), arr)}
        for a, b in H.edges():
            ax.plot([xy[a][0], xy[b][0]], [xy[a][1], xy[b][1]], color=F.AXIS, lw=0.5, alpha=0.55, zorder=2)
        for cls in ("V", "N", "M"):
            ns = [k for k in keys if k.endswith("|" + cls)]
            ax.scatter([xy[k][0] for k in ns], [xy[k][1] for k in ns], s=[30 + 9.0 * math.sqrt(freq[k]) for k in ns],
                       color=col[cls], edgecolors=F.SURFACE, linewidths=1.1, zorder=4)
        placed = []
        for k in keys[:13]:                      # 자주 나온 말부터 이름을 적되, 먼저 적은 이름과 겹치면 건너뛴다
            x, y = xy[k][0], xy[k][1] + 0.095
            w = 0.062 * len(k.split("|")[0]) + 0.05
            if any(abs(x - px) < (w + pw) and abs(y - py) < 0.15 for px, py, pw in placed):
                continue
            placed.append((x, y, w))
            ax.text(x, y, k.split("|")[0], ha="center", va="bottom", fontsize=11, color=F.INK, zorder=6,
                    bbox=dict(boxstyle="round,pad=0.12", fc=F.SURFACE, ec="none", alpha=0.8))
        ax.text(cx - 1.12, cy + 1.13, names.get(c, "그 밖"), fontsize=14.5, fontweight="bold", color=F.INK, va="bottom")
        ax.text(cx - 1.12, cy + 1.115, f"표현 {int((nodes.comm == c).sum())}개", fontsize=10, color=F.MUTED, va="top")
    # 여덟째 칸: 숫자와 읽는 법
    bx, by = 3 * 2.5 - 1.12, -2.42 + 1.13
    lines = [("한국어 중계 자막의 네트워크", 14.5, "bold", F.INK),
             (f"표현 {info['nodes']}개, 선 {info['edges']:,}개", 12, "normal", F.INK2),
             (f"평균 연결 수 {info['avg_degree']}, 군집 계수 {info['avg_clustering']}", 12, "normal", F.INK2),
             (f"모듈성 {info['modularity']} (Louvain)", 12, "normal", F.INK2),
             ("", 6, "normal", F.INK2),
             ("점: 자막에 20줄 이상 나온 말", 11, "normal", F.MUTED),
             ("선: 이어진 두 줄에 우연보다 자주 함께", 11, "normal", F.MUTED),
             ("     (8번 이상, NPMI 0.05 이상)", 11, "normal", F.MUTED),
             ("묶음마다 자주 나온 말 28개만 그렸다", 11, "normal", F.MUTED),
             ("묶음 이름은 내용을 보고 붙였다", 11, "normal", F.MUTED)]
    y = by
    for text, size, weight, color in lines:
        ax.text(bx, y, text, fontsize=size, fontweight=weight, color=color, va="top")
        y -= 0.115 + size * 0.0085
    from matplotlib.lines import Line2D
    ax.legend(handles=[Line2D([], [], marker="o", ls="", ms=9, color=col[c_], label=lab) for c_, lab in (("V", "동사·형용사"), ("N", "명사"), ("M", "부사"))],
              loc="lower right", bbox_to_anchor=(0.995, 0.02), frameon=False, fontsize=11, handletextpad=0.2, borderaxespad=0.2)
    ax.set_xlim(-1.3, 3 * 2.5 + 1.3)
    ax.set_ylim(-2.42 - 1.12, 1.42)
    ax.axis("off")
    F.titled(fig, "한국어 중계의 말도 장면을 따라 묶인다",
             f"KBO 하이라이트 영상 {info.get('videos', 53)}편의 자동 자막 {info['lines']:,}줄. 형태소 분석(Kiwi)으로 내용어를 뽑아 공출현 네트워크를 만들고 Louvain 으로 묶었다. 예비 결과.",
             y=0.985, dy=0.05)
    fig.savefig(OUT / "kbo_network.png", dpi=160)
    plt.close(fig)
    print("wrote", OUT / "kbo_network.png", "| 묶음 이름", names)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
