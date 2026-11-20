#!/usr/bin/env python3
"""표현 사전(모델 파일) 만들기와 점검. 입력은 lex_network.py, lex_bilingual.py 의 출력과 lex_gloss_ko.tsv.

서비스는 이 파일 하나(web/lexicon.json)와 MLB Stats API 만으로 돈다. 기사나 캡션 원문은 넣지 않는다.
표현마다 담는 것: 빈도, 등급(배울 순서), 묶음(커뮤니티), 쓰이는 사건, 같이 쓰는 말(공출현 이웃),
바꿔 쓸 말(같은 사건 맥락의 같은 자리 표현), 다른 언어 대응 표현, 타구 수치, 한국어 뜻, 글에 나오는 꼴.

두 언어의 칸은 이름과 꼴이 같다. 스페인어의 묶음(g)은 스페인어 캡션 네트워크의 커뮤니티에 영어 묶음의 이름을
다수결로 붙인 것이고(name_groups_es), 바꿔 쓸 말(alt)은 para_es.csv 에서 영어와 같은 조건으로 고른다.
타구 수치(num)는 영어에만 있다.

점검은 모델을 만들 때 쓰지 않은 경기(기준 날짜 lexlib.HOLDOUT_FROM 부터. 기본 2026-09-01)로 한다
(data/tables/lex/lexicon_eval.json).
"""
from __future__ import annotations

import csv
import json
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lexlib as X  # noqa: E402
import lex_network as NW  # noqa: E402

MIN_F = 30
GROUP_MIN_SIZE = 20     # 이보다 작은 커뮤니티에는 이름을 붙이지 않는다 (etc)
GROUP_MIN_SHARE = 0.6   # 스페인어 커뮤니티의 이름: 영어 묶음의 다수결이 이 비율은 되어야 한다
OBJ_MIN_N = 20          # 스페인어 명사의 바꿔 쓸 말: 두 명사 모두 목적어로 이만큼은 나와야 견준다
OBJ_MIN_COS = 0.2       # 그리고 두 명사를 목적어로 삼는 동사의 분포가 이만큼은 닮아야 한다
EVENT_KO = {
    "home_run": "홈런", "single": "단타", "double": "2루타", "triple": "3루타", "strikeout": "삼진", "walk": "볼넷",
    "intent_walk": "고의사구", "field_out": "범타", "sac_fly": "희생플라이", "sac_bunt": "희생번트",
    "grounded_into_double_play": "병살타", "double_play": "병살", "force_out": "포스아웃", "field_error": "실책 출루",
    "hit_by_pitch": "몸에 맞는 공", "fielders_choice": "야수 선택", "fielders_choice_out": "야수 선택 아웃",
    "strikeout_double_play": "삼진 병살", "caught_stealing_2b": "2루 도루 실패", "triple_play": "삼중살",
    "sac_fly_double_play": "희생플라이 병살", "catcher_interf": "타격 방해", "pickoff_1b": "1루 견제사",
}
GROUP_KO = {"bat": "타격·득점", "field": "수비", "pitch": "투구·마무리", "run": "주루·판정", "etc": "그 밖", "off": "기록 문장 용어"}


def holdout_seqs(root, lang, U, score):
    """모델을 만들 때 쓰지 않은 경기의 단위열 (캡션 제목, 캡션 설명, 기록 문장). 이미 정해진 묶음(score)을 적용한다."""
    tcol, dcol = f"title_{lang}_m", f"desc_{lang}_m"
    cp = X.load_caps(root, ["date", "guid", "at_bat_index", "linked_is_last", "event_type", tcol, dcol])
    cp = cp[cp.guid.notna() & cp.at_bat_index.notna() & (cp.date >= X.HOLDOUT_FROM)]
    if lang == "en":
        usable = lambda v: isinstance(v, str)  # noqa: E731
        units = lambda t: X.text_units(t, U)  # noqa: E731
        pl = X.load_plays(root, ["date", "event_type", "desc_en_m"]).rename(columns={"desc_en_m": "text"})
    else:
        usable = X.is_spanish
        units = lambda t: X.fix_es(X.text_units(t, U))  # noqa: E731
        pl = X.load_pbp_es(root, ["date", "event_type", "desc_es_m"]).rename(columns={"desc_es_m": "text"})
    out = []
    for r in cp.itertuples(index=False):
        et = r.event_type if r.linked_is_last == 1 and isinstance(r.event_type, str) else ""
        for reg, txt in (("capt", getattr(r, tcol)), ("capd", getattr(r, dcol))):
            if usable(txt):
                out.append([reg, et, "", 1, X.apply_mwe(units(txt), score), -1])
    pl = pl[pl.date >= X.HOLDOUT_FROM]
    for (et, d), n in pl.groupby(["event_type", "text"]).size().items():
        out.append(["off", et, "", int(n), X.apply_mwe(units(d), score), -1])
    return out, int(cp.shape[0]), int(pl.shape[0])


def tables(seqs):
    """단위별 빈도(글 종류별 행 수), 사건 분포, 글에 나온 꼴."""
    f = defaultdict(Counter)
    ev = defaultdict(Counter)
    forms = defaultdict(Counter)
    for reg, et, tr, w, us, rid in seqs:
        seen = set()
        for u in us:
            k = u[0] + "|" + u[1]
            if len(u) > 4:
                forms[k][u[4]] += w
            if k not in seen:
                seen.add(k)
                f[k][reg] += w
                if et:
                    ev[k][("off:" if reg == "off" else "cap:") + et] += w
    return f, ev, forms


def top_events(evc, prefix):
    c = {k[4:]: v for k, v in evc.items() if k.startswith(prefix)}
    tot = sum(c.values())
    return [[e, round(v / tot, 2)] for e, v in sorted(c.items(), key=lambda kv: -kv[1])[:3] if v / tot >= 0.08] if tot >= 20 else []


def cooc_neighbours(lex, lang):
    """같이 쓰는 말: 공출현 네트워크의 이웃을 NPMI 가 높은 순으로. 캡션 네트워크를 먼저 쓰고 기록 문장 네트워크로 채운다."""
    co = defaultdict(list)
    for name in (f"cooc_cap_{lang}.csv", f"cooc_off_{lang}.csv"):
        e = pd.read_csv(lex / name)
        e = e[e["count"] >= 30].sort_values("npmi", ascending=False)
        for a, b, c, s in e.itertuples(index=False):
            for x, y in ((a, b), (b, a)):
                if len(co[x]) < 7 and y not in co[x]:
                    co[x].append(y)
    return co


def para_alternatives(lex, lang, keep=None):
    """바꿔 쓸 말의 후보: 같은 자리에서 같은 사건 맥락을 가리키는 표현(코사인 0.6 이상)을 자주 쓰는 것부터 일곱 개.
    keep(a, b) 를 주면 그 조건에 맞는 후보만 센다 (조건에 걸린 후보가 일곱 자리를 차지하지 않게)."""
    para = pd.read_csv(lex / f"para_{lang}.csv")
    para = para[para.cos >= 0.6].sort_values("f_b", ascending=False)
    alt = defaultdict(list)
    for slot, a, b, cos_, fa, fb in para.itertuples(index=False):
        if len(alt[a]) < 7 and b not in alt[a] and (keep is None or keep(a, b)):
            alt[a].append(b)
    return alt


def object_profiles(lex, lang):
    """명사마다 어떤 머리 동사의 목적어로 쓰이는가 (캡션 설명의 '동사 + 목적어 명사' 쌍). 명사 → {동사: 비율}."""
    lr = pd.read_csv(lex / f"lead_rows_{lang}.csv.gz", usecols=["lead", "obj"], keep_default_na=False)
    lr = lr[(lr.obj != "") & lr.lead.str.endswith("|V")]
    n = lr.obj.value_counts()
    prof = defaultdict(dict)
    for (o, v), c in lr.groupby(["obj", "lead"]).size().items():
        if n[o] >= OBJ_MIN_N:
            prof[o][v] = c / n[o]
    return prof


def same_verbs(prof, a, b):
    """두 명사가 같은 동사들의 목적어로 쓰이는가. conecta un jonrón 과 conecta un cuadrangular 는 그렇고,
    atrapa un elevado 와 hace una atrapada 는 그렇지 않다. 같은 장면의 캡션에 같이 나올 뿐인 말을 걸러 낸다."""
    pa, pb = prof.get(a), prof.get(b)
    if not pa or not pb:
        return False
    dot = sum(v * pb[k] for k, v in pa.items() if k in pb)
    return dot / (sum(v * v for v in pa.values()) ** 0.5 * sum(v * v for v in pb.values()) ** 0.5) >= OBJ_MIN_COS


def same_event(ev, a, b):
    """바꿔 쓸 말은 가장 흔한 사건이 같고, 둘 다 그 사건에 절반 이상 쓰일 때만."""
    ea, eb = top_events(ev[a], "cap:"), top_events(ev[b], "cap:")
    return bool(ea and eb and ea[0][0] == eb[0][0] and ea[0][1] >= 0.5 and eb[0][1] >= 0.5)


def name_groups_es(nodes_es, al, en_units, cap_f):
    """스페인어 캡션 네트워크의 커뮤니티에 영어 묶음의 이름을 붙인다.

    커뮤니티의 표현마다 같은 영상의 영어 캡션에서 가장 잘 맞는 영어 표현(align_units 의 score 가 가장 높은 것)을 찾아
    그 표현의 묶음에 한 표를 준다. 가장 많은 표를 얻은 묶음이 bat, field, pitch, run 가운데 하나이고 GROUP_MIN_SHARE 이상이면
    그 이름을 쓰고, 못 미치거나 커뮤니티가 GROUP_MIN_SIZE 보다 작으면 etc 로 둔다.
    돌려주는 것: 커뮤니티 번호 → 이름, 그리고 보고서에 낼 표."""
    best = {}
    for r in al.itertuples(index=False):  # al 은 score 가 높은 순이다
        es = X.ES_MERGE.get(r.es, r.es)
        if es not in best and r.en in en_units:
            best[es] = r.en
    names, table = {}, []
    for cm, grp in nodes_es[nodes_es.comm_cap.notna()].groupby("comm_cap"):
        keys = [k for k in grp.key if k in cap_f]
        votes = Counter(en_units[best[k]]["g"] for k in keys if k in best)
        tot = sum(votes.values())
        top, n_top = votes.most_common(1)[0] if votes else ("", 0)
        share = n_top / tot if tot else 0.0
        ok = len(keys) >= GROUP_MIN_SIZE and top in ("bat", "field", "pitch", "run") and share >= GROUP_MIN_SHARE
        names[int(cm)] = top if ok else "etc"
        table.append({"community": int(cm), "units": len(keys), "name": names[int(cm)], "majority": top, "share": round(share, 3),
                      "votes": dict(votes.most_common()), "top": [k.rsplit("|", 1)[0] for k in sorted(keys, key=lambda k: -cap_f[k])[:10]]})
    table.sort(key=lambda r: -r["units"])
    return names, table


def coverage(seqs, known, regs):
    tot = hit = sent = sent_ok = 0
    for reg, et, tr, w, us, rid in seqs:
        if reg not in regs or not us:
            continue
        ks = [u[0] + "|" + u[1] for u in us]
        tot += w * len(ks)
        h = sum(k in known for k in ks)
        hit += w * h
        sent += w
        sent_ok += w * (h == len(ks))
    return (round(hit / tot, 4) if tot else None, round(sent_ok / sent, 4) if sent else None, tot)


def main() -> int:
    root = "."
    lex = X.lex_dir(root)
    with open(lex / "seqs_en.pkl", "rb") as fh:
        seqs_en, meta = pickle.load(fh)
    mwe_en = NW.find_mwe(seqs_en, NW.MWE_GROUPS["en"])
    score_en = {(x, y): s for x, y, s, c in mwe_en}
    U_en, U_es = X.load_units(root, "en"), X.load_units(root, "es")
    with open(lex / "seqs_es.pkl", "rb") as fh:  # 네트워크(lex_network.py --lang es)와 같은 단위열: 기록 문장과 캡션, 보정을 거친 것
        seqs_es, _ = pickle.load(fh)
    mwe_es = NW.find_mwe(seqs_es, NW.MWE_GROUPS["es"])
    score_es = {(x, y): s for x, y, s, c in mwe_es}

    gloss = {}
    with open(Path(__file__).resolve().parent / "lex_gloss_ko.tsv", encoding="utf-8") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            gloss[(r["lang"], r["unit"], r["cls"])] = r["ko"]

    def ko(lang, key):
        u, c = key.rsplit("|", 1)
        return gloss.get((lang, u, c)) or gloss.get((lang, u, "*"))

    # ------------------------------------------------ 영어
    f_en, ev_en, forms_en = tables(seqs_en)
    nodes = pd.read_csv(lex / "nodes_en.csv")
    nodes["key"] = nodes.unit + "|" + nodes.cls
    nd = nodes.set_index("key")
    summary = json.loads((lex / "net_en.json").read_text(encoding="utf-8"))
    arena = pd.DataFrame(summary["q1"]["table_arena"]).fillna(0)
    arena.index = arena.index.astype(int)
    big = nodes.comm_cap.dropna().astype(int).value_counts().index[:4].tolist()
    gname, left_ = {}, list(big)
    for label, col in (("pitch", "pitch"), ("bat", "bat"), ("field", "field")):
        c = max(left_, key=lambda k: arena.loc[k, col] if k in arena.index else 0)
        gname[c] = label
        left_.remove(c)
    gname[left_[0]] = "run"

    keys_en = [k for k, c in f_en.items() if sum(c.values()) >= MIN_F and k not in X.DROP["en"]]
    cap_f = {k: f_en[k]["capt"] + f_en[k]["capd"] for k in keys_en}
    co = cooc_neighbours(lex, "en")
    alt = para_alternatives(lex, "en")
    # 다른 언어 대응: 같은 자리끼리(머리 동사 ↔ 머리 동사, 목적어 ↔ 목적어, 제목 머리 ↔ 제목 머리) 맞춘 쌍을 먼저 쓴다.
    # ventaja 처럼 어디에나 나오는 말이 끼지 않도록 우연보다 자주 만나는 쌍(PMI 0.2 이상)만 남긴다.
    x_en, x_es = defaultdict(dict), defaultdict(dict)
    ld = pd.read_csv(lex / "align_lead.csv")
    ld = ld[(ld["count"] >= 20) & (ld.en.str[-1] == ld.es.str[-1]) & ~ld.es.isin(["strikes|V", "swing|V", "out|V"])]
    ld = ld[((ld.en.str[-1] == "V") & (ld.pmi >= 0.2)) | ((ld.en.str[-1] != "V") & (ld.pmi >= 0.6))]
    # 순서는 '자주 만나는 정도 × 우연보다 얼마나 더 만나는가'. 흔한 대응(conectar)과 전용 대응(detonar)이 같이 올라온다.
    for r in ld.assign(k=ld.p_es_given_en * ld.pmi).sort_values("k", ascending=False).itertuples(index=False):
        if r.p_es_given_en >= 0.04 and len(x_en[r.en]) < 4:
            x_en[r.en].setdefault(r.es, round(r.p_es_given_en, 2))
    for r in ld.assign(k=ld.p_en_given_es * ld.pmi).sort_values("k", ascending=False).itertuples(index=False):
        if r.p_en_given_es >= 0.04 and len(x_es[r.es]) < 4:
            x_es[r.es].setdefault(r.en, round(r.p_en_given_es, 2))
    al = pd.read_csv(lex / "align_units.csv")
    al = al[(al["count"] >= 30) & (al.score >= 0.05)].sort_values("score", ascending=False)
    best_en, best_es = al.groupby("en").score.max(), al.groupby("es").score.max()
    for r in al.itertuples(index=False):  # 자리로 못 맞춘 말(꾸미는 말 등)은 문장 전체의 동시 등장으로 보충
        if r.en not in ld.en.values and r.score >= 0.5 * best_en[r.en] and len(x_en[r.en]) < 2:
            x_en[r.en].setdefault(r.es, round(r.p_es_given_en, 2))
        if r.es not in ld.es.values and r.score >= 0.5 * best_es[r.es] and len(x_es[r.es]) < 2:
            x_es[r.es].setdefault(r.en, round(r.p_en_given_es, 2))
    x_en = {k: [[a, b] for a, b in v.items()] for k, v in x_en.items()}
    x_es = {k: [[a, b] for a, b in v.items()] for k, v in x_es.items()}
    lr = pd.read_csv(lex / "lead_rows_en.csv.gz")
    base = lr.groupby("event_type")[["launch_speed", "launch_angle", "distance"]].mean()
    g = lr.groupby(["lead", "event_type"]).agg(n=("rid", "size"), s=("launch_speed", "mean"), a=("launch_angle", "mean"),
                                               d=("distance", "mean"), nd=("distance", "count")).reset_index()
    num = defaultdict(dict)
    for r in g[(g.n >= 100) & (g.nd >= 60) & g.event_type.isin(["home_run", "single", "double", "triple"])].itertuples(index=False):
        b = base.loc[r.event_type]
        num[r.lead][r.event_type] = [int(r.n), round(r.s, 1), round(r.a, 1), round(r.d), round(r.s - b.launch_speed, 1),
                                     round(r.a - b.launch_angle, 1), round(r.d - b.distance)]

    # ------------------------------------------------ 배울 순서: 빈도 대 중심성, 처음 보는 경기로 비교
    hold_en, n_cap_h, n_play_h = holdout_seqs(root, "en", U_en, score_en)
    cap_keys = [k for k in keys_en if cap_f[k] > 0]
    orders = {
        "frequency": sorted(cap_keys, key=lambda k: -cap_f[k]),
        "strength": sorted(cap_keys, key=lambda k: -(nd.str_cap.get(k, 0) if pd.notna(nd.str_cap.get(k, np.nan)) else 0)),
        "kcore": sorted(cap_keys, key=lambda k: (-(nd.core_cap.get(k, 0) if pd.notna(nd.core_cap.get(k, np.nan)) else 0), -cap_f[k])),
    }
    curve = {name: {n: coverage(hold_en, set(o[:n]), {"capd"})[0] for n in (50, 100, 200, 400, 800)} for name, o in orders.items()}
    order = orders["frequency"]
    rank = {k: i for i, k in enumerate(order)}

    def tier(k):
        r = rank.get(k)
        if r is None:
            return 4
        return 1 if r < 100 else 2 if r < 300 else 3 if r < 700 else 4

    en_units = {}
    for k in keys_en:
        u, c = k.rsplit("|", 1)
        cm = nd.comm_cap.get(k, np.nan)
        grp = gname.get(int(cm), "etc") if pd.notna(cm) else "off"
        rec = {"u": u, "c": c, "f": int(cap_f[k]), "fo": int(f_en[k]["off"]), "t": tier(k), "g": grp,
               "ev": top_events(ev_en[k], "cap:") or top_events(ev_en[k], "off:"),
               "co": [y for y in co.get(k, []) if y in f_en and sum(f_en[y].values()) >= MIN_F][:6],
               "alt": [y for y in alt.get(k, []) if y in f_en and sum(f_en[y].values()) >= MIN_F and (k.endswith("|V") or same_event(ev_en, k, y))][:6],
               "x": x_en.get(k, []), "fm": [s for s, n in forms_en[k].most_common(5) if n >= 3]}
        if k in num:
            rec["num"] = num[k]
        if ko("en", k):
            rec["ko"] = ko("en", k)
        en_units[k] = rec

    # ------------------------------------------------ 스페인어 (칸의 이름과 꼴은 영어와 같다)
    f_es, ev_es, forms_es = tables(seqs_es)
    keys_es = [k for k, c in f_es.items() if sum(c.values()) >= MIN_F and k not in X.DROP["es"]]
    cap_f_es = {k: f_es[k]["capt"] + f_es[k]["capd"] for k in keys_es}
    co_es = cooc_neighbours(lex, "es")
    obj_es = object_profiles(lex, "es")

    def alt_ok_es(k, y):
        """영어와 같은 조건(사전에 드는 표현이고, 명사끼리는 가장 흔한 사건이 같다)에 명사끼리는 조건을 하나 더 건다.
        영어의 조건만으로는 elevado 에 atrapada 와 victoria 가, rodado 에 jugada 와 parada 가 바꿔 쓸 말로 붙는다."""
        if y not in f_es or sum(f_es[y].values()) < MIN_F or y in X.DROP["es"]:
            return False
        return k.endswith("|V") or (same_event(ev_es, k, y) and same_verbs(obj_es, k, y))

    alt_es = para_alternatives(lex, "es", keep=alt_ok_es)
    nodes_es = pd.read_csv(lex / "nodes_es.csv")
    nodes_es["key"] = nodes_es.unit + "|" + nodes_es.cls
    nd_es = nodes_es.set_index("key")
    order_es = sorted([k for k in keys_es if cap_f_es[k] > 0], key=lambda k: -cap_f_es[k])
    rank_es = {k: i for i, k in enumerate(order_es)}

    def tier_es(k):
        r = rank_es.get(k)
        if r is None:
            return 4
        return 1 if r < 100 else 2 if r < 300 else 3 if r < 700 else 4

    es_units = {}
    for k in keys_es:
        u, c = k.rsplit("|", 1)
        rec = {"u": u, "c": c, "f": int(cap_f_es[k]), "fo": int(f_es[k]["off"]), "t": tier_es(k), "g": "",
               "ev": top_events(ev_es[k], "cap:") or top_events(ev_es[k], "off:"),
               "co": [y for y in co_es.get(k, []) if y in f_es and sum(f_es[y].values()) >= MIN_F][:6],
               "alt": alt_es.get(k, [])[:6],
               "x": x_es.get(k, []), "fm": [s for s, n in forms_es[k].most_common(5) if n >= 3]}
        if ko("es", k):
            rec["ko"] = ko("es", k)
        es_units[k] = rec
    # 묶음: 스페인어 캡션 네트워크의 커뮤니티에 영어 묶음의 이름을 붙인다. 캡션 네트워크에 없는 말은 영어처럼 off.
    gname_es, groups_es = name_groups_es(nodes_es, al, en_units, cap_f_es)
    for k, v in es_units.items():
        cm = nd_es.comm_cap.get(k, np.nan)
        v["g"] = gname_es.get(int(cm), "etc") if pd.notna(cm) else "off"

    def form_index(forms, units):
        idx = defaultdict(Counter)
        for k in units:
            for s, n in forms[k].items():
                if n >= 3:
                    idx[s][k] += n
        return {s: [k for k, n in c.most_common(3)] for s, c in idx.items()}

    # 합치거나 뺀 표현을 가리키던 연결을 정리한다.
    for v in en_units.values():
        v["co"] = [k for k in v["co"] if k in en_units]
        v["alt"] = [k for k in v["alt"] if k in en_units]
        xs = defaultdict(float)
        for k, p_ in v["x"]:
            xs[X.ES_MERGE.get(k, k)] += p_
        v["x"] = [[k, round(p_, 2)] for k, p_ in xs.items() if k in es_units]
    for v in es_units.values():
        v["co"] = [k for k in v["co"] if k in es_units]
        v["alt"] = [k for k in v["alt"] if k in es_units]
        v["x"] = [[k, p_] for k, p_ in v["x"] if k in en_units]

    out = {
        "meta": {"built": "", "train_until": X.train_until(), "min_freq": MIN_F,
                 "n_en": len(en_units), "n_es": len(es_units),
                 "glossed_en": sum("ko" in v for v in en_units.values()), "glossed_es": sum("ko" in v for v in es_units.values())},
        "groups": GROUP_KO, "events": EVENT_KO,
        "en": {"units": en_units, "forms": form_index(forms_en, en_units)},
        "es": {"units": es_units, "forms": form_index(forms_es, es_units)},
    }
    web = Path(root) / "web"
    web.mkdir(exist_ok=True)
    try:  # 만든 날짜: 내용이 직전 사전과 같으면 그 날짜를 그대로 둔다
        old = json.loads((web / "lexicon.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        old = None
    same = bool(old) and {**old, "meta": {**old.get("meta", {}), "built": ""}} == json.loads(json.dumps(out, ensure_ascii=False))
    out["meta"]["built"] = X.built_date((old or {}).get("meta"), same)
    blob = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    (web / "lexicon.json").write_text(blob, encoding="utf-8")
    (web / "lexicon.js").write_text("window.LEXICON=" + blob + ";\n", encoding="utf-8")  # file:// 로 열어도 읽히게

    # ------------------------------------------------ 점검: 모델이 본 적 없는 2026년 9월 경기
    hold_es, _, _ = holdout_seqs(root, "es", U_es, score_es)
    K_en, K_es = set(en_units), set(es_units)
    G_en, G_es = ({k for k, v in U_.items() if "ko" in v} for U_ in (en_units, es_units))
    seen_en = set(f_en)
    ev_ = {"holdout": {"caption_rows": n_cap_h, "plays": n_play_h, "from": X.HOLDOUT_FROM},
           "lexicon": out["meta"],
           "recognition": {
               "en_caption_desc": coverage(hold_en, K_en, {"capd"}), "en_caption_title": coverage(hold_en, K_en, {"capt"}),
               "en_official": coverage(hold_en, K_en, {"off"}),
               "es_caption_desc": coverage(hold_es, K_es, {"capd"}), "es_caption_title": coverage(hold_es, K_es, {"capt"}),
               "es_official": coverage(hold_es, K_es, {"off"})},
           "glossed_token_share": {
               "en_caption_desc": coverage(hold_en, G_en, {"capd"})[0],
               "en_official": coverage(hold_en, G_en, {"off"})[0],
               "es_caption_desc": coverage(hold_es, G_es, {"capd"})[0],
               "es_official": coverage(hold_es, G_es, {"off"})[0]},
           "never_seen_token_share_en_desc": round(1 - coverage(hold_en, seen_en, {"capd"})[0], 4),
           "learning_order_coverage_en_desc": curve,
           "es_filled": {"fo": sum(v["fo"] > 0 for v in es_units.values()), "alt": sum(bool(v["alt"]) for v in es_units.values()),
                         "g": dict(Counter(v["g"] for v in es_units.values()).most_common()),
                         "official_only": sum(v["f"] < MIN_F for v in es_units.values())},
           "es_groups": groups_es}
    (lex / "lexicon_eval.json").write_text(json.dumps(ev_, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(ev_, ensure_ascii=False))
    print("lexicon bytes", (web / "lexicon.json").stat().st_size, "| forms en/es", len(out["en"]["forms"]), len(out["es"]["forms"]))
    for k in ("crush|V", "home run|N", "strike out|V", "rip|V", "catch|N", "two-run|M"):
        v = en_units.get(k) or {}
        print(k, "| alt", v.get("alt"), "| x", v.get("x"))
    for k in ("conectar|V", "bambinazo|N", "ponchar|V", "jonrón|N", "remolcar|V"):
        v = es_units.get(k) or {}
        print(k, "| g", v.get("g"), "| alt", v.get("alt"), "| x", v.get("x"))
    for r in groups_es:
        print("es 묶음", r["community"], r["units"], r["name"], f"{r['majority']} {r['share']:.0%}", r["votes"], r["top"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
