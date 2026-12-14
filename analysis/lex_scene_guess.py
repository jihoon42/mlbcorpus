#!/usr/bin/env python3
"""장면 맞히기: 처음 보는 경기의 캡션 설명 한 줄을 읽고 그 타석의 결과(사건 유형)를 맞힌다.

사전이 글을 읽는 데 쓸모가 있는지를 사람 대신 재는 대리 측정이다. 독자가 아는 것을 바꿔 가며 맞힌 비율을 견준다.

  용어집 독자   기록 문장에 나오는 말과 사건의 이름(home run, strikeout ...)을 안다. 말과 장면의 짝은 기록 문장에서 배웠다.
                품사는 가리지 않는다 (기록 문장의 동사 homers 를 알면 캡션의 명사 homer 도 안다고 친다).
  사전 독자     사전(web/lexicon.json) 카드의 '어떤 장면에 쓰나' 막대를 본다. 막대는 기준 날짜 전의 캡션으로 만든 것이다.

맞히는 규칙은 두 독자가 같다. 문장에서 아는 말 가운데 장면이 가장 뚜렷한 말(막대가 가장 긴 말) 하나를 골라 그 말의 첫 장면을 답한다.
아는 말이 하나도 없으면 답하지 못한 것이고 틀린 것으로 센다. 규칙에 기대지 않는지 보려고, 아는 말을 모두 함께 보는
방식(단순 베이즈)으로도 한 번 더 잰다.

사람이 실제로 더 잘 읽게 되는지를 잰 것은 아니다. 사전에 담긴 정보만으로 장면을 가릴 수 있는지를 잰 것이다.

입력  data/tables/lex/seqs_en.pkl, units_en.s*.jsonl.gz, caps.c*.csv.gz, plays.c*.csv.gz   (읽기만 한다)
      web/lexicon.json
출력  data/tables/lex/scene_guess.json   (새 파일. 기존 결과는 건드리지 않는다)

사용:  저장소 뿌리에서  python analysis/lex_scene_guess.py
"""
from __future__ import annotations

import gc
import json
import math
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lexlib as X  # noqa: E402
import lex_lexicon as LL  # noqa: E402
import lex_network as NW  # noqa: E402

MIN_F = 30      # 독자가 '안다'고 치는 말의 최소 빈도 (사전에 싣는 기준과 같다)
MIN_EV = 20     # 말과 장면의 짝을 믿는 최소 횟수 (사전의 막대와 같다)
# 기록 문장에 드물거나 없어도 야구 용어집이라면 실려 있을 사건의 이름
EVENT_NAMES = {"home run": "home_run", "homer": "home_run", "grand slam": "home_run", "strikeout": "strikeout", "strike out": "strikeout",
               "walk": "walk", "single": "single", "double": "double", "triple": "triple", "double play": "grounded_into_double_play",
               "sacrifice fly": "sac_fly", "sac fly": "sac_fly", "sacrifice bunt": "sac_bunt", "sac bunt": "sac_bunt",
               "hit by pitch": "hit_by_pitch", "error": "field_error"}


def lemma(key: str) -> str:
    return key.rsplit("|", 1)[0]


def keys_of(us) -> list[str]:
    out, seen = [], set()
    for u in us:
        k = u[0] + "|" + u[1]
        if k not in seen:
            seen.add(k)
            out.append(k)
    return out


def top_of(counter: Counter):
    """(첫 장면, 그 몫, 모두 몇 번). 동률이면 이름순."""
    tot = sum(counter.values())
    e, c = sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))[0]
    return e, c / tot, tot


def score(items, guess):
    """items: [(정답, 단위 키 목록)], guess(keys) → 답 또는 None."""
    n = ans = ok = ok_arena = 0
    by = defaultdict(lambda: [0, 0])
    for et, ks in items:
        g = guess(ks)
        n += 1
        ans += g is not None
        hit = g == et
        ok += hit
        ok_arena += g is not None and NW.ARENA.get(g, "etc") == NW.ARENA.get(et, "etc")
        by[et][0] += 1
        by[et][1] += hit
    return {"n": n, "answered": round(ans / n, 4), "correct": round(ok / n, 4), "correct_when_answered": round(ok / ans, 4) if ans else None,
            "whose_scene_correct": round(ok_arena / n, 4)}, {e: [v[0], round(v[1] / v[0], 4)] for e, v in sorted(by.items())}


def main() -> int:
    root = "."
    lex = X.lex_dir(root)
    with open(lex / "seqs_en.pkl", "rb") as fh:
        seqs, _meta = pickle.load(fh)
    mwe = NW.find_mwe(seqs, NW.MWE_GROUPS["en"])          # 사전을 만들 때와 같은 묶음. seqs 안의 단위열을 그 자리에서 묶는다
    mwe_score = {(x, y): s for x, y, s, c in mwe}
    f, ev, _forms = LL.tables(seqs)
    train_events = Counter()
    for reg, et, _tr, w, _us, _rid in seqs:
        if reg == "capd" and et:
            train_events[et] += w
    del seqs, _meta
    gc.collect()

    # ---------------------------------------------------------------- 두 독자가 아는 것
    off_f, off_ev, cap_ev = Counter(), defaultdict(Counter), {}
    for k in sorted(f):
        off_f[lemma(k)] += f[k]["off"]
        cap = Counter({e[4:]: c for e, c in ev[k].items() if e.startswith("cap:")})
        if sum(cap.values()) >= MIN_EV:
            cap_ev[k] = cap
        for e, c in ev[k].items():
            if e.startswith("off:"):
                off_ev[lemma(k)][e[4:]] += c
    gloss_know = {}                                      # 용어집 독자: 낱말(품사 없이) → (첫 장면, 몫, 횟수)
    for lm in sorted(off_f):
        if off_f[lm] >= MIN_F and sum(off_ev[lm].values()) >= MIN_EV:
            gloss_know[lm] = top_of(off_ev[lm])
    for lm, e in sorted(EVENT_NAMES.items()):
        gloss_know[lm] = (e, 1.0, 10 ** 9)               # 사건의 이름은 언제나 그 사건으로 읽는다
    gloss_vocab = {lm for lm in off_f if off_f[lm] >= MIN_F} | set(EVENT_NAMES)

    lexicon = json.loads((Path(root) / "web" / "lexicon.json").read_text(encoding="utf-8"))["en"]["units"]
    dict_know = {k: (v["ev"][0][0], float(v["ev"][0][1]), int(v["f"])) for k, v in sorted(lexicon.items()) if v.get("ev")}

    def guess_gloss(ks):
        c = [(gloss_know[lemma(k)][1], gloss_know[lemma(k)][2], k) for k in ks if lemma(k) in gloss_know]
        return gloss_know[lemma(max(c)[2])][0] if c else None

    def guess_dict(ks):
        c = [(dict_know[k][1], dict_know[k][2], k) for k in ks if k in dict_know]
        return dict_know[max(c)[2]][0] if c else None

    # 아는 말을 모두 함께 보는 방식: 말마다 '이 말이 나왔을 때 그 장면일 비율'의 로그를 더한다
    events = sorted(train_events)

    def bayes(table, key_of):
        def g(ks):
            known = [key_of(k) for k in ks if key_of(k) in table]
            if not known:
                return None
            best, be = None, None
            for e in events:
                s = sum(math.log((table[k].get(e, 0) + 0.5) / (sum(table[k].values()) + 0.5 * len(events))) for k in known)
                if best is None or s > best:
                    best, be = s, e
            return be
        return g

    off_tab = {lm: off_ev[lm] for lm in gloss_know if lm in off_ev and sum(off_ev[lm].values()) >= MIN_EV}
    for lm, e in EVENT_NAMES.items():
        off_tab.setdefault(lm, Counter({e: 1000}))

    # ---------------------------------------------------------------- 처음 보는 경기
    U = X.load_units(root, "en")
    hold, n_cap, n_play = LL.holdout_seqs(root, "en", U, mwe_score)
    del U
    gc.collect()
    out = {"holdout": {"from": X.HOLDOUT_FROM, "caption_rows": n_cap, "plays": n_play},
           "readers": {"glossary": {"words": len(gloss_vocab), "words_with_scene": len(gloss_know)},
                       "dictionary": {"entries": len(lexicon), "entries_with_scene": len(dict_know)}}}
    major = sorted(train_events.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    for reg, name in (("capd", "caption_desc"), ("capt", "caption_title")):
        items = [(et, keys_of(us)) for r, et, _tr, _w, us, _rid in hold if r == reg and et and us]
        res = {"items": len(items), "events": dict(Counter(et for et, _ in items).most_common(12)),
               "always_" + major: round(sum(et == major for et, _ in items) / len(items), 4)}
        res["glossary"], by_g = score(items, guess_gloss)
        res["dictionary"], by_d = score(items, guess_dict)
        res["all_words_glossary"], _ = score(items, bayes(off_tab, lemma))
        res["all_words_dictionary"], _ = score(items, bayes(cap_ev, lambda k: k))
        res["by_event"] = {e: {"n": by_g[e][0], "glossary": by_g[e][1], "dictionary": by_d[e][1]}
                           for e in sorted(by_g, key=lambda e: (-by_g[e][0], e)) if by_g[e][0] >= 30}
        toks = [k for _, ks in items for k in ks]
        res["glossary_word_share"] = round(sum(lemma(k) in gloss_vocab for k in toks) / len(toks), 4)
        res["dictionary_word_share"] = round(sum(k in lexicon for k in toks) / len(toks), 4)
        out[name] = res

    # 캡션 설명의 머리 동사가 기록 문장에 나오는 말인가
    leads = Counter()
    for r, et, _tr, _w, us, _rid in hold:
        if r == "capd" and us:
            ld = NW.lead_unit("capd", us)
            if ld and ld.endswith("|V"):
                leads[ld] += 1
    n_lead = sum(leads.values())
    unknown = {k: c for k, c in leads.items() if lemma(k) not in gloss_vocab}
    out["lead_verbs"] = {"captions": n_lead, "kinds": len(leads), "kinds_not_in_official": len(unknown),
                         "share_not_in_official": round(sum(unknown.values()) / n_lead, 4),
                         "top_not_in_official": [[lemma(k), c] for k, c in sorted(unknown.items(), key=lambda kv: (-kv[1], kv[0]))[:30]],
                         "top_all": [[lemma(k), c, lemma(k) in gloss_vocab] for k, c in sorted(leads.items(), key=lambda kv: (-kv[1], kv[0]))[:30]]}
    (lex / "scene_guess.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
