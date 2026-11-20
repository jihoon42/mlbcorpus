#!/usr/bin/env python3
"""기록 문장을 두 언어로 견준다. 입력은 lex_network.py 의 두 언어 출력(--lang en, --lang es)과 타석 표.

같은 타석을 적은 영어 기록 문장과 스페인어 기록 문장은 줄 수가 같다. 그래서 네 가지를 나란히 놓을 수 있다.
  1. 문장 수와 표현 가짓수
  2. 사건별 머리 표현의 유효 가짓수 (기록 문장, 캡션 제목, 캡션 설명)
  3. 문장 틀의 수. 가린 문장에서 이름(<P>)은 그대로 두고 숫자는 #, 표현 단위는 자리 하나(<S>)로 바꾼 꼴을 센다.
     서비스의 "문형"이 경기 하나에서 하는 일을 말뭉치 전체로 센 것이다. 서비스처럼 표현이 하나도 없는 문장
     ("<P> to 3rd.")은 빼고 세고, 빼지 않은 수도 같이 적는다
  4. 기록 문장 공출현 네트워크의 크기와 모듈성

기준 날짜(lexlib.HOLDOUT_FROM. 기본 2026-09-01) 이후 경기는 네트워크와 마찬가지로 쓰지 않는다.

만드는 것: data/tables/lex/official_compare.json   (틀에는 이름과 숫자가 가려져 있다)
사용:      python3 analysis/lex_official.py
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lexlib as X  # noqa: E402
from lex_units import split_sents  # noqa: E402

EVENTS = ["single", "double", "home_run", "field_out", "strikeout", "walk"]
EDGE = "(?<![\\wáéíóúñü])", "(?![\\wáéíóúñü])"
NUM = re.compile(r"(?<![\w<])\d\w*")
_rx: dict[str, re.Pattern] = {}


def frame(sent: str, us: list) -> tuple[str, int]:
    """문장 하나의 틀과, 글에서 자리를 찾지 못한 단위의 수. 단위는 글에 나온 꼴을 왼쪽부터 차례로 찾아 <S> 로 바꾼다."""
    low = sent.lower()
    out, pos, lost = [], 0, 0
    for u in us:
        surf = u[4] if len(u) > 4 else u[0]
        rx = _rx.get(surf)
        if rx is None:
            rx = _rx[surf] = re.compile(EDGE[0] + re.escape(surf) + EDGE[1])
        m = rx.search(low, pos)
        if m is None:
            lost += 1
            continue
        out += [low[pos:m.start()], "<S>"]
        pos = m.end()
    out.append(low[pos:])
    f = NUM.sub("#", "".join(out)).replace("<p>", "<P>").replace("<n>", "<N>")
    return re.sub(r"\s+", " ", f).strip(), lost


def official_sentences(root: str, lang: str) -> Counter:
    """가린 기록 문장을 문장 단위로 자른 것 → 타석 수로 센 빈도."""
    if lang == "en":
        d = X.load_plays(root, ["date", "desc_en_m"]).rename(columns={"desc_en_m": "text"})
    else:
        d = X.load_pbp_es(root, ["date", "desc_es_m"]).rename(columns={"desc_es_m": "text"})
    d = d[d.date < X.HOLDOUT_FROM]
    out = Counter()
    for text, n in d.text.dropna().value_counts().items():
        for s in split_sents(text):
            out[s] += int(n)
    return out


def frames_of(root: str, lang: str) -> dict:
    lex = X.lex_dir(root)
    U = X.load_units(root, lang)
    score = {(x, y): s for x, y, s, c in json.loads((lex / f"mwe_{lang}.json").read_text(encoding="utf-8"))}
    all_f, unit_f, n_all, n_unit, lost, n_units = Counter(), Counter(), 0, 0, 0, 0
    for s, n in official_sentences(root, lang).items():
        us = [list(u) for u in U.get(s, [])]
        if lang == "es":
            X.fix_es(us)
        us = X.apply_mwe(us, score)
        f, miss = frame(s, us)
        lost += miss * n
        n_units += len(us) * n
        n_all += n
        all_f[f] += n
        if us:
            n_unit += n
            unit_f[f] += n

    def cover(c: Counter, k: int, tot: int) -> float:
        return round(sum(v for _, v in c.most_common(k)) / tot, 4)

    return {
        "sentences": n_unit, "frames": len(unit_f), "top5": cover(unit_f, 5, n_unit), "top20": cover(unit_f, 20, n_unit),
        "frames_ge100": sum(1 for v in unit_f.values() if v >= 100),
        "top": [[f, v, round(v / n_unit, 4)] for f, v in unit_f.most_common(10)],
        "all_sentences": n_all, "all_frames": len(all_f), "all_top5": cover(all_f, 5, n_all), "all_top20": cover(all_f, 20, n_all),
        "units_not_located": round(lost / max(1, n_units), 6),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    a = ap.parse_args()
    lex = X.lex_dir(a.root)
    net = {l: json.loads((lex / f"net_{l}.json").read_text(encoding="utf-8")) for l in ("en", "es")}
    lead = {"en": pd.read_csv(lex / "lead_en.csv"), "es": pd.read_csv(lex / "lead_reg_es.csv")}
    out = {"holdout_from": X.HOLDOUT_FROM, "plays": {l: net[l]["rows"]["off"] for l in net}}
    # 1. 문장 수(표현이 하나라도 있는 문장)와 표현 가짓수
    out["sentences"] = {l: net[l]["cooc_off"]["sentences"] for l in net}
    out["units"] = {l: {"all": net[l]["cooc_off"]["vocab_all"], "ge30": net[l]["cooc_off"]["vocab_ge_min"]} for l in net}
    # 2. 사건별 머리 표현의 유효 가짓수
    out["lead_effective_n"], out["lead_top_off"] = {}, {}
    for l, df in lead.items():
        piv = df[df.event_type.isin(EVENTS)].pivot(index="event_type", columns="register", values="effective_n").reindex(EVENTS)
        out["lead_effective_n"][l] = {reg: {e: (None if pd.isna(v) else float(v)) for e, v in piv[reg].items()} for reg in ("off", "capt", "capd")}
        top = df[(df.register == "off") & df.event_type.isin(EVENTS)].set_index("event_type").top12.reindex(EVENTS)
        out["lead_top_off"][l] = {e: "; ".join(str(t).split("; ")[:3]) for e, t in top.items()}
    # 3. 문장 틀
    out["frames"] = {l: frames_of(a.root, l) for l in ("en", "es")}
    # 4. 기록 문장 네트워크
    out["network_off"] = {l: {k: net[l]["cooc_off"][k] for k in ("giant_nodes", "giant_edges", "communities", "modularity", "avg_degree", "avg_clustering")} for l in net}
    (lex / "official_compare.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    print("타석", out["plays"], "| 문장", out["sentences"], "| 표현", out["units"])
    for l in ("en", "es"):
        print(l, "머리 표현의 유효 가짓수:", {reg: [out["lead_effective_n"][l][reg][e] for e in EVENTS] for reg in ("off", "capt", "capd")})
        f = out["frames"][l]
        print(l, f"틀 {f['frames']}가지, 상위 5개 {f['top5']:.1%}, 상위 20개 {f['top20']:.1%} (문장 {f['sentences']}) | 표현 없는 문장까지: {f['all_frames']}가지, {f['all_top5']:.1%}, {f['all_top20']:.1%} | 자리를 못 찾은 단위 {f['units_not_located']:.4%}")
        for t, v, sh in f["top"][:5]:
            print(f"     {sh:6.1%} {t}")
        print(l, "기록 문장 네트워크:", out["network_off"][l])
    return 0


if __name__ == "__main__":
    sys.exit(main())
