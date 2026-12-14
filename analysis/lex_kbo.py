#!/usr/bin/env python3
"""KBO 하이라이트 중계 자막(한국어)의 예비 분석.

입력  data/kbo/KBO_사건유형_표현매칭.xlsx   팀원이 모은 자동 자막과 표현-장면 정리. git 밖에 둔다
      data/tables/lex/lead_rows_{en,es}.csv.gz  있으면 영어, 스페인어 캡션과 같은 수만큼 뽑아 견준다
      web/lexicon.json                          한국어 뜻풀이의 꼴을 셀 때만 읽는다
출력  data/tables/kbo/   표와 요약(kbo_summary.json). 자막 원문은 쓰지 않는다

하는 일
  1. 음성인식이 다르게 적은 표기를 묶는다 (ASR_FIX). 눈으로 확인하고 적은 초안이다.
  2. 자유롭게 적힌 장면 이름을 주요 사건으로 묶는다 (EVENT_RULES). 규칙으로 묶은 초안이고 팀 검수가 남아 있다.
  3. 사건별로 한국어 표현이 명사로 끝나는지 동사로 끝나는지, 어떤 동사와 꾸미는 말을 쓰는지 센다.
  4. 같은 수만큼 뽑았을 때 영어, 스페인어 캡션의 머리 동사 가짓수와 견준다.
  5. 자막 전체로 공출현 네트워크를 만든다. 형태소 분석은 Kiwi, 선은 NPMI, 묶음은 Louvain 이다 (수업에서 배운 방법).
  6. 사전의 한국어 뜻풀이가 한 낱말인지 구절인지 센다.

사용:  python analysis/lex_kbo.py          (kiwipiepy, networkx, pandas, openpyxl 이 필요하다)
       uv 로는  uv run --group analysis --with kiwipiepy --with openpyxl python analysis/lex_kbo.py
       (pyproject.toml 에는 넣지 않았다. 2026-12-14 발표용 예비 분석이고 결과는 검수 전이다)
"""
from __future__ import annotations

import collections
import json
import math
import random
import re
from pathlib import Path

import networkx as nx
import openpyxl
import pandas as pd
from kiwipiepy import Kiwi

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "kbo" / "KBO_사건유형_표현매칭.xlsx"
OUT = ROOT / "data" / "tables" / "kbo"
LEX = ROOT / "data" / "tables" / "lex"
SEED = 7

# 음성인식이 다르게 적은 표기. (정규식, 바꿀 말, 무엇을 묶는지)
ASR_FIX = [
    (r"(?<!\d)3진", "삼진", "삼진"), (r"삼재|살진", "삼진", "삼진"), (r"로킹\s*삼진", "루킹 삼진", "삼진"), (r"허윙", "헛스윙", "삼진"),
    (r"한타(?![이석구])", "안타", "안타"), (r"이루타", "2루타", "2루타"),
    (r"솔로퍼|솔로프(?!트)", "솔로포", "홈런"), (r"트럼프|트럼퍼|트럼포", "투런포", "홈런"), (r"홈런넘포|홈런넘퍼|홈런퍼|홈런파", "홈런포", "홈런"),
    (r"그랜\s*슬램|그랜드\s*슬숨", "그랜드슬램", "홈런"),
    (r"스트라이(?!크)", "스트라이크", "스트라이크"), (r"아웃카운터|아웃카운드", "아웃카운트", "아웃"),
]
# 띄어 적힌 굳은 말을 한 낱말로 붙인다 (표기 차이일 뿐 음성인식 오류는 아니다)
JOIN = [(r"더블\s*플레이", "더블플레이"), (r"파울\s*플라이", "파울플라이"), (r"희생\s*플라이", "희생플라이"), (r"희생\s*번트", "희생번트"),
        (r"쓰리\s*아웃|쓰아웃", "쓰리아웃"), (r"투\s*아웃", "투아웃"), (r"원\s*아웃", "원아웃"), (r"노\s*아웃", "노아웃"),
        (r"홈런\s*포", "홈런포"), (r"솔로\s*포", "솔로포"), (r"투런\s*포", "투런포"), (r"헛\s*스윙", "헛스윙")]
NOISE = re.compile(r"\[[^\]]*\]|>>")          # [환호], [음악] 같은 소리 표시와 화자 표시
SOUND = {"환호", "비명", "음악", "박수", "웃음"}
TEAMS = {"롯데", "기아", "삼성", "두산", "한화", "키움", "엘지", "랜더스", "자이언츠", "타이거즈", "라이온즈", "베어스", "이글스", "히어로즈",
         "트윈스", "위즈", "다이노스", "두산스"}
# 동사를 뜻으로 나눈 것 (눈으로 보고 나눈 초안). 장면을 말할 때 어떤 종류의 동사를 쓰는지 보려고 쓴다
VERB_KIND = {
    "공의 움직임": "넘다 넘기다 넘어가다 빠져나가다 빠지다 떨어지다 떨어뜨리다 벗어나다 들어가다 들어오다 나가다 올라가다 뻗다 날아가다 "
                   "굴러가다 흐르다 가다 향하다 뚫다 가르다 꿰뚫다 지나가다 튀다 맞다 날다 높이다 뜨다",
    "잡기": "잡다 잡아내다 잡히다 낚아채다 걷어내다 건져내다 받다 막다 막아내다 처리하다",
    "치기": "치다 때리다 때려내다 받아치다 밀어치다 잡아당기다 당기다 밀다 걷어올리다 퍼올리다 쳐내다 돌리다 휘두르다 돌다",
    "만들기·얻기": "만들다 만들어내다 뽑아내다 얻어내다 골라내다 고르다 터뜨리다 신고하다 추가하다 기록하다 내다 내주다 주다 얻다",
    "물러남": "물러나다 돌아서다 당하다 속다",
}
KIND_OF = {v: k for k, vs in VERB_KIND.items() for v in vs.split()}

# 장면 이름(자유 서술)을 주요 사건으로. 위에서부터 처음 맞는 것을 쓴다
EVENT_RULES = [
    ("home_run", r"홈런"), ("strikeout", r"삼진"), ("walk", r"볼넷"), ("hit_by_pitch", r"몸에 맞|사구"),
    ("double_play", r"병살|더블\s*플레이|더블플레이"), ("sac", r"희생|번트"),
    ("extra_base", r"2루타|3루타|장타|담장 직격"), ("single", r"안타|적시타|단타"),
    ("steal", r"도루"), ("error", r"실책|에러|포구 실수"),
    ("run_out", r"주자 아웃|태그\s*아웃|견제|주루사|런다운|협살|홈 .*아웃"),
    ("field_out", r"아웃|포구|뜬공|플라이|땅볼|직선타|범퇴"), ("score", r"득점|타점|홈인"),
]
EVENT_KO = {"home_run": "홈런", "strikeout": "삼진", "walk": "볼넷", "single": "안타(단타·적시타)", "extra_base": "2루타·3루타",
            "field_out": "범타 (땅볼·뜬공 아웃)", "double_play": "병살", "sac": "희생타·번트", "steal": "도루", "error": "실책",
            "run_out": "주루 아웃", "score": "득점", "hit_by_pitch": "몸에 맞는 공", "etc": "그 밖"}
MAIN = ["home_run", "single", "strikeout", "walk", "field_out"]
# 사건 이름 앞뒤에 붙어 장면을 가르는 말
MODS = {
    "home_run": ["솔로", "투런", "스리런", "쓰리런", "3점", "만루", "그랜드슬램", "역전", "동점", "연타석", "선제", "쐐기", "결승"],
    "strikeout": ["헛스윙", "스윙", "루킹", "3구", "탈삼진", "연속"],
    "single": ["중전", "우전", "좌전", "내야", "적시", "연속", "선두타자", "1타점", "2타점"],
    "walk": ["스트레이트", "밀어내기", "연속", "고의", "선두타자"],
}
EVENT_NOUN = {"home_run": r"홈런포|솔로포|투런포|홈런|아치|대포", "strikeout": r"탈삼진|삼진", "walk": r"볼넷", "single": r"적시타|안타",
              "field_out": r"뜬공|파울플라이|플라이|땅볼|아웃|범퇴"}
LOAN = [("플라이", "뜬공"), ("더블플레이", "병살"), ("스트라이크", None), ("스윙", None), ("파울", None), ("번트", None), ("아웃", None),
        ("세이프", None), ("볼넷", None), ("삼진", None), ("안타", None), ("홈런", None), ("땅볼", None), ("도루", None), ("실책", "에러")]

USER_NOUNS = ("볼넷 삼진 탈삼진 홈런 홈런포 솔로포 투런포 안타 적시타 병살타 뜬공 땅볼 플라이 파울플라이 더블플레이 희생플라이 희생번트 번트 "
              "헛스윙 루킹 스윙 파울 도루 실책 득점 타점 선두타자 중견수 우익수 좌익수 유격수 내야 외야 담장 타구 아웃 투아웃 원아웃 노아웃 "
              "쓰리아웃 아웃카운트 세이프 스트라이크 풀카운트 득점권 그랜드슬램 중전 우전 좌전 밀어내기 스트레이트 백스크린 직구 변화구 "
              "슬라이더 체인지업 커브 포크볼 초구 타석 주자 타자 투수 포수 2루타 3루타 내야안타 적시").split()


def norm(text: str) -> str:
    t = NOISE.sub(" ", str(text))
    for pat, rep, _ in ASR_FIX:
        t = re.sub(pat, rep, t)
    for pat, rep in JOIN:
        t = re.sub(pat, rep, t)
    return re.sub(r"\s+", " ", t).strip()


def effective_n(counter) -> float:
    n = sum(counter.values())
    return math.exp(-sum(c / n * math.log(c / n) for c in counter.values())) if n else 0.0


def load():
    wb = openpyxl.load_workbook(SRC, read_only=True, data_only=True)
    sub, vid, prev = [], 0, 0.0
    for start, _dur, text, _row in wb["원본자막"].iter_rows(min_row=2, values_only=True):
        try:
            st = float(start)
        except (TypeError, ValueError):
            st = prev
        if st < prev - 30:          # 시작 시간이 되돌아가면 새 영상
            vid += 1
        prev = st
        if text is not None:
            sub.append((vid, str(text)))
    ev = [r for r in wb["표현-사건 매칭"].iter_rows(min_row=2, values_only=True) if r[0]]
    return sub, ev


def make_kiwi() -> Kiwi:
    kiwi = Kiwi(num_workers=1)
    for w in USER_NOUNS:
        kiwi.add_user_word(w, "NNG", 5.0)
    return kiwi


def content(kiwi: Kiwi, text: str):
    """문장의 내용어를 (기본형, 품사) 로. 동사는 '-다' 꼴, 보조 용언 '내다'는 앞 동사에 붙인다(때려내다, 잡아내다)."""
    toks = kiwi.tokenize(text)
    out, i = [], 0
    while i < len(toks):
        t = toks[i]
        tag = t.tag.split("-")[0]
        if tag in ("VV", "VA"):
            lemma = t.form + "다"
            kind = "V" if tag == "VV" else "A"
            if tag == "VV" and i + 2 < len(toks) and toks[i + 1].tag == "EC" and toks[i + 1].form in ("어", "아") \
                    and toks[i + 2].tag == "VX" and toks[i + 2].form == "내":
                lemma = kiwi.join([(t.form, "VV"), (toks[i + 1].form, "EC"), ("내", "VX"), ("다", "EF")]).replace(" ", "")
                i += 2
            out.append((lemma, kind))
        elif tag in ("NNG", "XR"):
            if t.form not in SOUND and len(t.form) > 1:
                out.append((t.form, "N"))
        elif tag == "MAG" and len(t.form) > 1:
            out.append((t.form, "M"))
        i += 1
    return out


def event_of(label: str) -> str:
    s = norm(label or "")
    for ev, pat in EVENT_RULES:
        if re.search(pat, s):
            return ev
    return "etc"


def asr_table(sub):
    raw = "\n".join(t for _, t in sub)
    rows = []
    for pat, rep, group in ASR_FIX:
        rows.append({"묶음": group, "음성인식 표기(정규식)": pat, "바로잡은 말": rep, "횟수": len(re.findall(pat, raw))})
    return pd.DataFrame(rows)


def loan_table(sub):
    text = "\n".join(norm(t) for _, t in sub)
    rows = []
    for a, b in LOAN:
        rows.append({"말": a, "횟수": len(re.findall(a, text)), "짝": b or "", "짝의 횟수": len(re.findall(b, text)) if b else ""})
    return pd.DataFrame(rows)


def expression_table(kiwi, ev):
    rows = []
    for r in ev:
        eid, arena, label, expr, _ctx, _s, _e, _rng, conf, _memo = (list(r) + [None] * 10)[:10]
        e = event_of(label)
        text = norm(expr or "")
        con = content(kiwi, text)
        pred = [w for w, c in con if c in ("V", "A")]
        verbs = [w for w, c in con if c == "V"]
        pat = EVENT_NOUN.get(e)
        nouns = re.findall(pat, text) if pat else []
        both, mods = text, []          # 자막의 표현만 본다 (정리한 사람이 붙인 장면 이름은 넣지 않는다)
        for m in sorted(MODS.get(e, []), key=lambda m: (-len(m), m)):
            if m in both:
                mods.append(m)
                both = both.replace(m, " ")
        rows.append({"id": eid, "arena": arena, "event": e, "conf": conf, "ends": "V" if pred else "N",
                     "verb": verbs[-1] if verbs else "", "noun": nouns[0] if nouns else "", "mods": "|".join(sorted(mods)),
                     "fence": int("담장" in text), "n_eojeol": len(text.split())})
    return pd.DataFrame(rows)


def matched(lang: str, event: str, n: int, draws: int = 300):
    """영어(스페인어) 캡션 설명의 머리 동사를 n개씩 뽑았을 때의 유효 가짓수 평균."""
    p = LEX / f"lead_rows_{lang}.csv.gz"
    if not p.exists() or n < 5:
        return None
    d = pd.read_csv(p, usecols=["event_type", "lead"])
    d = d[(d.event_type == event) & d.lead.astype(str).str.endswith("|V")]
    if len(d) < n:
        return None
    rng = random.Random(SEED)
    leads = d.lead.tolist()
    vals = [effective_n(collections.Counter(rng.sample(leads, n))) for _ in range(draws)]
    return round(sum(vals) / len(vals), 1)


def nmi(a: dict, b: dict) -> float:
    """두 묶음 나누기가 얼마나 겹치는지 (0~1). a, b: 노드 → 묶음 번호."""
    keys = sorted(a)
    n = len(keys)
    ca, cb, cab = collections.Counter(a[k] for k in keys), collections.Counter(b[k] for k in keys), collections.Counter((a[k], b[k]) for k in keys)
    h = lambda c: -sum(v / n * math.log(v / n) for v in c.values())  # noqa: E731
    mi = sum(v / n * math.log(v * n / (ca[x] * cb[y])) for (x, y), v in cab.items())
    return mi / ((h(ca) + h(cb)) / 2) if h(ca) + h(cb) > 0 else 1.0


def name_like(kiwi, sub, min_n=5, share=0.3) -> set:
    """바로 뒤에 '선수'가 자주 오는 명사는 사람 이름으로 보고 네트워크에서 뺀다 (영어 쪽에서 이름을 가린 것과 같은 까닭)."""
    tot, before = collections.Counter(), collections.Counter()
    for _, t in sub:
        toks = kiwi.tokenize(norm(t))
        for i, tk in enumerate(toks):
            if tk.tag in ("NNG", "NNP") and len(tk.form) > 1:
                tot[tk.form] += 1
                if i + 1 < len(toks) and toks[i + 1].form == "선수":
                    before[tk.form] += 1
    return {w for w, c in tot.items() if c >= min_n and before[w] / c >= share}


def network(kiwi, sub):
    """자막 두 줄(한 줄과 그다음 줄)을 한 단위로 본 공출현 네트워크."""
    names = name_like(kiwi, sub)
    lines = [(v, [f"{w}|{'V' if c == 'A' else c}" for w, c in content(kiwi, norm(t)) if w not in names and w not in TEAMS]) for v, t in sub]
    freq = collections.Counter(u for _, us in lines for u in set(us))
    keep = {u for u, c in freq.items() if c >= 20}
    win, pair, n_win = collections.Counter(), collections.Counter(), 0
    for i in range(len(lines)):
        us = set(lines[i][1])
        if i + 1 < len(lines) and lines[i + 1][0] == lines[i][0]:
            us |= set(lines[i + 1][1])
        us = sorted(us & keep)
        if not us:
            continue
        n_win += 1
        win.update(us)
        for a in range(len(us)):
            for b in range(a + 1, len(us)):
                pair[(us[a], us[b])] += 1
    edges = []
    for (a, b), c in sorted(pair.items()):
        if c < 8:
            continue
        pab, pa, pb = c / n_win, win[a] / n_win, win[b] / n_win
        npmi = math.log(pab / (pa * pb)) / -math.log(pab)
        if npmi >= 0.05:
            edges.append((a, b, c, round(npmi, 4)))
    G = nx.Graph()
    G.add_nodes_from(sorted({x for e in edges for x in e[:2]}))
    for a, b, c, w in edges:
        G.add_edge(a, b, weight=w, count=c)
    giant = G.subgraph(sorted(max(nx.connected_components(G), key=len))).copy()
    H = nx.Graph()
    H.add_nodes_from(sorted(giant.nodes()))
    H.add_edges_from(sorted((min(a, b), max(a, b), d) for a, b, d in giant.edges(data=True)))
    comms = nx.community.louvain_communities(H, weight="weight", seed=SEED)
    comms = sorted((sorted(c) for c in comms), key=lambda c: (-len(c), c[0]))
    mod = nx.community.modularity(H, comms, weight="weight")
    base = {u: ci for ci, c in enumerate(comms) for u in c}
    stab, overlap = [], []
    for s in range(20):
        cs = nx.community.louvain_communities(H, weight="weight", seed=s)
        stab.append((len([c for c in cs if len(c) >= 10]), round(nx.community.modularity(H, cs, weight="weight"), 3)))
        overlap.append(nmi(base, {u: ci for ci, c in enumerate(sorted((sorted(c) for c in cs), key=lambda c: (-len(c), c[0]))) for u in c}))
    node_rows = []
    for ci, c in enumerate(comms):
        for u in c:
            node_rows.append({"unit": u, "comm": ci, "freq": freq[u], "degree": H.degree(u),
                              "strength": round(sum(d["weight"] for _, _, d in H.edges(u, data=True)), 3)})
    info = {"dropped_names": sorted(names), "lines": len(lines), "windows": n_win, "units_ge20": len(keep), "nodes": H.number_of_nodes(), "edges": H.number_of_edges(),
            "avg_degree": round(2 * H.number_of_edges() / H.number_of_nodes(), 2), "avg_clustering": round(nx.average_clustering(H), 3),
            "communities": len(comms), "community_sizes": [len(c) for c in comms], "modularity": round(mod, 3),
            "seeds_big_communities": dict(collections.Counter(n for n, _ in stab)), "seeds_modularity_range": [min(m for _, m in stab), max(m for _, m in stab)],
            "seeds_nmi_with_base": [round(min(overlap), 3), round(sum(overlap) / len(overlap), 3), round(max(overlap), 3)]}
    return pd.DataFrame(node_rows), pd.DataFrame(edges, columns=["a", "b", "count", "npmi"]), info


def gloss_shape():
    """사전의 영어, 스페인어 표현에 단 한국어 뜻이 한 낱말인지 구절인지."""
    p = ROOT / "web" / "lexicon.json"
    if not p.exists():
        return {}
    lex = json.loads(p.read_text(encoding="utf-8"))
    out = {}
    for lang in ("en", "es"):
        for cls in ("V", "N"):
            lens = []
            for u in lex[lang]["units"].values():
                if u.get("c") != cls or not u.get("ko"):
                    continue
                first = re.split(r"[,;]", re.sub(r"\([^)]*\)", " ", u["ko"]))[0].split()     # 괄호 설명을 빼고 첫 뜻만
                if first:
                    lens.append(len(first))
            if lens:
                out[f"{lang}_{cls}"] = {"n": len(lens), "one_word_share": round(sum(1 for x in lens if x == 1) / len(lens), 3),
                                        "mean_eojeol": round(sum(lens) / len(lens), 2)}
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    sub, ev = load()
    kiwi = make_kiwi()
    summary = {"source": {"videos": len({v for v, _ in sub}), "subtitle_lines": len(sub), "expressions": len(ev),
                          "conf": dict(collections.Counter(r[8] for r in ev))}}

    asr = asr_table(sub)
    asr.to_csv(OUT / "kbo_asr.csv", index=False)
    raw = "\n".join(t for _, t in sub)
    fixed = "\n".join(norm(t) for _, t in sub)
    count_pat = {"삼진": "삼진", "안타": "안타(?!깝|까[운워웠])", "2루타": "2루타", "스트라이크": "스트라이크", "솔로포": "솔로포", "투런포": "투런포", "홈런포": "홈런포"}
    summary["asr"] = {w: {"before": len(re.findall(p, raw)), "after": len(re.findall(p, fixed))} for w, p in count_pat.items()}
    loan_table(sub).to_csv(OUT / "kbo_loan.csv", index=False)

    ex = expression_table(kiwi, ev)
    ex.to_csv(OUT / "kbo_expressions.csv", index=False)
    hi = ex[ex.conf == "높음"]
    summary["events"] = {"all": dict(ex.event.value_counts()), "high": dict(hi.event.value_counts())}
    lead_rows, per = [], {}
    for e in MAIN:
        d = hi[hi.event == e]
        v = d[d.verb != ""]
        vc = collections.Counter(v.verb)
        modc = collections.Counter(m for s in d.mods for m in s.split("|") if m)
        kinds = collections.Counter(KIND_OF.get(x, "그 밖") for x in v.verb)
        per[e] = {"n": int(len(d)), "no_predicate_share": round(float((d.ends == "N").mean()), 3),
                  "event_noun_share": round(float((d.noun != "").mean()), 3), "fence_share": round(float(d.fence.mean()), 3),
                  "with_modifier_share": round(float((d.mods != "").mean()), 3), "n_verb": int(len(v)),
                  "verb_effective_n": round(effective_n(vc), 1), "top_verbs": sorted(vc.items(), key=lambda kv: (-kv[1], kv[0]))[:10],
                  "verb_kinds": {k: round(c / len(v), 3) for k, c in sorted(kinds.items(), key=lambda kv: (-kv[1], kv[0]))},
                  "mods": sorted(modc.items(), key=lambda kv: (-kv[1], kv[0]))[:8],
                  "arena": dict(d.arena.value_counts()),
                  "en_matched": matched("en", e, len(v)), "es_matched": matched("es", e, len(v))}
        for verb, c in vc.most_common():
            lead_rows.append({"event": e, "verb": verb, "count": c, "share": round(c / len(v), 4)})
    pd.DataFrame(lead_rows).to_csv(OUT / "kbo_lead.csv", index=False)
    summary["per_event"] = per
    w = hi[(hi.event == "walk") & (hi.verb != "")]
    summary["walk_verbs_by_arena"] = {a: sorted(collections.Counter(w[w.arena == a].verb).items(), key=lambda kv: (-kv[1], kv[0]))[:8]
                                      for a in sorted(set(w.arena))}
    summary["arena_by_event"] = {e: dict(hi[hi.event == e].arena.value_counts()) for e in sorted(set(hi.event))}

    nodes, edges, info = network(kiwi, sub)
    nodes.to_csv(OUT / "kbo_nodes.csv", index=False)
    edges.to_csv(OUT / "kbo_cooc.csv", index=False)
    summary["network"] = info
    summary["network_top"] = {int(c): nodes[nodes.comm == c].sort_values(["freq", "unit"], ascending=[False, True]).unit.head(25).tolist()
                              for c in sorted(set(nodes.comm))[:8]}
    summary["gloss_shape"] = gloss_shape()

    def clean(o):
        if isinstance(o, dict):
            return {str(k): clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [clean(x) for x in o]
        return o.item() if hasattr(o, "item") else o
    (OUT / "kbo_summary.json").write_text(json.dumps(clean(summary), ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(clean(summary), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
