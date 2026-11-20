"""서비스가 읽는 사전 파일(web/lexicon.json, lexicon.js, relations.js)의 꼴을 지킨다.

네트워크도 data/ 도 쓰지 않고 web/ 의 파일만 읽는다. analysis/lex_build.py 로 사전을 다시 만든 뒤 이 테스트가
깨지면 화면(web/app.js)이 기대하는 꼴이 바뀐 것이다.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parents[1] / "web"
LANGS = ("en", "es")
GROUPS = {"bat", "field", "pitch", "run", "etc", "off"}
UNIT_FIELDS = {"u", "c", "f", "fo", "t", "g", "ev", "co", "alt", "x", "fm"}  # 두 언어 모두 있어야 하는 칸
OPTIONAL_FIELDS = {"ko", "num"}  # 한국어 뜻, 타구 수치
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@pytest.fixture(scope="module")
def lexicon() -> dict:
    return json.loads((WEB / "lexicon.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def relations() -> dict:
    text = (WEB / "relations.js").read_text(encoding="utf-8")
    assert text.startswith("window.RELATIONS=") and text.endswith(";\n")
    return json.loads(text[len("window.RELATIONS="):-2])


def strings(node, skip_keys=()):
    """JSON 안의 모든 문자열(키 포함)을 돌려준다. skip_keys 에 든 칸의 값은 건너뛴다."""
    if isinstance(node, dict):
        for k, v in node.items():
            yield k
            if k not in skip_keys:
                yield from strings(v, skip_keys)
    elif isinstance(node, list):
        for v in node:
            yield from strings(v, skip_keys)
    elif isinstance(node, str):
        yield node


def looks_like_sentence(s: str) -> bool:
    """이름을 가린 자리표(<P>, <N>)가 있거나, 80자를 넘거나, 마침표로 끝나면 문장으로 본다."""
    return "<P>" in s or "<N>" in s or len(s) > 80 or s.endswith(".")


# ------------------------------------------------------------------ lexicon.json
def test_lexicon_top_level(lexicon):
    assert set(lexicon) == {"meta", "groups", "events", "en", "es"}
    meta = lexicon["meta"]
    assert {"built", "train_until", "min_freq", "n_en", "n_es", "glossed_en", "glossed_es"} <= set(meta)
    assert DATE.match(meta["built"]) and DATE.match(meta["train_until"])
    assert meta["train_until"] < meta["built"]
    assert set(lexicon["groups"]) == GROUPS
    assert lexicon["events"] and all(isinstance(k, str) and isinstance(v, str) and v for k, v in lexicon["events"].items())
    for lang in LANGS:
        assert set(lexicon[lang]) == {"units", "forms"}
        units = lexicon[lang]["units"]
        assert meta[f"n_{lang}"] == len(units) > 500
        assert meta[f"glossed_{lang}"] == sum("ko" in v for v in units.values()) > 0


@pytest.mark.parametrize("lang", LANGS)
def test_units_have_the_same_fields_in_both_languages(lexicon, lang):
    units = lexicon[lang]["units"]
    for key, v in units.items():
        assert UNIT_FIELDS <= set(v) <= UNIT_FIELDS | OPTIONAL_FIELDS, key
        assert key == f"{v['u']}|{v['c']}" and v["c"] in ("V", "N", "M"), key
        assert isinstance(v["f"], int) and isinstance(v["fo"], int) and v["f"] >= 0 and v["fo"] >= 0, key
        assert v["f"] + v["fo"] >= lexicon["meta"]["min_freq"], key
        assert v["t"] in (1, 2, 3, 4) and v["g"] in GROUPS, key
        assert all(isinstance(e, str) and 0 < p <= 1 for e, p in v["ev"]) and len(v["ev"]) <= 3, key
        assert all(isinstance(s, str) and s and s == s.lower() for s in v["fm"]) and len(v["fm"]) <= 5, key
        assert "ko" not in v or (isinstance(v["ko"], str) and v["ko"].strip()), key
    # 등급은 캡션 빈도 순위를 100위, 300위, 700위에서 끊은 것이다
    tiers = [v["t"] for v in units.values()]
    assert (tiers.count(1), tiers.count(2), tiers.count(3)) == (100, 200, 400)
    # 타구 수치는 영어에만 있다: 사건마다 [타석 수, 속도, 발사각, 비거리, 속도 차, 발사각 차, 비거리 차]
    with_num = [v for v in units.values() if "num" in v]
    assert bool(with_num) == (lang == "en")
    for v in with_num:
        assert all(len(row) == 7 and all(isinstance(x, (int, float)) for x in row) for row in v["num"].values())


@pytest.mark.parametrize("lang", LANGS)
def test_links_point_to_existing_units(lexicon, lang):
    units = lexicon[lang]["units"]
    other = lexicon["es" if lang == "en" else "en"]["units"]
    for key, v in units.items():
        for field in ("co", "alt"):  # 같이 쓰는 말, 바꿔 쓸 말: 같은 언어의 표현
            assert len(v[field]) <= 6 and len(set(v[field])) == len(v[field]), (key, field)
            assert all(k in units and k != key for k in v[field]), (key, field)
        for k, p in v["x"]:  # 다른 언어의 표현과 그 비율
            assert k in other and isinstance(p, (int, float)) and p > 0, (key, k)
    for surface, keys in lexicon[lang]["forms"].items():  # 글에 나오는 꼴 → 표현
        assert surface == surface.lower() and 1 <= len(keys) <= 3, surface
        assert all(k in units for k in keys), surface
    forms = lexicon[lang]["forms"]
    assert all(s in forms for v in units.values() for s in v["fm"])


def test_spanish_units_are_filled_like_english(lexicon):
    """스페인어 표현에도 기록 문장 빈도, 묶음, 바꿔 쓸 말이 채워져 있다 (화면이 말의 자리와 기록 문장 진도에 쓴다)."""
    es = lexicon["es"]["units"].values()
    assert sum(v["fo"] > 0 for v in es) >= 100
    assert sum(bool(v["alt"]) for v in es) >= 200
    assert {v["g"] for v in es} >= {"bat", "field", "pitch", "run", "off"}


def test_lexicon_has_no_sentences(lexicon):
    """사전에는 표현과 통계만 넣는다. 한국어 뜻(ko) 말고는 문장처럼 보이는 문자열이 없어야 한다."""
    bad = [s for s in strings(lexicon, skip_keys=("ko",)) if looks_like_sentence(s)]
    assert not bad, bad[:10]
    assert all(len(v["ko"]) <= 80 for lang in LANGS for v in lexicon[lang]["units"].values() if "ko" in v)


def test_lexicon_js_is_the_same_content():
    text = (WEB / "lexicon.json").read_text(encoding="utf-8")
    assert (WEB / "lexicon.js").read_text(encoding="utf-8") == "window.LEXICON=" + text + ";\n"


# ------------------------------------------------------------------ relations.js
def test_relations_indices_are_in_range(lexicon, relations):
    assert set(relations) == {"meta", "fam", "verbs", "names", "p"}
    meta, verbs, names, players = relations["meta"], relations["verbs"], relations["names"], relations["p"]
    assert DATE.match(meta["built"]) and DATE.match(meta["train_until"])
    assert meta["centers"] == len(players) > 0 and meta["captions"] > 0
    for label, shown, unit, fam, count in verbs:
        assert label and shown and fam in relations["fam"] and count > 0, label
        assert unit is None or unit in lexicon["en"]["units"], label
    for pid, v in players.items():
        assert pid in names and pid.isdigit(), pid
        assert set(v) == {"no", "ni", "o", "i", "oe", "ie"}, pid
        assert v["no"] >= 0 and v["ni"] >= 0 and v["no"] + v["ni"] > 0, pid
        for verb, n in v["o"] + v["i"]:  # 동사 번호와 횟수
            assert 0 <= verb < len(verbs) and n > 0, pid
        assert sum(n for _, n in v["o"]) <= v["no"] and sum(n for _, n in v["i"]) <= v["ni"], pid
        for other, verb, n, game_pk, at_bat, guid in v["oe"] + v["ie"]:  # 상대 선수, 동사, 횟수, 타석 번호
            assert str(other) in names and str(other) != pid, pid
            assert 0 <= verb < len(verbs) and n > 0, pid
            assert game_pk > 0 and 0 <= at_bat < 300 and re.fullmatch(r"[0-9a-f]{8}", guid), pid


def test_relations_has_no_sentences(relations):
    """맞대결 자료에는 선수 이름, 동사, 횟수, 타석 번호만 있다. 이름 끝의 Jr. 와 Sr. 는 문장의 마침표가 아니다."""
    assert all(1 <= len(n.split()) <= 5 for n in relations["names"].values())
    bad = [s for s in strings(relations) if looks_like_sentence(re.sub(r" (Jr|Sr)\.$", "", s))]
    assert not bad, bad[:10]
