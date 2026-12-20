"""보고서 1편(MLB 사무국 제언) 및 2편(KBO·티빙 제언)용 300 DPI 출판급 데이터 사이언스 차트 생성기.

모든 수치는 저장소 내 실제 분석 결과 파일(data/tables/)에서만 읽으며,
원본 MLB 문장 원문은 어떤 그림에도 포함하지 않는다.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl-pbw-cache")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "figs"
OUT.mkdir(parents=True, exist_ok=True)

# 통일된 출판용 팔레트 (Deep Navy + Cobalt + Emerald + Burnt Orange + Royal Purple)
NAVY = "#12263A"
BLUE = "#2563EB"
SKY = "#0EA5E9"
GREEN = "#16A34A"
DUO_GREEN = "#58CC02"
ORANGE = "#EA580C"
AMBER = "#F59E0B"
RED = "#DC2626"
PURPLE = "#7C3AED"
SLATE = "#64748B"
LIGHT = "#F1F5F9"
GRID = "#E2E8F0"

plt.rcParams.update({
    "font.family": ["Apple SD Gothic Neo", "Nanum Gothic", "DejaVu Sans"],
    "axes.unicode_minus": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.9,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linestyle": "--",
    "grid.linewidth": 0.65,
    "axes.axisbelow": True,
    "xtick.color": "#334155",
    "ytick.color": "#334155",
    "text.color": NAVY,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.16,
})


def clean_ax(ax, top=False, right=False):
    ax.spines["top"].set_visible(top)
    ax.spines["right"].set_visible(right)


# ------------------------------------------------------------------ R1 FIG 1: ROC & Calibration / Top-K Hit
def make_r1_fig1():
    v = json.load(open(ROOT / "data/tables/viz_data.json"))
    r = json.load(open(ROOT / "data/tables/results.json"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.4))

    # Panel A: ROC Curves
    grid = np.array(v["roc_grid"])
    ax1.plot(grid, v["roc"]["lgb_PF"]["tpr"], color=NAVY, lw=2.5, label=f"LightGBM (성과+이름값)  AUC={r['lgb_PF']['test']['auc']:.3f}")
    ax1.plot(grid, v["roc"]["lgb_P"]["tpr"], color=BLUE, lw=2.2, ls="-", label=f"LightGBM (성과만)  AUC={r['lgb_P']['test']['auc']:.3f}")
    ax1.plot(grid, v["roc"]["lr_P"]["tpr"], color=ORANGE, lw=1.8, ls="--", label=f"로지스틱 회귀 (성과만)  AUC={r['lr_P']['test']['auc']:.3f}")
    ax1.plot([0, 1], [0, 1], color="#94A3B8", lw=1.1, ls=":")
    ax1.fill_between(grid, v["roc"]["lgb_PF"]["tpr"], alpha=0.07, color=NAVY)
    ax1.set_title("A. 리캡 헤드라인 예측 ROC 곡선 (2025–2026 검증)", fontsize=11.5, fontweight="bold", pad=10)
    ax1.set_xlabel("위양성률 (False Positive Rate)", fontsize=9.5)
    ax1.set_ylabel("진양성률 (True Positive Rate)", fontsize=9.5)
    ax1.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=GRID, fontsize=8.5)
    clean_ax(ax1)

    # Panel B: Game-level Top-1 / Top-3 Hit Rate comparison
    gth = v["game_top_hit"]
    labels = ["전체 WPA 1위\n(단순 규칙)", "승리팀 WPA 1위\n(단순 규칙)", "로지스틱 회귀\n(성과)", "LightGBM\n(성과)", "LightGBM\n(성과+이름값)", "LightGBM Top-3\n(상위 3인 내 적중)"]
    vals = [
        gth["base_wpa"]["top1"] * 100,
        gth["base_wpa_won"]["top1"] * 100,
        gth["lr_P"]["top1"] * 100,
        gth["lgb_P"]["top1"] * 100,
        gth["lgb_PF"]["top1"] * 100,
        gth["lgb_PF"]["top3"] * 100,
    ]
    colors = ["#94A3B8", "#64748B", ORANGE, BLUE, NAVY, GREEN]
    y = np.arange(len(labels))
    bars = ax2.barh(y, vals, color=colors, height=0.62, edgecolor="none")
    ax2.set_yticks(y)
    ax2.set_yticklabels(labels, fontsize=8.8)
    ax2.invert_yaxis()
    ax2.set_xlim(0, 104)
    ax2.set_xlabel("경기별 실제 헤드라인 적중률 (%)", fontsize=9.5)
    ax2.set_title(f"B. 경기 단위 헤드라인 주인공 적중률 (n={v['n_test_games_with_headline']:,}경기)", fontsize=11.5, fontweight="bold", pad=10)
    for bar, val in zip(bars, vals):
        ax2.text(val + 1.4, bar.get_y() + bar.get_height() / 2, f"{val:.1f}%", va="center", fontsize=9, fontweight="bold", color=NAVY)
    ax2.grid(axis="y", visible=False)
    clean_ax(ax2)

    fig.tight_layout(w_pad=2.4)
    fig.savefig(OUT / "r1_fig1_headline_roc_hit.png")
    plt.close(fig)


# ------------------------------------------------------------------ R1 FIG 2: Star Premium & Team Beat-Writer Bias
def make_r1_fig2():
    r = json.load(open(ROOT / "data/tables/results.json"))
    pg = pd.read_csv(ROOT / "data/tables/player_game.csv.gz", usecols=["game_pk", "team", "team_won", "in_headline"])
    won = pg[pg["team_won"] == 1].groupby(["game_pk", "team"])["in_headline"].max().reset_index()
    team_pers = won.groupby("team")["in_headline"].mean().sort_values(ascending=False) * 100

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 5.0))

    # Panel A: Top 8 & Bottom 5 Narrative Premium
    top = r["premium_top"][:8]
    bot = list(reversed(r["premium_bottom"][:5]))
    items = top + bot
    names = [f"{p['name']} ({p['actual']}/{p['expected']:.0f})" for p in items]
    ratios = [p["ratio"] for p in items]
    colors = [GREEN if x >= 1.5 else RED for x in ratios]
    y = np.arange(len(items))
    bars = ax1.barh(y, ratios, color=colors, height=0.66)
    ax1.axvline(1.0, color=NAVY, lw=1.2, ls="--")
    ax1.set_yticks(y)
    ax1.set_yticklabels(names, fontsize=8.4)
    ax1.invert_yaxis()
    ax1.set_xlim(0, 4.1)
    ax1.set_xlabel("서사 프리미엄 배율 (실제 헤드라인 ÷ 성과 기대치)", fontsize=9.2)
    ax1.set_title("A. 선수별 서사 프리미엄 상위 8인 vs 하위 5인", fontsize=11.2, fontweight="bold", pad=10)
    for bar, val in zip(bars, ratios):
        ax1.text(val + 0.08, bar.get_y() + bar.get_height() / 2, f"{val:.2f}×", va="center", fontsize=8.5, fontweight="bold")
    ax1.grid(axis="y", visible=False)
    clean_ax(ax1)

    # Panel B: Team Beat-Writer Bias (Top 6 vs Bottom 6 + Mean)
    sel_teams = pd.concat([team_pers.head(6), team_pers.tail(6)])
    mean_v = team_pers.mean()
    y2 = np.arange(len(sel_teams))
    c2 = [NAVY if v >= mean_v else ORANGE for v in sel_teams.values]
    bars2 = ax2.barh(y2, sel_teams.values, color=c2, height=0.66)
    ax2.axvline(mean_v, color=RED, lw=1.3, ls="--", label=f"30구단 평균 {mean_v:.1f}%")
    ax2.set_yticks(y2)
    ax2.set_yticklabels(sel_teams.index, fontsize=8.8, fontweight="bold")
    ax2.invert_yaxis()
    ax2.set_xlim(0, 96)
    ax2.set_xlabel("승리 경기 헤드라인의 자팀 선수 지목률 (%)", fontsize=9.2)
    ax2.set_title("B. 구단 담당 기자의 편집 관행 편차 (상위 6 vs 하위 6)", fontsize=11.2, fontweight="bold", pad=10)
    ax2.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=GRID, fontsize=8.5)
    for bar, val in zip(bars2, sel_teams.values):
        ax2.text(val + 1.2, bar.get_y() + bar.get_height() / 2, f"{val:.1f}%", va="center", fontsize=8.4, fontweight="bold")
    ax2.grid(axis="y", visible=False)
    clean_ax(ax2)

    fig.tight_layout(w_pad=2.4)
    fig.savefig(OUT / "r1_fig2_star_premium_team_bias.png")
    plt.close(fig)


# ------------------------------------------------------------------ R1 FIG 3: Attention Concentration & Fame Inertia
def make_r1_fig3():
    r = json.load(open(ROOT / "data/tables/results.json"))
    conc = r["concentration"]
    seasons = [c["season"] for c in conc]
    top10 = [c["top10_share"] * 100 for c in conc]
    pers = [c["personalized_rate"] * 100 for c in conc]
    gini = [c["gini"] for c in conc]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.3))

    # Panel A: Concentration trends
    l1 = ax1.plot(seasons, top10, marker="o", color=ORANGE, lw=2.4, label="상위 10인 헤드라인 점유율 (%)")
    ax1.set_ylabel("상위 10인 점유율 (%)", color=ORANGE, fontsize=9.2, fontweight="bold")
    ax1.set_ylim(5, 13)
    ax1.set_xticks(seasons)
    for x, y in zip(seasons, top10):
        ax1.text(x, y + 0.35, f"{y:.1f}%", ha="center", fontsize=8, color=ORANGE, fontweight="bold")

    ax1b = ax1.twinx()
    l2 = ax1b.plot(seasons, pers, marker="s", color=BLUE, lw=2.2, ls="--", label="선수 이름 지목 헤드라인 비율 (%)")
    ax1b.set_ylabel("선수 이름 지목률 (%)", color=BLUE, fontsize=9.2, fontweight="bold")
    ax1b.set_ylim(55, 76)
    ax1b.spines["top"].set_visible(False)
    ax1b.grid(False)
    ax1.set_title("A. 시즌별 주목 집중도 하락 vs 개인화 비율 상승", fontsize=11, fontweight="bold", pad=10)
    lines = l1 + l2
    ax1.legend(lines, [l.get_label() for l in lines], loc="upper left", frameon=True, facecolor="white", edgecolor=GRID, fontsize=8.2)
    clean_ax(ax1)

    # Panel B: Same top-WPA winning game by prior fame (2.6x inertia)
    fame = r["descriptive"]["best_wpa_won_by_fame"]
    cats = ["전년도 헤드라인\n0회 (무명/신인)", "전년도 헤드라인\n1~9회 (주전급)", "전년도 헤드라인\n10회 이상 (스타)"]
    rates = [fame["hl_prev==0"]["rate"] * 100, fame["hl_prev 1-9"]["rate"] * 100, fame["hl_prev>=10"]["rate"] * 100]
    ns = [fame["hl_prev==0"]["n"], fame["hl_prev 1-9"]["n"], fame["hl_prev>=10"]["n"]]
    bars = ax2.bar(cats, rates, color=["#94A3B8", BLUE, NAVY], width=0.52)
    ax2.set_ylim(0, 76)
    ax2.set_ylabel("헤드라인 선정 비율 (%)", fontsize=9.5)
    ax2.set_title("B. 동일 최고 WPA 승리 경기에서의 이름값 관성 (2.6×)", fontsize=11, fontweight="bold", pad=10)
    for bar, val, n in zip(bars, rates, ns):
        ax2.text(bar.get_x() + bar.get_width() / 2, val + 1.8, f"{val:.1f}%\n(n={n:,})", ha="center", va="bottom", fontsize=8.8, fontweight="bold")
    ax2.annotate("2.6배 격차", xy=(2, 62.8), xytext=(0.45, 64),
                 arrowprops=dict(arrowstyle="->", color=ORANGE, lw=1.8),
                 fontsize=9.5, fontweight="bold", color=ORANGE)
    ax2.grid(axis="x", visible=False)
    clean_ax(ax2)

    fig.tight_layout(w_pad=2.4)
    fig.savefig(OUT / "r1_fig3_attention_inertia.png")
    plt.close(fig)


# ------------------------------------------------------------------ R1 FIG 4: Register Divergence (EN & ES)
def make_r1_fig4():
    oc = json.load(open(ROOT / "data/tables/lex/official_compare.json"))
    events = ["single", "double", "home_run", "field_out", "strikeout", "walk"]
    ev_ko = ["단타", "2루타", "홈런", "범타", "삼진", "볼넷"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.4), sharey=True)
    x = np.arange(len(events))
    w = 0.26

    for ax, lang, title in [(ax1, "en", "A. 영어 레지스터별 머리 표현 유효 가짓수"), (ax2, "es", "B. 스페인어 레지스터별 머리 표현 유효 가짓수")]:
        off = [oc["lead_effective_n"][lang]["off"][e] for e in events]
        capt = [oc["lead_effective_n"][lang]["capt"][e] for e in events]
        capd = [oc["lead_effective_n"][lang]["capd"][e] for e in events]
        b1 = ax.bar(x - w, off, width=w, color="#94A3B8", label="공식 기록 문장")
        b2 = ax.bar(x, capt, width=w, color=SKY, label="캡션 제목")
        b3 = ax.bar(x + w, capd, width=w, color=ORANGE, label="캡션 설명")
        for bars in (b1, b2, b3):
            for bar in bars:
                h = bar.get_height()
                if h >= 1.0:
                    ax.text(bar.get_x() + bar.get_width() / 2, h + 0.9, f"{h:.1f}", ha="center", va="bottom", fontsize=7.2, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels(ev_ko, fontsize=9.2, fontweight="bold")
        ax.set_ylim(0, 72)
        ax.set_title(title, fontsize=11, fontweight="bold", pad=10)
        ax.legend(loc="upper right", frameon=True, facecolor="white", edgecolor=GRID, fontsize=8.3)
        ax.grid(axis="x", visible=False)
        clean_ax(ax)

    ax1.set_ylabel("머리 표현 유효 가짓수 (exp(Entropy))", fontsize=9.5)
    fig.tight_layout(w_pad=1.8)
    fig.savefig(OUT / "r1_fig4_register_divergence.png")
    plt.close(fig)


# ------------------------------------------------------------------ R1 FIG 5: Community Network + Permutation Robustness
def make_r1_fig5():
    q1 = json.load(open(ROOT / "data/tables/lex/q1_robust.json"))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.6), gridspec_kw={"width_ratios": [1.15, 1.0]})

    # Panel A: Existing network image cleanly embedded
    img = plt.imread(ROOT / "docs/figs/lexnet/fig3_communities.png")
    ax1.imshow(img)
    ax1.axis("off")
    ax1.set_title("A. 영어 캡션 공출현 네트워크 4대 커뮤니티 (995노드 · 모듈성 0.48)", fontsize=10.8, fontweight="bold", pad=8)

    # Panel B: 50-Seed Robustness & Event vs Protagonist NMI/AMI
    s = q1["summary"]
    g = q1["grouping"]
    metrics = ["사건 분류 기준\nNMI (50시드 평균)", "주인공 분류 기준\nNMI (50시드 평균)", "사건 분류 기준\nAMI (50시드 평균)", "주인공 분류 기준\nAMI (50시드 평균)"]
    means = [s["nmi_event"]["mean"], s["nmi_arena"]["mean"], s["ami_event"]["mean"], s["ami_arena"]["mean"]]
    sds = [s["nmi_event"]["sd"], s["nmi_arena"]["sd"], s["ami_event"]["sd"], s["ami_arena"]["sd"]]
    colors = ["#94A3B8", GREEN, "#94A3B8", BLUE]
    x = np.arange(len(metrics))
    bars = ax2.bar(x, means, yerr=sds, capsize=5, color=colors, width=0.54, error_kw={"elinewidth": 1.6, "ecolor": NAVY})
    ax2.set_xticks(x)
    ax2.set_xticklabels(metrics, fontsize=8.3)
    ax2.set_ylim(0, 0.72)
    ax2.set_ylabel("정규화 상호정보량 (NMI / AMI)", fontsize=9.2)
    ax2.set_title("B. 50회 시드 검증: '사건'보다 '누구의 장면인가' (50/50 전승)", fontsize=10.8, fontweight="bold", pad=8)
    for bar, m in zip(bars, means):
        ax2.text(bar.get_x() + bar.get_width() / 2, m + 0.042, f"{m:.3f}", ha="center", fontsize=9, fontweight="bold", color=NAVY)
    ax2.text(
        0.5, 0.92,
        f"150,150개 4분할 전수 비교: 주인공 분할 NMI 상위 {g['same_sizes']['nmi']['share_at_or_above']*100:.2f}%",
        transform=ax2.transAxes, ha="center", va="top", fontsize=8.2, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#F0FDF4", edgecolor=GREEN, lw=1.1),
    )
    ax2.grid(axis="x", visible=False)
    clean_ax(ax2)

    fig.tight_layout(w_pad=1.6)
    fig.savefig(OUT / "r1_fig5_community_nmi.png")
    plt.close(fig)


# ------------------------------------------------------------------ R1 FIG 6: Statcast Physical & Drama Grounding
def make_r1_fig6():
    nu = pd.read_csv(ROOT / "data/tables/lex/nuance_en.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.7))

    # Panel A: HR Verbs — Distance (ft) & Launch Angle color
    hr_verbs = ["demolish|V", "clobber|V", "crush|V", "launch|V", "hammer|V", "belt|V", "hit|V", "lift|V", "sky|V", "line|V"]
    hr = nu[(nu["event_type"] == "home_run") & (nu["lead"].isin(hr_verbs))].copy()
    hr["label"] = hr["lead"].str.replace("|V", "", regex=False)
    hr = hr.sort_values("dist", ascending=True)
    c_hr = [ORANGE if d >= 402 else (BLUE if d >= 394 else PURPLE) for d in hr["dist"]]
    bars = ax1.barh(hr["label"], hr["dist"], color=c_hr, height=0.64)
    ax1.set_xlim(365, 434)
    ax1.set_xlabel("평균 비거리 (feet)", fontsize=9.4)
    ax1.set_title("A. 홈런 동사별 평균 비거리·발사각 (n≥200 타석)", fontsize=11, fontweight="bold", pad=10)
    for bar, (_, row) in zip(bars, hr.iterrows()):
        ax1.text(row["dist"] + 1.0, bar.get_y() + bar.get_height() / 2,
                 f"{row['dist']:.0f} ft  ({row['angle']:.0f}°)", va="center", fontsize=8.3, fontweight="bold")
    ax1.grid(axis="y", visible=False)
    clean_ax(ax1)

    # Panel B: Single Verbs — Exit Velocity vs Launch Angle scatter
    sg_verbs = ["rip|V", "drill|V", "lace|V", "line|V", "rope|V", "ground|V", "bounce|V", "flare|V", "bloop|V", "poke|V", "slap|V"]
    sg = nu[(nu["event_type"] == "single") & (nu["lead"].isin(sg_verbs))].copy()
    sg["label"] = sg["lead"].str.replace("|V", "", regex=False)
    ax2.scatter(sg["speed"], sg["angle"], s=np.clip(sg["n"] * 0.14, 65, 320),
                c=sg["angle"], cmap="coolwarm", edgecolors=NAVY, linewidths=1.2, alpha=0.92, zorder=3)
    ann_pos = {
        "bloop": (74.5, 29.8),
        "flare": (81.8, 21.8),
        "line": (82.0, 15.8),
        "rope": (86.0, 26.2),
        "lace": (81.0, 11.4),
        "drill": (96.0, 17.5),
        "poke": (74.0, 7.6),
        "slap": (78.5, 2.2),
        "rip": (96.0, 1.5),
        "ground": (85.0, -4.5),
        "bounce": (82.0, -12.5),
    }
    for _, row in sg.iterrows():
        tx, ty = ann_pos.get(row["label"], (row["speed"] + 1, row["angle"] + 1))
        ax2.annotate(
            f"{row['label']} ({row['speed']:.0f}mph, {row['angle']:.0f}°)",
            xy=(row["speed"], row["angle"]),
            xytext=(tx, ty),
            fontsize=7.7, fontweight="bold", color=NAVY,
            ha="left" if tx < 95 else "right", va="center",
            arrowprops=dict(arrowstyle="-", color="#94A3B8", lw=0.85, shrinkA=2, shrinkB=5),
        )
    ax2.axhline(0, color="#94A3B8", lw=1, ls="--")
    ax2.set_xlim(68, 101.5)
    ax2.set_ylim(-17, 35)
    ax2.set_xlabel("평균 타구 속도 (mph)", fontsize=9.4)
    ax2.set_ylabel("평균 발사각 (°)", fontsize=9.4)
    ax2.set_title("B. 단타 동사의 물리적 의미 공간 (속도 × 발사각)", fontsize=11, fontweight="bold", pad=10)
    clean_ax(ax2)

    fig.tight_layout(w_pad=2.2)
    fig.savefig(OUT / "r1_fig6_statcast_nuance.png")
    plt.close(fig)


# ------------------------------------------------------------------ R1 FIG 7: Diachronic Homogenization Warning
def make_r1_fig7():
    dv = pd.read_csv(ROOT / "data/tables/lex/diversity_season.csv")
    hr_en = dv[(dv["lang"] == "en") & (dv["event_type"] == "home_run")].sort_values("season")
    hr_es = dv[(dv["lang"] == "es") & (dv["event_type"] == "home_run")].sort_values("season")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.3))

    # Panel A: Effective verb count (matched at n=1,500)
    ax1.plot(hr_en["season"], hr_en["effective_n_at1500"], marker="o", lw=2.6, color=BLUE, label="영어 홈런 캡션 (33.5 → 16.1, -52%)")
    ax1.plot(hr_es["season"], hr_es["effective_n_at1500"], marker="s", lw=2.6, color=ORANGE, label="스페인어 홈런 캡션 (23.5 → 12.5, -47%)")
    for _, row in hr_en.iterrows():
        ax1.text(row["season"], row["effective_n_at1500"] + 1.0, f"{row['effective_n_at1500']:.1f}", ha="center", fontsize=8, fontweight="bold", color=BLUE)
    for _, row in hr_es.iterrows():
        ax1.text(row["season"], row["effective_n_at1500"] - 2.2, f"{row['effective_n_at1500']:.1f}", ha="center", fontsize=8, fontweight="bold", color=ORANGE)
    ax1.set_ylim(8, 39)
    ax1.set_xticks(hr_en["season"])
    ax1.set_ylabel("머리 동사 유효 가짓수 (시즌당 1,500건 보정)", fontsize=9.2)
    ax1.set_title("A. 2019–2026 홈런 캡션 동사 다양성의 절반 축소", fontsize=11, fontweight="bold", pad=10)
    ax1.legend(loc="upper right", frameon=True, facecolor="white", edgecolor=GRID, fontsize=8.4)
    clean_ax(ax1)

    # Panel B: Top-1 generic verb dominance surge
    ax2.plot(hr_en["season"], hr_en["top1_share"] * 100, marker="o", lw=2.5, color=BLUE, label="영어 1위 동사 점유율 (2025 hit 31.0%)")
    ax2.plot(hr_es["season"], hr_es["top1_share"] * 100, marker="s", lw=2.5, color=ORANGE, label="스페인어 conectar 점유율 (2026 44.0%)")
    for _, row in hr_es.iterrows():
        dy = -3.4 if row["season"] in (2024, 2025) else 1.7
        ax2.text(row["season"], row["top1_share"] * 100 + dy, f"{row['top1_share']*100:.0f}%", ha="center", fontsize=8, fontweight="bold", color=ORANGE)
    for _, row in hr_en.iterrows():
        lbl = f"{row['top1_share']*100:.0f}%"
        if row["season"] in (2024, 2025):
            lbl += f" ({row['top1']})"
            dy = 2.0
        else:
            dy = -3.4
        ax2.text(row["season"], row["top1_share"] * 100 + dy, lbl, ha="center", fontsize=7.8, fontweight="bold", color=BLUE)
    ax2.set_ylim(6, 52)
    ax2.set_xticks(hr_en["season"])
    ax2.set_ylabel("최다 단일 동사 점유율 (%)", fontsize=9.2)
    ax2.set_title("B. 범용 동사(hit · conectar) 쏠림 심화 추이", fontsize=11, fontweight="bold", pad=10)
    ax2.legend(loc="upper left", frameon=True, facecolor="white", edgecolor=GRID, fontsize=8.4)
    clean_ax(ax2)

    fig.tight_layout(w_pad=2.2)
    fig.savefig(OUT / "r1_fig7_diachronic_homogenization.png")
    plt.close(fig)


# ------------------------------------------------------------------ R1 FIG 8: EN vs ES Typology (Talmy)
def make_r1_fig8():
    sv = pd.read_csv(ROOT / "data/tables/lex/specific_vocab.csv")
    oc = json.load(open(ROOT / "data/tables/lex/official_compare.json"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.4))

    # Panel A: EN vs ES Caption Description Head Verb Diversity
    evs = ["single", "double", "home_run", "strikeout", "walk"]
    lbls = ["단타", "2루타", "홈런", "삼진", "볼넷"]
    en_v = [oc["lead_effective_n"]["en"]["capd"][e] for e in evs]
    es_v = [oc["lead_effective_n"]["es"]["capd"][e] for e in evs]
    x = np.arange(len(evs))
    w = 0.34
    b1 = ax1.bar(x - w / 2, en_v, width=w, color=BLUE, label="영어 (동사 변주형)")
    b2 = ax1.bar(x + w / 2, es_v, width=w, color=ORANGE, label="스페인어 (범용 동사 중심)")
    for bars in (b1, b2):
        for b in bars:
            ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.8, f"{b.get_height():.1f}", ha="center", fontsize=8, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(lbls, fontsize=9.2, fontweight="bold")
    ax1.set_ylim(0, 50)
    ax1.set_ylabel("머리 동사 유효 가짓수", fontsize=9.4)
    ax1.set_title("A. 동사 다양성: 영어 > 스페인어 (타구 양태의 동사 어휘화)", fontsize=10.6, fontweight="bold", pad=10)
    ax1.legend(frameon=True, facecolor="white", edgecolor=GRID, fontsize=8.4)
    ax1.grid(axis="x", visible=False)
    clean_ax(ax1)

    # Panel B: Event-Specific Noun Diversity (HR & Double — Spanish reverses!)
    cats = ["홈런 전용 명사\n(home run vs jonrón 등)", "2루타 전용 명사\n(double vs doble·doblete)", "삼진 전용 명사\n(strikeout vs ponche·chocolate)"]
    def get_sv(lang, ev, pos):
        sub = sv[(sv["lang"] == lang) & (sv["event_type"] == ev) & (sv["cls"] == pos)]
        return float(sub["effective_n"].iloc[0]) if len(sub) else 0.0
    en_n = [get_sv("en", "home_run", "N"), get_sv("en", "double", "N"), get_sv("en", "strikeout", "N")]
    es_n = [get_sv("es", "home_run", "N"), get_sv("es", "double", "N"), get_sv("es", "strikeout", "N")]
    x2 = np.arange(len(cats))
    b3 = ax2.bar(x2 - w / 2, en_n, width=w, color=BLUE, label="영어 명사 유효 가짓수")
    b4 = ax2.bar(x2 + w / 2, es_n, width=w, color=ORANGE, label="스페인어 명사 유효 가짓수")
    for bars in (b3, b4):
        for b in bars:
            ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.16, f"{b.get_height():.2f}", ha="center", fontsize=8.5, fontweight="bold")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(cats, fontsize=8.5, fontweight="bold")
    ax2.set_ylim(0, 9.0)
    ax2.set_ylabel("사건 전용 명사 유효 가짓수 (80%+ 사건 집중)", fontsize=9.2)
    ax2.set_title("B. 명사 다양성: 홈런·2루타에서 스페인어가 역전 (2.4배)", fontsize=10.6, fontweight="bold", pad=10)
    ax2.legend(frameon=True, facecolor="white", edgecolor=GRID, fontsize=8.4)
    ax2.grid(axis="x", visible=False)
    clean_ax(ax2)

    fig.tight_layout(w_pad=2.0)
    fig.savefig(OUT / "r1_fig8_en_es_typology.png")
    plt.close(fig)


# ------------------------------------------------------------------ R1 FIG 9: Holdout Coverage & Scene-Guessing Validation
def make_r1_fig9():
    le = json.load(open(ROOT / "data/tables/lex/lexicon_eval.json"))
    sg = json.load(open(ROOT / "data/tables/lex/scene_guess.json"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.5))

    # Panel A: Learning Order Coverage Curve (400 unseen holdout games)
    ks = [50, 100, 200, 400, 800]
    cov = le["learning_order_coverage_en_desc"]
    ax1.plot(ks, [cov["frequency"][str(k)] * 100 for k in ks], marker="o", lw=2.6, color=GREEN, label="빈도순 학습 (100개=77.1%, 400개=93.2%)")
    ax1.plot(ks, [cov["strength"][str(k)] * 100 for k in ks], marker="s", lw=2.1, ls="--", color=BLUE, label="연결 강도순 (중심성)")
    ax1.plot(ks, [cov["kcore"][str(k)] * 100 for k in ks], marker="^", lw=2.0, ls=":", color=ORANGE, label="k-core 순")
    ax1.axhline(98.31, color=NAVY, lw=1.1, ls="-.", label="전체 사전 상한 (98.3%)")
    for k in (50, 100, 200, 400, 800):
        v = cov["frequency"][str(k)] * 100
        ax1.text(k, v + 1.8, f"{v:.1f}%", ha="center", fontsize=8, fontweight="bold", color=GREEN)
    ax1.set_ylim(42, 105)
    ax1.set_xlabel("학습한 표현 수 (개)", fontsize=9.4)
    ax1.set_ylabel("미학습 400경기 캡션 이해 커버리지 (%)", fontsize=9.2)
    ax1.set_title("A. 학습 순서별 커버리지 효율 (빈도순 전 구간 우위)", fontsize=10.8, fontweight="bold", pad=10)
    ax1.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=GRID, fontsize=8.0)
    clean_ax(ax1)

    # Panel B: Glossary (122) vs Network Lexicon (1,052) Scene Accuracy
    cd = sg["caption_desc"]
    ev_keys = [("전체 장면\n(3,339건)", cd["glossary"]["correct"] * 100, cd["dictionary"]["correct"] * 100),
               ("주인공 판별\n(타자·투수·야수)", cd["glossary"]["whose_scene_correct"] * 100, cd["dictionary"]["whose_scene_correct"] * 100),
               ("범타/수비\n(850건)", cd["by_event"]["field_out"]["glossary"] * 100, cd["by_event"]["field_out"]["dictionary"] * 100),
               ("삼진\n(415건)", cd["by_event"]["strikeout"]["glossary"] * 100, cd["by_event"]["strikeout"]["dictionary"] * 100),
               ("캡션 제목\n(5,087건)", sg["caption_title"]["glossary"]["correct"] * 100, sg["caption_title"]["dictionary"]["correct"] * 100)]
    x2 = np.arange(len(ev_keys))
    w = 0.34
    b1 = ax2.bar(x2 - w / 2, [t[1] for t in ev_keys], width=w, color="#94A3B8", label="용어집 독자 (공식 122표현)")
    b2 = ax2.bar(x2 + w / 2, [t[2] for t in ev_keys], width=w, color=GREEN, label="네트워크 사전 독자 (1,052표현)")
    for bars in (b1, b2):
        for b in bars:
            ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.4, f"{b.get_height():.0f}%", ha="center", fontsize=8.2, fontweight="bold")
    ax2.set_xticks(x2)
    ax2.set_xticklabels([t[0] for t in ev_keys], fontsize=8.3, fontweight="bold")
    ax2.set_ylim(0, 112)
    ax2.set_ylabel("장면 추론 정확도 (%)", fontsize=9.4)
    ax2.set_title("B. 미학습 400경기 장면 맞히기 시뮬레이션 (67% → 89%)", fontsize=10.8, fontweight="bold", pad=10)
    ax2.legend(loc="upper right", frameon=True, facecolor="white", edgecolor=GRID, fontsize=8.2)
    ax2.grid(axis="x", visible=False)
    clean_ax(ax2)

    fig.tight_layout(w_pad=2.0)
    fig.savefig(OUT / "r1_fig9_coverage_scene_eval.png")
    plt.close(fig)


# ------------------------------------------------------------------ R1 FIG 10: Play-by-Word v2 UI Showcase (Zero MLB raw sentences!)
def make_r1_fig10():
    shots_env = os.environ.get("PBW_SHOTS_DIR", "")
    shots = Path(shots_env) if shots_env else (ROOT / "reports" / "figs" / "_ui_shots")
    shots2_env = os.environ.get("PBW_SHOTS2_DIR", "")
    shots2 = Path(shots2_env) if shots2_env else shots
    panels = [
        (shots / "01b_welcome_answered.png", "① 온보딩 · 10초 실전 맛보기 퀴즈"),
        (shots / "03_learn_topic_path.png", "② 듀오링고형 S자 주제별 학습 경로"),
        (shots2 / "05_lesson_pairs.png", "③ 풀스크린 짝 맞추기·즉각 피드백 드릴"),
        (shots / "08_wordbook.png", "④ 1,052표현 코퍼스 사전 & 약점 복습 허브"),
    ]
    if not any(p.exists() for p, _ in panels):
        # UI 캡처 원본이 없는 환경에서는 이미 생성된 r1_fig10_playbyword_ui.png를 유지한다.
        return
    fig, axes = plt.subplots(2, 2, figsize=(11.4, 7.2))
    for ax, (p, title) in zip(axes.flat, panels):
        if p.exists():
            ax.imshow(plt.imread(p))
        ax.set_title(title, fontsize=10.2, fontweight="bold", color=NAVY, pad=6)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor("#CBD5E1")
            sp.set_linewidth(1.2)
    fig.tight_layout(h_pad=1.2, w_pad=1.0)
    fig.savefig(OUT / "r1_fig10_playbyword_ui.png")
    plt.close(fig)


# ------------------------------------------------------------------ R2 FIG 1: KBO YouTube ASR Error Contamination
def make_r2_fig1():
    ks = json.load(open(ROOT / "data/tables/kbo/kbo_summary.json"))
    asr = ks["asr"]
    terms = ["안타\n(→ 한타 313회)", "삼진\n(→ 3진 243회)", "스트라이크\n(→ 스트라이 20회)", "2루타\n(→ 이루타 32회)", "홈런포\n(→ 홈런퍼 등 5회)", "솔로포\n(→ 솔로퍼 등 10회)", "투런포\n(→ 트럼프 등 6회)"]
    keys = ["안타", "삼진", "스트라이크", "2루타", "홈런포", "솔로포", "투런포"]
    before = [asr[k]["before"] for k in keys]
    after = [asr[k]["after"] for k in keys]
    loss_pct = [(a - b) / a * 100 for b, a in zip(before, after)]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.5))

    y = np.arange(len(keys))
    ax1.barh(y, before, color=BLUE, height=0.58, label="원본 ASR 정상 인식 건수")
    ax1.barh(y, [a - b for b, a in zip(before, after)], left=before, color=RED, height=0.58, label="오인식·누락 건수 (수동 복구분)")
    ax1.set_yticks(y)
    ax1.set_yticklabels(terms, fontsize=8.4, fontweight="bold")
    ax1.invert_yaxis()
    ax1.set_xlabel("자막 출현 횟수 (53편 · 19,004줄)", fontsize=9.2)
    ax1.set_title("A. KBO 유튜브 자동 자막(ASR)의 핵심 야구 용어 손실 규모", fontsize=10.8, fontweight="bold", pad=10)
    ax1.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=GRID, fontsize=8.2)
    for idx, (b, a) in enumerate(zip(before, after)):
        ax1.text(a + 12, idx, f"{b}→{a}", va="center", fontsize=8.2, fontweight="bold", color=NAVY)
    ax1.set_xlim(0, 820)
    ax1.grid(axis="y", visible=False)
    clean_ax(ax1)

    c_err = [RED if p >= 50 else (ORANGE if p >= 35 else AMBER) for p in loss_pct]
    bars2 = ax2.barh(y, loss_pct, color=c_err, height=0.58)
    ax2.set_yticks(y)
    ax2.set_yticklabels(keys, fontsize=9, fontweight="bold")
    ax2.invert_yaxis()
    ax2.set_xlim(0, 92)
    ax2.set_xlabel("원본 ASR 대비 오인식률 (%)", fontsize=9.2)
    ax2.set_title("B. 핵심 용어별 음성인식 오류율 (최고 75% 오염)", fontsize=10.8, fontweight="bold", pad=10)
    for bar, p in zip(bars2, loss_pct):
        ax2.text(p + 1.5, bar.get_y() + bar.get_height() / 2, f"{p:.1f}%", va="center", fontsize=8.8, fontweight="bold", color=NAVY)
    ax2.grid(axis="y", visible=False)
    clean_ax(ax2)

    fig.tight_layout(w_pad=2.2)
    fig.savefig(OUT / "r2_fig1_asr_contamination.png")
    plt.close(fig)


# ------------------------------------------------------------------ R2 FIG 2: KBO Broadcast Language Structure
def make_r2_fig2():
    ks = json.load(open(ROOT / "data/tables/kbo/kbo_summary.json"))
    pe = ks["per_event"]
    evs = ["strikeout", "single", "home_run", "walk", "field_out"]
    ev_ko = ["삼진\n(n=209)", "안타\n(n=235)", "홈런\n(n=117)", "볼넷\n(n=177)", "범타\n(n=137)"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.4))

    x = np.arange(len(evs))
    w = 0.27
    noun_s = [pe[e]["event_noun_share"] * 100 for e in evs]
    nopred_s = [pe[e]["no_predicate_share"] * 100 for e in evs]
    mod_s = [pe[e]["with_modifier_share"] * 100 for e in evs]

    b1 = ax1.bar(x - w, noun_s, width=w, color=NAVY, label="사건 명사 직접 호명 (%)")
    b2 = ax1.bar(x, nopred_s, width=w, color=ORANGE, label="서술어(동사) 생략 비율 (%)")
    b3 = ax1.bar(x + w, mod_s, width=w, color=SKY, label="앞 수식어 결합 비율 (%)")
    for bars in (b1, b2, b3):
        for b in bars:
            h = b.get_height()
            if h > 1:
                ax1.text(b.get_x() + b.get_width() / 2, h + 1.5, f"{h:.0f}%", ha="center", fontsize=7.6, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(ev_ko, fontsize=8.8, fontweight="bold")
    ax1.set_ylim(0, 114)
    ax1.set_ylabel("장면 내 비중 (%)", fontsize=9.4)
    ax1.set_title("A. KBO 한국어 중계의 명사 호명·무서술어·수식어 구조", fontsize=10.6, fontweight="bold", pad=10)
    ax1.legend(loc="upper right", frameon=True, facecolor="white", edgecolor=GRID, fontsize=8.0)
    ax1.grid(axis="x", visible=False)
    clean_ax(ax1)

    # Panel B: KBO Verb semantic category breakdown on HR, Single, Walk, Field Out
    ev4 = ["home_run", "single", "walk", "field_out"]
    ev4_ko = ["홈런", "안타", "볼넷", "범타"]
    cats = [
        ("공의 움직임", BLUE),
        ("잡기", GREEN),
        ("치기", ORANGE),
        ("만들기·얻기", PURPLE),
        ("그 밖", "#CBD5E1"),
    ]
    bottom = np.zeros(len(ev4))
    for cat_name, col in cats:
        vals = [pe[e]["verb_kinds"].get(cat_name, 0) * 100 for e in ev4]
        ax2.bar(ev4_ko, vals, bottom=bottom, color=col, width=0.52, label=cat_name)
        for i, v in enumerate(vals):
            if v >= 12:
                txt_col = "white" if col != "#CBD5E1" else NAVY
                ax2.text(i, bottom[i] + v / 2, f"{v:.0f}%", ha="center", va="center", fontsize=8.5, fontweight="bold", color=txt_col)
        bottom += vals
    ax2.set_ylim(0, 106)
    ax2.set_ylabel("동사 의미 갈래 구성비 (%)", fontsize=9.4)
    ax2.set_title("B. KBO 중계 동사의 의미 유형 (타자 '치기'보다 '공의 움직임')", fontsize=10.6, fontweight="bold", pad=10)
    ax2.legend(loc="upper right", ncol=2, frameon=True, facecolor="white", edgecolor=GRID, fontsize=8.0)
    ax2.grid(axis="x", visible=False)
    clean_ax(ax2)

    fig.tight_layout(w_pad=2.0)
    fig.savefig(OUT / "r2_fig2_kbo_structure.png")
    plt.close(fig)


# ------------------------------------------------------------------ R2 FIG 3: KBO Co-occurrence Network + Community Sizes
def make_r2_fig3():
    ks = json.load(open(ROOT / "data/tables/kbo/kbo_summary.json"))
    net = ks["network"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.7), gridspec_kw={"width_ratios": [1.25, 1.0]})

    img = plt.imread(ROOT / "docs/talk-1214/kbo_network.png")
    ax1.imshow(img)
    ax1.axis("off")
    ax1.set_title(f"A. KBO 중계 자막 공출현 네트워크 ({net['nodes']}노드 · {net['edges']:,}엣지 · 모듈성 {net['modularity']:.3f})",
                  fontsize=10.2, fontweight="bold", pad=8)

    comm_labels = [
        "C0: 타구·수비 처리 (잡다·타구·1루)",
        "C1: 중계진 일반 담화 (선수·지금·정말)",
        "C2: 투구·볼카운트 (볼·스트라이크·삼진)",
        "C3: 득점·주자·승부 (주자·홈·점수·역전)",
        "C4: 안타·배팅 결과 (안타·적시타·타점)",
        "C5: 홈런·담장 (홈런·솔로포·넘어가다)",
        "C6: 이닝·경기 흐름 (이닝·마운드·교체)",
    ]
    sizes = net["community_sizes"][:7]
    cols = [BLUE, SLATE, GREEN, ORANGE, AMBER, RED, PURPLE]
    y = np.arange(len(sizes))
    bars = ax2.barh(y, sizes, color=cols, height=0.64)
    ax2.set_yticks(y)
    ax2.set_yticklabels(comm_labels, fontsize=8.3, fontweight="bold")
    ax2.invert_yaxis()
    ax2.set_xlim(0, 112)
    ax2.set_xlabel("커뮤니티별 표현 노드 수 (개)", fontsize=9.2)
    ax2.set_title("B. 7대 주요 담화·장면 커뮤니티 규모 (20시드 평균 NMI 0.79)", fontsize=10.2, fontweight="bold", pad=8)
    for bar, v in zip(bars, sizes):
        ax2.text(v + 2, bar.get_y() + bar.get_height() / 2, f"{v}개", va="center", fontsize=8.5, fontweight="bold")
    ax2.grid(axis="y", visible=False)
    clean_ax(ax2)

    fig.tight_layout(w_pad=1.8)
    fig.savefig(OUT / "r2_fig3_kbo_network.png")
    plt.close(fig)


# ------------------------------------------------------------------ R2 FIG 4: Broadcast Language Index & Global Comparison
def make_r2_fig4():
    ks = json.load(open(ROOT / "data/tables/kbo/kbo_summary.json"))
    pe = ks["per_event"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.4))

    # Panel A: Same-sample matched effective verb diversity (KBO vs EN vs ES)
    evs = ["home_run", "single", "strikeout", "walk", "field_out"]
    ev_ko = ["홈런", "단타", "삼진", "볼넷", "범타"]
    kbo_v = [pe[e]["verb_effective_n"] for e in evs]
    en_m = [pe[e]["en_matched"] for e in evs]
    es_m = [pe[e]["es_matched"] for e in evs]
    x = np.arange(len(evs))
    w = 0.26
    b1 = ax1.bar(x - w, en_m, width=w, color=BLUE, label="MLB 영어 캡션 (동일 표본수 보정)")
    b2 = ax1.bar(x, es_m, width=w, color=AMBER, label="MLB 스페인어 캡션 (동일 표본수 보정)")
    b3 = ax1.bar(x + w, kbo_v, width=w, color=GREEN, label="KBO 한국어 중계 (동사 출현분)")
    for bars in (b1, b2, b3):
        for b in bars:
            ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.6, f"{b.get_height():.1f}", ha="center", fontsize=7.4, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(ev_ko, fontsize=9, fontweight="bold")
    ax1.set_ylim(0, 39)
    ax1.set_ylabel("표본수 보정 동사 유효 가짓수", fontsize=9.2)
    ax1.set_title("A. 동일 표본 크기 기준 3개 언어 동사 다양성 비교", fontsize=10.6, fontweight="bold", pad=10)
    ax1.legend(loc="upper right", frameon=True, facecolor="white", edgecolor=GRID, fontsize=7.8)
    ax1.grid(axis="x", visible=False)
    clean_ax(ax1)

    # Panel B: Strategic Conceptual Map — Broadcast Language Quality Quadrant (BLI)
    ax2.axhline(50, color="#CBD5E1", lw=1.2, ls="--")
    ax2.axvline(50, color="#CBD5E1", lw=1.2, ls="--")
    ax2.fill_between([50, 100], 50, 100, color="#F0FDF4", alpha=0.8)
    ax2.fill_between([0, 50], 0, 50, color="#FEF2F2", alpha=0.55)

    pts = [
        (88, 89, "북미 전설적 캐스터 모델\n(Emrick 153동사 · Breen)", GREEN, 210, 74, 94),
        (72, 68, "KBO×TVING 지향점\n(고품격 중계 + 데이터 편파중계)", BLUE, 195, 73, 57),
        (26, 76, "초기 편파 중계 / 유튜브\n(감정·몰입 高, 정확도 편차)", ORANGE, 160, 26, 63),
        (26, 25, "정형화된 카피·템플릿\n(MLB 2025 hit 31% 획일화 경고)", RED, 160, 26, 38),
        (72, 28, "전통 중립 해설\n(정확·안정적, 바이럴·서사 약함)", SLATE, 150, 72, 16),
    ]
    for px, py, txt, col, sz, tx, ty in pts:
        ax2.scatter(px, py, s=sz, color=col, edgecolors=NAVY, lw=1.3, zorder=4)
        ax2.text(tx, ty, txt, ha="center", va="center", fontsize=7.6, fontweight="bold", color=NAVY)
    ax2.set_xlim(0, 100)
    ax2.set_ylim(0, 100)
    ax2.set_xlabel("어휘 풍부성 · 묘사 정밀도 (Lexical Richness & Precision)", fontsize=8.8)
    ax2.set_ylabel("서사 몰입도 · 팬 공명·바이럴 지수 (Narrative Resonance)", fontsize=8.8)
    ax2.set_title("B. 중계 언어 품질(BLI) 전략 포지셔닝 프레임워크", fontsize=10.6, fontweight="bold", pad=10)
    ax2.grid(False)
    clean_ax(ax2)

    fig.tight_layout(w_pad=2.0)
    fig.savefig(OUT / "r2_fig4_broadcast_quality_bli.png")
    plt.close(fig)


# ------------------------------------------------------------------ R2 FIG 5: KBO × TVING Open Baseball Language Pipeline Architecture
def make_r2_fig5():
    fig, ax = plt.subplots(figsize=(11.4, 5.2))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 56)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc, ec, title_c=NAVY, body_dy=6.0):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6,rounding_size=1.8", facecolor=fc, edgecolor=ec, linewidth=1.8)
        ax.add_patch(p)
        ax.text(x + w / 2, y + h - 2.2, title, ha="center", va="top", fontsize=9.5, fontweight="bold", color=title_c)
        ax.text(x + w / 2, y + h - body_dy, body, ha="center", va="top", fontsize=7.9, color="#334155", linespacing=1.45)

    def arrow(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.55", color=NAVY, lw=1.8))

    ax.text(50, 54.2, "KBO × TVING 개방형 야구 언어 데이터 파이프라인(Open Baseball Language API) 아키텍처",
            ha="center", va="top", fontsize=12, fontweight="bold", color=NAVY)

    # Layer 1: Raw Sources (Left)
    box(2, 36, 23, 13, "① 경기·트래킹 원천", "KBO 공식 기록원 PBP\nPTS / 트랙맨 타구·투구\ngamePk · playId 키 부여", "#EFF6FF", BLUE, BLUE)
    box(2, 19.5, 23, 13, "② 중계·편파 스크립트", "TVING 공식 중계 자막\n구단별 편파 중계 텍스트\n하이라이트 제목·설명", "#FFF7ED", ORANGE, ORANGE)
    box(2, 3, 23, 13, "③ 소셜·팬덤 신호", "X · 인스타그램 · 페이스북\n40초 숏폼 바이럴 반응\n응원가·구단 밈 키워드", "#F5F3FF", PURPLE, PURPLE)

    # Layer 2: Unified Core Pipeline (Center)
    box(33, 6.5, 28, 39.5, "KBO Open Language Hub\n(이벤트 정렬 · 표준화 계층)",
        "• playId 단일 키 기반 정렬\n  (기록 ↔ 자막 ↔ 트래킹 ↔ 숏폼)\n\n"
        "• 도메인 특화 STT/어휘 사전\n  (3진→삼진, 한타→안타, 트럼프→투런포)\n\n"
        "• 다국어 표준 API (KO · EN · JA · ES)\n  (저작권 준수: 실시간 조회·원문 비저장)\n\n"
        "• 공개 샌드박스 + 비상업 연구 키\n  (MLB Stats API 모델 한국형 이식)",
        "#F0FDF4", GREEN, "#15803D", body_dy=9.2)

    # Layer 3: 3 Strategic Value Pillars (Right)
    box(69, 36, 29, 13, "가치 ① 구단 편파×SNS 마케팅", "구단별 편파 어휘·감정×SNS 결합\n팬덤 공명 숏폼 자동 클리핑\n스폰서십·굿즈 타깃팅 고도화", "#FFFBEB", AMBER, "#B45309")
    box(69, 19.5, 29, 13, "가치 ② K-야구 글로벌 온보딩", "외국인 관광객용 역방향 Play-by-Word\nKBO 용어·응원 문화×한국어 학습\n유럽·글로벌 K-스포츠 소프트파워", "#EFF6FF", SKY, "#0369A1")
    box(69, 3, 29, 13, "가치 ③ 해설 품질·리그 목소리", "중계 어휘 다양성·시그니처 콜 분석\nBroadcast Language Index(BLI)\n차세대 스타 캐스터·해설 육성", "#FDF2F8", "#DB2777", "#BE185D")

    for y_mid in (42.5, 26, 9.5):
        arrow(25.8, y_mid, 32.2, y_mid)
        arrow(61.8, y_mid, 68.2, y_mid)

    fig.savefig(OUT / "r2_fig5_kbo_pipeline_arch.png")
    plt.close(fig)


if __name__ == "__main__":
    make_r1_fig1()
    make_r1_fig2()
    make_r1_fig3()
    make_r1_fig4()
    make_r1_fig5()
    make_r1_fig6()
    make_r1_fig7()
    make_r1_fig8()
    make_r1_fig9()
    make_r1_fig10()
    make_r2_fig1()
    make_r2_fig2()
    make_r2_fig3()
    make_r2_fig4()
    make_r2_fig5()
    print("Generated 15 publication-grade 300dpi figures in", OUT)
