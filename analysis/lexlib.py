"""표현 네트워크 스크립트들이 같이 쓰는 읽기·집계 함수."""
from __future__ import annotations

import datetime
import glob
import gzip
import json
import math
import os
import re
from collections import Counter
from pathlib import Path

import pandas as pd

from lex_units import split_sents

# 이 날짜부터의 경기는 모델을 만들 때 쓰지 않고 점검에만 쓴다. 바꾸려면 lex_build.py --holdout-from 을 쓴다
# (스크립트를 따로 돌릴 때는 환경 변수 LEX_HOLDOUT_FROM). 모든 단계가 같은 날짜로 돌아야 한다.
HOLDOUT_FROM = os.environ.get("LEX_HOLDOUT_FROM") or "2026-09-01"
datetime.date.fromisoformat(HOLDOUT_FROM)  # YYYY-MM-DD 가 아니면 여기서 멈춘다


def train_until() -> str:
    """모델을 만드는 데 쓴 마지막 날 (기준 날짜의 하루 전)."""
    return (datetime.date.fromisoformat(HOLDOUT_FROM) - datetime.timedelta(days=1)).isoformat()


def built_date(old_meta: dict | None, same: bool) -> str:
    """파일의 '만든 날짜'. 내용이 직전 파일과 같으면(same) 직전 날짜를 그대로 둔다. 날짜 하나 때문에 파일이 매일 달라지지 않게."""
    if same and old_meta and old_meta.get("built"):
        return old_meta["built"]
    return datetime.date.today().isoformat()


def lex_dir(root=".") -> Path:
    return Path(root) / "data" / "tables" / "lex"


def load_units(root=".", lang="en") -> dict:
    """문장 → [[단위, 종류, 시작, 끝], ...]"""
    out = {}
    for f in sorted(glob.glob(str(lex_dir(root) / f"units_{lang}.s*.jsonl.gz"))):
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            for line in fh:
                d = json.loads(line)
                out[d["s"]] = d["u"]
    return out


def load_chunks(root, name: str, cols=None) -> pd.DataFrame:
    """조각으로 나뉜 표(name.cNN.csv.gz)를 이어 붙여 경기 번호순으로 돌려준다. 한 경기 안의 줄 순서는 그대로다.

    조각은 경기 목록을 번호순으로 나눈 것이라, 원본에 경기가 늘면 같은 경기가 다른 조각으로 옮겨 가고 이어 붙인 표의
    줄 순서가 달라진다. 줄 순서는 뒤 단계에서 동률을 가르는 데 쓰인다 (빈도가 같은 표현 가운데 어느 것이 앞에 오는가,
    한 타석에 캡션이 둘일 때 어느 것을 쓰는가). 여기서 순서를 맞춰 두어야 기준 날짜 뒤의 경기를 더 받아도 사전이 그대로다."""
    use = None if cols is None else list(dict.fromkeys(["game_pk", *cols]))
    fs = sorted(glob.glob(str(lex_dir(root) / f"{name}.c*.csv.gz")))
    df = pd.concat([pd.read_csv(f, usecols=use) for f in fs], ignore_index=True)
    df = df.sort_values("game_pk", kind="mergesort").reset_index(drop=True)
    return df if cols is None or "game_pk" in cols else df.drop(columns="game_pk")


def load_caps(root=".", cols=None) -> pd.DataFrame:
    return load_chunks(root, "caps", cols)


def load_plays(root=".", cols=None) -> pd.DataFrame:
    return load_chunks(root, "plays", cols)


def text_units(text, units: dict) -> list[list]:
    """글 하나(여러 문장일 수 있음)의 단위 목록. 문장 경계는 자리 번호에 1000 씩 더해 구분한다."""
    out = []
    if not isinstance(text, str) or not text:
        return out
    for si, s in enumerate(split_sents(text)):
        for rec in units.get(s, []):
            u, c, a, b = rec[:4]
            out.append([u, c, si * 1000 + a, si * 1000 + b] + list(rec[4:5]))
    return out


def npmi(c_xy, c_x, c_y, n) -> float:
    if c_xy <= 0:
        return -1.0
    p_xy, p_x, p_y = c_xy / n, c_x / n, c_y / n
    if p_xy >= 1.0:
        return 1.0
    return math.log(p_xy / (p_x * p_y)) / -math.log(p_xy)


def apply_mwe(us: list[list], score: dict) -> list[list]:
    """이미 정해진 묶음 목록(score: (왼쪽, 오른쪽) → 점수)을 새 문장에 적용한다. 점수가 높은 쌍부터."""
    us = [list(u) for u in us]
    while True:
        best, bi_ = None, -1
        for i in range(len(us) - 1):
            a, b = us[i], us[i + 1]
            sc = score.get((a[0], b[0]))
            if sc is not None and a[3] + 1 == b[2] and (best is None or sc > best):
                best, bi_ = sc, i
        if best is None:
            return us
        a, b = us[bi_], us[bi_ + 1]
        new = [a[0] + " " + b[0], "N" if b[1] == "N" else b[1], a[2], b[3]]
        if len(a) > 4 and len(b) > 4:
            new.append(a[4] + " " + b[4])
        us[bi_:bi_ + 2] = [new]


def merge_mwe(seq: list[list], pairs: set) -> list[list]:
    """바로 붙어 있는 두 단위가 pairs 에 있으면 한 단위로 묶는다 (왼쪽부터, 겹치지 않게)."""
    out = []
    i = 0
    while i < len(seq):
        if i + 1 < len(seq) and seq[i][3] + 1 == seq[i + 1][2] and (seq[i][0], seq[i + 1][0]) in pairs:
            out.append([seq[i][0] + " " + seq[i + 1][0], "N" if seq[i + 1][1] == "N" else seq[i + 1][1], seq[i][2], seq[i + 1][3]])
            i += 2
        else:
            out.append(seq[i])
            i += 1
    return out


def load_pbp_es(root=".", cols=None) -> pd.DataFrame:
    """스페인어 기록 문장 표 (lex_extract.py --step pbp_es). plays 와 (game_pk, at_bat_index) 로 1:1 이다."""
    return load_chunks(root, "pbp_es", cols)


# ---- 스페인어 캡션에는 영어 문장이 그대로 남은 줄이 있다. 기능어를 세어 스페인어 문장만 쓴다.
ES_FW = set("el la los las de del con para en por un una su al y se que lo le a".split())
EN_FW = set("the a an to in of and his for with on at by from as is".split())
WORD = re.compile(r"[a-záéíóúñü']+")


def is_spanish(s) -> bool:
    if not isinstance(s, str):
        return False
    t = WORD.findall(s.lower())
    return sum(w in ES_FW for w in t) > sum(w in EN_FW for w in t) or (len(t) <= 6 and not any(w in EN_FW for w in t) and bool(t))


# ---- 스페인어 단위의 보정. 네트워크(lex_network.py --lang es)와 사전(lex_lexicon.py)이 같이 쓴다.
# 품사 태거가 낸 잘못된 기본형을 바로잡는다.
ES_FIX = {"ponchaber": "ponchar", "ponchaberse": "poncharse", "remolcir": "remolcar", "sientar": "sentar", "jonron": "jonrón",
          "impulsir": "impulsar", "empujir": "empujar", "conectir": "conectar", "fallir": "fallar", "amplíar": "ampliar",
          "jardin": "jardín", "anotir": "anotar", "fuerzar": "forzar"}
# spaCy 가 야구 동사의 3인칭 현재형을 명사로 읽은 것(Soto remolca dos ...)과 품사를 잘못 붙인 것을 되돌린다.
# 규칙으로 후보를 뽑은 뒤 눈으로 확인한 것만 적었다. captura, marca, ayuda 처럼 명사로도 쓰는 말은 건드리지 않는다.
ES_MERGE = {
    "remolca|N": "remolcar|V", "remolca|V": "remolcar|V", "conecta|N": "conectar|V", "manda|N": "mandar|V", "anota|N": "anotar|V",
    "anote|N": "anotar|V", "logra|N": "lograr|V", "pega|N": "pegar|V", "empuja|N": "empujar|V", "empuja|M": "empujar|V",
    "lanza|N": "lanzar|V", "acerca|M": "acercar|V", "atrapa|N": "atrapar|V", "atrapa|V": "atrapar|V", "sella|N": "sellar|V",
    "sellan|V": "sellar|V", "empata|N": "empatar|V", "salva|N": "salvar|V", "salta|N": "saltar|V", "tira|N": "tirar|V",
    "tirándole|N": "tirar|V", "rebota|N": "rebotar|V", "bota|N": "botar|V", "escapa|N": "escapar|V", "pisa|N": "pisar|V",
    "corre|N": "correr|V", "fildea|N": "fildear|V", "fildea|M": "fildear|V", "vence|N": "vencer|V", "limpia|V": "limpiar|V",
    "gira|N": "girar|V", "pesca|N": "pescar|V", "fuerza|N": "forzar|V", "persigue|V": "perseguir|V", "enciende|V": "encender|V",
    "puede|V": "poder|V", "retiran|V": "retirar|V", "ventajar|V": "ventaja|N", "partir|V": "parte|N", "singlir|V": "single|N",
    "jonrón|V": "jonrón|N", "out|V": "out|N", "strikes|V": "strikes|N", "quieto|V": "quieto|M", "tremendo|V": "tremendo|M",
    "solo|V": "solo|M", "safe|V": "safe|M",
}
# 이름표가 벗겨지지 않은 이름, 자리표시자, 쪼개진 조각. 사전에는 넣지 않는다 (점검에서는 '모르는 말'로 센다).
DROP = {"en": {"'|N", "ji|N", "kiké|N", "vlad|N", "to-back|N", "hit away|V", "scoreless|V", "at|M"},
        "es": {"soto's|N", "soto's rbi|N", "a's|N", "ji|N", "ex|M", "home|V", "fans|V"}}


def fix_es(us: list[list]) -> list[list]:
    """스페인어 단위열에 ES_FIX 와 ES_MERGE 를 적용한다 (받은 목록을 고쳐서 돌려준다)."""
    for u in us:
        u[0] = ES_FIX.get(u[0], u[0])
        k = ES_MERGE.get(u[0] + "|" + u[1])
        if k:
            u[0], u[1] = k.rsplit("|", 1)
    return us
