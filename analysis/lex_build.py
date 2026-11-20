#!/usr/bin/env python3
"""표현 사전과 맞대결 자료를 원본에서 한 번에 다시 만든다.

    uv run --group analysis python analysis/lex_build.py

차례 (--from, --only 에 쓰는 이름)
  extract    원본 → 타석·캡션·리캡·이름 표        lex_extract.py --step tables
  pbp_es     스페인어 기록 문장 표                  lex_extract.py --step pbp_es
  units_en   영어 문장 → 표현 단위                  lex_units.py --lang en
  units_es   스페인어 문장 → 표현 단위              lex_units.py --lang es
  net_en     영어 표현 네트워크                     lex_network.py --lang en (seqs, net)
  net_es     스페인어 표현 네트워크                 lex_network.py --lang es (seqs, net)
  official   두 언어의 기록 문장 비교               lex_official.py
  bilingual  영어·스페인어 캡션 대응                lex_bilingual.py
  lexicon    표현 사전과 점검                       lex_lexicon.py
  relations  맞대결 자료                            lex_relations.py
  figs       그림. --figs 를 줬을 때만 돈다         lex_figs.py
  report     data/tables/lex/build_report.md        (늘 맨 끝에 쓴다)

건너뛰는 조건. 단계마다 입력 파일의 목록(이름, 크기, 고친 시각)과 스크립트의 내용, 기준 날짜를 한데 묶어 지문을 뜬다.
지문이 그 단계를 마지막으로 끝냈을 때와 같고 출력 파일이 다 있으면 건너뛴다. 원본에 경기가 하나라도 늘거나
바뀌면 extract 의 지문이 달라져 16개 조각을 모두 다시 만든다. 조각은 경기 목록을 번호순으로 나눈 것이라 경기가 늘면
조각마다 드는 경기가 달라지기 때문이다. 앞 단계가 다시 돌면 그 출력의 시각이 바뀌므로 뒤 단계도 차례로 다시 돈다.
조각으로 도는 단계(extract, pbp_es, units_*)가 중간에 끊기면, 같은 입력으로 다시 돌렸을 때 이번 판에서 끝난 조각은
건너뛰고 나머지만 만든다.

    --force                  지문과 상관없이 모든 단계를 다시 만든다
    --from 단계              그 단계부터 끝까지 다시 만든다 (앞 단계는 보지 않는다)
    --only 단계              그 단계만 다시 만든다
    --holdout-from 날짜      이 날짜부터의 경기는 모델에 쓰지 않고 점검에만 쓴다 (기본 2026-09-01)
    --figs                   그림도 다시 그린다
    --dry-run                무엇을 왜 다시 만들지만 보여 준다

지금 무엇이 끝나 있는지는 data/tables/lex/build_state.json 에, 단계별 출력은 data/tables/lex/logs/ 에 남는다.
맞대결 자료는 data/tables/player_game.csv.gz (analysis/build_player_game.py) 의 출전 명단을 쓴다. 이 파일은 여기서
만들지 않는다. 명단이 없는 경기의 수는 보고서에 적는다.
"""
from __future__ import annotations

import argparse
import datetime
import gzip
import hashlib
import json
import os
import subprocess
import sys
import time
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
NCHUNKS, NSHARDS = 16, 4
STEPS = ["extract", "pbp_es", "units_en", "units_es", "net_en", "net_es", "official", "bilingual", "lexicon", "relations", "figs", "report"]
RAW_TABLES = ("feed.json.gz", "content.en.json.gz", "content.es.json.gz", "winprob.json.gz")
RAW_PBP_ES = ("pbp.es.json.gz",)
EVENTS_KO = [("en_caption_desc", "영어 캡션 설명"), ("en_caption_title", "영어 캡션 제목"), ("en_official", "영어 기록 문장"),
             ("es_caption_desc", "스페인어 캡션 설명"), ("es_caption_title", "스페인어 캡션 제목"), ("es_official", "스페인어 기록 문장")]


# ------------------------------------------------------------------ 파일 목록과 지문
class Ctx:
    def __init__(self, root: Path, holdout: str, procs: int):
        self.root, self.holdout, self.procs = root, holdout, procs
        self.lex = root / "data" / "tables" / "lex"
        self.web = root / "web"
        self.logs = self.lex / "logs"
        self.env = {**os.environ, "LEX_HOLDOUT_FROM": holdout, "PYTHONUNBUFFERED": "1"}
        self._raw: dict | None = None

    def raw(self) -> dict:
        """원본 폴더를 한 번 훑는다: 경기 폴더마다 파일의 (크기, 고친 시각)."""
        if self._raw is None:
            out = {}
            games = self.root / "data" / "raw" / "games"
            for sdir in sorted(os.scandir(games), key=lambda e: e.name) if games.exists() else []:
                if not sdir.name.isdigit():
                    continue
                for gdir in os.scandir(sdir.path):
                    if gdir.name.isdigit():
                        files = {}
                        for f in os.scandir(gdir.path):
                            st = f.stat()
                            files[f.name] = [st.st_size, st.st_mtime_ns]
                        out[f"{sdir.name}/{gdir.name}"] = files
            self._raw = out
        return self._raw

    def raw_sig(self, names) -> list:
        return [[g, [fs.get(n) for n in names]] for g, fs in sorted(self.raw().items())]

    def files(self, *patterns: str) -> list[Path]:
        """lex 폴더 기준의 파일 목록. 'plays.c*.csv.gz' 처럼 별표를 쓸 수 있고, '/' 로 시작하면 root 기준이다."""
        out = []
        for pat in patterns:
            base, pat = (self.root, pat[1:]) if pat.startswith("/") else (self.lex, pat)
            out += sorted(base.glob(pat)) if "*" in pat else [base / pat]
        return out

    def sig(self, paths) -> list:
        out = []
        for p in paths:
            try:
                st = p.stat()
                out.append([p.name, st.st_size, st.st_mtime_ns])
            except FileNotFoundError:
                out.append([p.name, None, None])
        return out


def code_sig(*names: str) -> list:
    return [[n, hashlib.sha256((HERE / n).read_bytes()).hexdigest()[:16]] for n in names]


def chunk_files(kinds, n=NCHUNKS) -> list[str]:
    return [f"{k.format(c=c)}" for c in range(n) for k in kinds]


EXTRACT_OUT = chunk_files(["plays.c{c:02d}.csv.gz", "caps.c{c:02d}.csv.gz", "recaps.c{c:02d}.jsonl.gz", "names.c{c:02d}.jsonl.gz", "stats.c{c:02d}.json"])
PBP_OUT = chunk_files(["pbp_es.c{c:02d}.csv.gz", "stats_pbp_es.c{c:02d}.json"])


def units_out(lang: str) -> list[str]:
    return [f"sentences_{lang}.txt.gz"] + [f"units_{lang}.s{s:02d}.jsonl.gz" for s in range(NSHARDS)]


def net_out(lang: str) -> list[str]:
    lead = "lead_en.csv" if lang == "en" else f"lead_reg_{lang}.csv"
    return [f"seqs_{lang}.pkl", f"mwe_{lang}.json", f"bip_{lang}.csv", lead, f"nuance_{lang}.csv", f"nuance_obj_{lang}.csv",
            f"lead_rows_{lang}.csv.gz", f"cooc_off_{lang}.csv", f"cooc_cap_{lang}.csv", f"cooc_all_{lang}.csv", f"net_cap_{lang}.gexf",
            f"nodes_{lang}.csv", f"para_{lang}.csv", f"slots_{lang}.csv", f"net_{lang}.json"]


BILINGUAL_OUT = ["bilingual.json", "units_freq_es.csv", "lead_es.csv", "obj_es.csv", "specific_vocab.csv", "diversity_season.csv",
                 "align_lead.csv", "align_units.csv"]
FIG_OUT = [f"/docs/figs/lexnet/{n}.png" for n in ("fig1_signifiers", "fig2_bipartite", "fig3_communities", "fig4_nuance", "fig5_seasons",
                                                  "fig6_en_es", "fig7_en_es_verbs")]


def step_spec(ctx: Ctx, name: str) -> tuple[list, list[Path]]:
    """단계의 지문 재료와 출력 파일. 지문 재료에는 입력 파일, 스크립트, 그 단계의 결과를 바꾸는 값이 들어간다."""
    f, sig, hold = ctx.files, ctx.sig, ["holdout", ctx.holdout]
    core = ("lexlib.py", "lex_units.py")
    if name == "extract":
        return [ctx.raw_sig(RAW_TABLES), sig(f("/data/raw/schedule/*.json.gz")), code_sig("lex_extract.py"), NCHUNKS], f(*EXTRACT_OUT)
    if name == "pbp_es":
        return [ctx.raw_sig(RAW_PBP_ES), sig(f("plays.c*.csv.gz", "names.c*.jsonl.gz")), code_sig("lex_extract.py"), NCHUNKS], f(*PBP_OUT)
    if name == "units_en":
        return [sig(f("caps.c*.csv.gz", "plays.c*.csv.gz")), code_sig("lex_units.py"), NSHARDS], f(*units_out("en"))
    if name == "units_es":
        return [sig(f("caps.c*.csv.gz", "pbp_es.c*.csv.gz")), code_sig("lex_units.py"), NSHARDS], f(*units_out("es"))
    if name == "net_en":
        return [sig(f("units_en.s*.jsonl.gz", "caps.c*.csv.gz", "plays.c*.csv.gz")), code_sig("lex_network.py", *core), hold], f(*net_out("en"))
    if name == "net_es":
        return [sig(f("units_es.s*.jsonl.gz", "caps.c*.csv.gz", "plays.c*.csv.gz", "pbp_es.c*.csv.gz")), code_sig("lex_network.py", *core), hold], f(*net_out("es"))
    if name == "official":
        ins = f("net_en.json", "net_es.json", "lead_en.csv", "lead_reg_es.csv", "mwe_en.json", "mwe_es.json", "units_en.s*.jsonl.gz",
                "units_es.s*.jsonl.gz", "plays.c*.csv.gz", "pbp_es.c*.csv.gz")
        return [sig(ins), code_sig("lex_official.py", *core), hold], f("official_compare.json")
    if name == "bilingual":
        return [sig(f("seqs_en.pkl", "units_es.s*.jsonl.gz", "caps.c*.csv.gz")), code_sig("lex_bilingual.py", "lex_network.py", *core), hold], f(*BILINGUAL_OUT)
    if name == "lexicon":
        ins = f("seqs_en.pkl", "seqs_es.pkl", "units_en.s*.jsonl.gz", "units_es.s*.jsonl.gz", "caps.c*.csv.gz", "plays.c*.csv.gz", "pbp_es.c*.csv.gz",
                "nodes_en.csv", "nodes_es.csv", "net_en.json", "cooc_cap_en.csv", "cooc_off_en.csv", "cooc_cap_es.csv", "cooc_off_es.csv",
                "para_en.csv", "para_es.csv", "align_lead.csv", "align_units.csv", "lead_rows_en.csv.gz", "lead_rows_es.csv.gz")
        return [sig(ins), code_sig("lex_lexicon.py", "lex_network.py", "lex_gloss_ko.tsv", *core), hold], f("/web/lexicon.json", "/web/lexicon.js", "lexicon_eval.json")
    if name == "relations":
        ins = f("caps.c*.csv.gz", "plays.c*.csv.gz", "/data/tables/player_game.csv.gz", "/web/lexicon.json")
        return [sig(ins), code_sig("lex_relations.py", *core), hold], f("/web/relations.js", "rel_eval.json", "rel_rows.csv.gz")
    if name == "figs":
        ins = f("lead_en.csv", "nodes_en.csv", "cooc_cap_en.csv", "nuance_en.csv", "lead_es.csv", "specific_vocab.csv", "diversity_season.csv", "align_lead.csv")
        return [sig(ins), code_sig("lex_figs.py")], f(*FIG_OUT)
    raise ValueError(name)


def fingerprint(material) -> str:
    return hashlib.sha256(json.dumps(material, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:20]


# ------------------------------------------------------------------ 단계 돌리기
def call(ctx: Ctx, step: str, script: str, *args: str) -> None:
    log = ctx.logs / f"{step}.log"
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(f"\n$ {script} {' '.join(args)}   ({datetime.datetime.now().isoformat(timespec='seconds')})\n")
        fh.flush()
        r = subprocess.run([sys.executable, str(HERE / script), *args], cwd=ctx.root, env=ctx.env, stdout=fh, stderr=subprocess.STDOUT)
    if r.returncode != 0:
        tail = log.read_text(encoding="utf-8", errors="replace").splitlines()[-25:]
        print(f"\n[{step}] {script} 가 실패했다 (종료 코드 {r.returncode}). {log} 의 끝부분:\n" + "\n".join("    " + t for t in tail), flush=True)
        raise SystemExit(1)


def todo_chunks(ctx: Ctx, markers: list[str], since: float) -> str:
    """이번 판에서 아직 끝나지 않은 조각 번호. 표시 파일이 없거나 이번 판을 시작하기 전의 것이면 다시 만든다."""
    out = []
    for c, m in enumerate(markers):
        p = ctx.lex / m
        if not p.exists() or p.stat().st_mtime < since:
            out.append(str(c))
    return ",".join(out)


def run_step(ctx: Ctx, name: str, since: float) -> None:
    p = str(ctx.procs)
    if name == "extract":
        todo = todo_chunks(ctx, [f"stats.c{c:02d}.json" for c in range(NCHUNKS)], since)
        if todo:
            call(ctx, name, "lex_extract.py", "--root", ".", "--step", "tables", "--nchunks", str(NCHUNKS), "--chunks", todo, "--procs", p, "--force")
    elif name == "pbp_es":
        todo = todo_chunks(ctx, [f"stats_pbp_es.c{c:02d}.json" for c in range(NCHUNKS)], since)
        if todo:
            call(ctx, name, "lex_extract.py", "--root", ".", "--step", "pbp_es", "--nchunks", str(NCHUNKS), "--chunks", todo, "--procs", p, "--force")
    elif name in ("units_en", "units_es"):
        lang = name[-2:]
        todo = todo_chunks(ctx, [f"units_{lang}.s{s:02d}.jsonl.gz" for s in range(NSHARDS)], since)
        if todo:
            call(ctx, name, "lex_units.py", "--root", ".", "--lang", lang, "--nshards", str(NSHARDS), "--shards", todo, "--procs", p, "--force")
    elif name in ("net_en", "net_es"):
        for step in ("seqs", "net"):
            call(ctx, name, "lex_network.py", "--root", ".", "--lang", name[-2:], "--step", step)
    elif name == "official":
        call(ctx, name, "lex_official.py", "--root", ".")
    elif name == "bilingual":
        call(ctx, name, "lex_bilingual.py")
    elif name == "lexicon":
        call(ctx, name, "lex_lexicon.py")
    elif name == "relations":
        if not (ctx.root / "data" / "tables" / "player_game.csv.gz").exists():
            print("[relations] data/tables/player_game.csv.gz 가 없다. analysis/build_player_game.py 로 먼저 만든다", flush=True)
            raise SystemExit(1)
        call(ctx, name, "lex_relations.py")
    elif name == "figs":
        call(ctx, name, "lex_figs.py")


# ------------------------------------------------------------------ 보고서
def sha16(p: Path) -> str:
    b = p.read_bytes()
    return hashlib.sha256(gzip.decompress(b) if p.name.endswith(".gz") else b).hexdigest()[:16]


def collect_numbers(ctx: Ctx) -> dict:
    """보고서에 낼 숫자를 이름 → 값의 한 겹짜리 표로 모은다 (직전 보고서와 견주기 쉽게)."""
    import pandas as pd

    lex, n = ctx.lex, {}

    def load(name):
        p = (ctx.root / name[1:]) if name.startswith("/") else lex / name
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

    tot = {}
    for c in range(NCHUNKS):
        for k, v in load(f"stats.c{c:02d}.json").items():
            tot[k] = tot.get(k, 0) + v
        for k, v in load(f"stats_pbp_es.c{c:02d}.json").items():
            if isinstance(v, (int, float)):
                tot["pbp_" + k] = tot.get("pbp_" + k, 0) + v
    n["원본: 경기"] = tot.get("games")
    n["원본: 타석"] = tot.get("plays")
    n["원본: 타석에 붙은 캡션"] = (tot.get("items_guid") or 0) - (tot.get("guid_unmatched") or 0)
    n["원본: 영어 설명이 있는 캡션"] = tot.get("linked_desc_en")
    n["원본: 스페인어 설명이 있는 캡션"] = tot.get("linked_desc_es")
    n["원본: 리캡 기사 (영어)"] = tot.get("recap_en")
    n["원본: 리캡 기사 (스페인어)"] = tot.get("recap_es")
    n["원본: 스페인어 기록 문장이 빈 타석"] = tot.get("pbp_empty_desc")
    n["원본: 사건 종류가 영어와 다른 타석"] = tot.get("pbp_event_mismatch")
    plays = [pd.read_csv(f, usecols=["game_pk", "game_type", "date"]) for f in ctx.files("plays.c*.csv.gz")]
    if plays:
        pl = pd.concat(plays, ignore_index=True)
        games = pl.drop_duplicates("game_pk")
        hold = games[games.date >= ctx.holdout]
        n["원본: 마지막 경기 날짜"] = str(games.date.max())
        n["점검용 경기 (기준 날짜부터)"] = int(len(hold))
        n["점검용 타석"] = int((pl.date >= ctx.holdout).sum())
        n["모델에 쓴 경기"] = int(len(games) - len(hold))
        pg = ctx.root / "data" / "tables" / "player_game.csv.gz"
        if pg.exists():
            have = set(pd.read_csv(pg, usecols=["game_pk"]).game_pk)
            miss = games[(games.date < ctx.holdout) & ~games.game_pk.isin(have)]
            n["맞대결: 명단이 없는 경기 (정규시즌)"] = int((miss.game_type == "R").sum())
            n["맞대결: 명단이 없는 경기 (포스트시즌)"] = int((miss.game_type != "R").sum())
    ev = load("lexicon_eval.json")
    n["점검용 캡션"] = (ev.get("holdout") or {}).get("caption_rows")
    for lang in ("en", "es"):
        net = load(f"net_{lang}.json")
        for reg, ko in (("off", "기록 문장"), ("capt", "캡션 제목"), ("capd", "캡션 설명")):
            n[f"모델에 쓴 글 ({lang}): {ko}"] = (net.get("rows") or {}).get(reg)
        n[f"묶은 두 단어 표현 ({lang})"] = net.get("mwe")
        for reg, ko in (("cap", "캡션"), ("off", "기록 문장")):
            g = net.get("cooc_" + reg) or {}
            n[f"네트워크 ({lang}, {ko}): 표현"] = g.get("giant_nodes")
            n[f"네트워크 ({lang}, {ko}): 엣지"] = g.get("giant_edges")
            n[f"네트워크 ({lang}, {ko}): 커뮤니티"] = g.get("communities")
            n[f"네트워크 ({lang}, {ko}): 모듈성"] = g.get("modularity")
    oc = load("official_compare.json")
    for lang in ("en", "es"):
        fr = (oc.get("frames") or {}).get(lang) or {}
        n[f"기록 문장 ({lang}): 문장"] = (oc.get("sentences") or {}).get(lang)
        n[f"기록 문장 ({lang}): 표현 가짓수"] = ((oc.get("units") or {}).get(lang) or {}).get("all")
        n[f"기록 문장 ({lang}): 문장 틀"] = fr.get("frames")
        n[f"기록 문장 ({lang}): 상위 5개 틀이 덮는 문장"] = fr.get("top5")
        n[f"기록 문장 ({lang}): 상위 20개 틀이 덮는 문장"] = fr.get("top20")
    meta = ev.get("lexicon") or {}
    for k, ko in (("n_en", "사전: 영어 표현"), ("n_es", "사전: 스페인어 표현"), ("glossed_en", "사전: 한국어 뜻이 달린 영어 표현"),
                  ("glossed_es", "사전: 한국어 뜻이 달린 스페인어 표현")):
        n[ko] = meta.get(k)
    fill = ev.get("es_filled") or {}
    n["사전: 기록 문장 빈도(fo)가 있는 스페인어 표현"] = fill.get("fo")
    n["사전: 바꿔 쓸 말(alt)이 있는 스페인어 표현"] = fill.get("alt")
    n["사전: 기록 문장 덕에 들어온 스페인어 표현"] = fill.get("official_only")
    for g, c in (fill.get("g") or {}).items():
        n[f"사전: 스페인어 묶음 {g}"] = c
    rec, gl = ev.get("recognition") or {}, ev.get("glossed_token_share") or {}
    for key, ko in EVENTS_KO:
        r = rec.get(key) or [None, None, None]
        n[f"점검 ({ko}): 사전이 알아본 표현"] = r[0]
        n[f"점검 ({ko}): 표현을 전부 알아본 문장"] = r[1]
        n[f"점검 ({ko}): 한국어 뜻까지 달린 표현"] = gl.get(key)
    rel = load("rel_eval.json")
    n["맞대결: 관계 캡션"] = rel.get("kept")
    for k, ko in (("directed_pairs", "방향 있는 쌍"), ("players", "선수"), ("players_10plus_edges", "가운데에 설 수 있는 선수")):
        n[f"맞대결: {ko}"] = (rel.get("graph") or {}).get(k)
    for fam, c in (rel.get("by_family") or {}).items():
        n[f"맞대결: {fam}"] = c
    for name in ("/web/lexicon.json", "/web/lexicon.js", "/web/relations.js", "nodes_en.csv", "nodes_es.csv", "net_en.json", "net_es.json",
                 "bilingual.json", "lexicon_eval.json", "rel_eval.json", "official_compare.json"):
        p = (ctx.root / name[1:]) if name.startswith("/") else lex / name
        n[f"파일 {name.lstrip('/')}"] = sha16(p) if p.exists() else None
    return n


def fmt(v, key: str = "") -> str:
    if v is None:
        return "없음"
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, float):
        if "모듈성" in key:
            return f"{v:.4f}"
        if v == 1:
            return "100%"
        if 0 <= v < 1:  # 비율. 사람이 적듯 반올림한다 (0.9005 → 90.1%). 100% 에 아주 가까우면 한 자리 더
            q = "0.01" if v > 0.995 else "0.1"
            return f"{(Decimal(str(v)) * 100).quantize(Decimal(q), rounding=ROUND_HALF_UP)}%"
        return f"{v:,.4g}"
    if isinstance(v, int):
        return f"{v:,}"
    return str(v)


def write_report(ctx: Ctx, ran: list[tuple[str, float]]) -> None:
    nums = collect_numbers(ctx)
    store = ctx.lex / "build_report.json"
    old = json.loads(store.read_text(encoding="utf-8")) if store.exists() else {}
    today = datetime.date.today().isoformat()
    if old and old.get("numbers") == nums and old.get("holdout_from") == ctx.holdout:
        # 달라진 숫자가 없으면 날짜와 '직전 보고서와의 비교'를 그대로 둔다. 다시 돌릴 때마다 비교 대상이 사라지지 않게
        prev, prev_built, built = old.get("previous"), old.get("previous_built"), old.get("built", today)
    else:
        prev, prev_built, built = old.get("numbers"), old.get("built"), today
    ev = json.loads((ctx.lex / "lexicon_eval.json").read_text(encoding="utf-8")) if (ctx.lex / "lexicon_eval.json").exists() else {}
    g = lambda k: fmt(nums.get(k), k)  # noqa: E731
    L = [f"# 표현 사전 빌드 보고 ({built})", "",
         "`analysis/lex_build.py` 가 끝날 때마다 다시 쓰는 파일이다. 숫자는 모두 이 폴더의 표에서 읽은 것이다.", "",
         f"- 만든 날짜: {built}",
         f"- 기준 날짜: {ctx.holdout} (이 날짜부터의 경기는 모델에 쓰지 않고 점검에만 쓴다. 모델에 쓴 마지막 날은 {(datetime.date.fromisoformat(ctx.holdout) - datetime.timedelta(days=1)).isoformat()})",
         f"- 원본의 마지막 경기 날짜: {g('원본: 마지막 경기 날짜')}", "",
         "## 자료", "",
         "| | 수 |", "|---|---|",
         f"| 경기 | {g('원본: 경기')} |", f"| 타석 | {g('원본: 타석')} |",
         f"| 타석에 붙은 캡션 | {g('원본: 타석에 붙은 캡션')} |",
         f"| 그 가운데 영어 설명이 있는 것 | {g('원본: 영어 설명이 있는 캡션')} |",
         f"| 그 가운데 스페인어 설명이 있는 것 | {g('원본: 스페인어 설명이 있는 캡션')} |",
         f"| 스페인어 기록 문장이 빈 타석 | {g('원본: 스페인어 기록 문장이 빈 타석')} |",
         f"| 사건 종류가 영어와 다른 타석 | {g('원본: 사건 종류가 영어와 다른 타석')} |",
         f"| 모델에 쓴 경기 | {g('모델에 쓴 경기')} |",
         f"| 점검용 경기, 타석, 캡션 | {g('점검용 경기 (기준 날짜부터)')}, {g('점검용 타석')}, {g('점검용 캡션')} |", "",
         "## 사전", "",
         "| | 영어 | 스페인어 |", "|---|---|---|",
         f"| 표현 | {g('사전: 영어 표현')} | {g('사전: 스페인어 표현')} |",
         f"| 한국어 뜻이 달린 표현 | {g('사전: 한국어 뜻이 달린 영어 표현')} | {g('사전: 한국어 뜻이 달린 스페인어 표현')} |",
         f"| 묶은 두 단어 표현 | {g('묶은 두 단어 표현 (en)')} | {g('묶은 두 단어 표현 (es)')} |", "",
         f"스페인어 표현 가운데 기록 문장 빈도(`fo`)가 있는 것은 {g('사전: 기록 문장 빈도(fo)가 있는 스페인어 표현')}개, "
         f"바꿔 쓸 말(`alt`)이 있는 것은 {g('사전: 바꿔 쓸 말(alt)이 있는 스페인어 표현')}개, "
         f"캡션에는 30번이 안 되지만 기록 문장 덕에 들어온 것은 {g('사전: 기록 문장 덕에 들어온 스페인어 표현')}개다.", ""]
    groups = ev.get("es_groups") or []
    if groups:
        L += ["스페인어 묶음(`g`)은 스페인어 캡션 네트워크의 커뮤니티에 영어 묶음의 이름을 다수결로 붙인 것이다. "
              "다수결이 60%에 못 미치거나 표현이 20개가 안 되는 커뮤니티는 `etc`로 둔다.", "",
              "| 커뮤니티 | 표현 수 | 붙인 이름 | 다수결 | 표 | 대표 표현 |", "|---|---|---|---|---|---|"]
        for r in groups:
            votes = ", ".join(f"{k} {v}" for k, v in r["votes"].items()) or "없음"
            maj = f"{r['majority']} {r['share']:.0%}" if r["majority"] else "없음"
            L.append(f"| {r['community']} | {r['units']} | {r['name']} | {maj} | {votes} | {', '.join(r['top'])} |")
        L.append("")
    L += ["## 처음 보는 경기에서 얼마나 통하는가", "",
          f"기준 날짜({ctx.holdout})부터의 경기로 잰 것이다. 세는 것은 표현 단위(내용어와 굳은 구)다.", "",
          "| 글 | 사전이 알아본 표현 | 표현을 전부 알아본 문장 | 한국어 뜻까지 달린 표현 |", "|---|---|---|---|"]
    for key, ko in EVENTS_KO:
        L.append(f"| {ko} | {g(f'점검 ({ko}): 사전이 알아본 표현')} | {g(f'점검 ({ko}): 표현을 전부 알아본 문장')} | "
                 f"{g(f'점검 ({ko}): 한국어 뜻까지 달린 표현') if nums.get(f'점검 ({ko}): 한국어 뜻까지 달린 표현') is not None else ''} |")
    L += ["", "## 기록 문장을 두 언어로 견준 것", "",
          "| | 영어 | 스페인어 |", "|---|---|---|"]
    for ko in ("문장", "표현 가짓수", "문장 틀", "상위 5개 틀이 덮는 문장", "상위 20개 틀이 덮는 문장"):
        L.append(f"| {ko} | {g(f'기록 문장 (en): {ko}')} | {g(f'기록 문장 (es): {ko}')} |")
    for ko in ("표현", "엣지", "커뮤니티", "모듈성"):
        L.append(f"| 네트워크의 {ko} | {g(f'네트워크 (en, 기록 문장): {ko}')} | {g(f'네트워크 (es, 기록 문장): {ko}')} |")
    L += ["", "## 맞대결 자료", "",
          f"관계 캡션 {g('맞대결: 관계 캡션')}건, 방향 있는 쌍 {g('맞대결: 방향 있는 쌍')}개, 선수 {g('맞대결: 선수')}명, "
          f"가운데에 설 수 있는 선수 {g('맞대결: 가운데에 설 수 있는 선수')}명.", "",
          "| 갈래 | 건수 |", "|---|---|"]
    L += [f"| {k.split(': ', 1)[1]} | {fmt(v, k)} |" for k, v in nums.items() if k.startswith("맞대결: ") and k.split(": ", 1)[1] in
          ("삼진", "범타 처리", "주루 저지", "타점", "호수비", "공략")]
    L += ["", f"출전 명단(`data/tables/player_game.csv.gz`)이 없어서 맞대결에 쓰지 못한 경기는 정규시즌 {g('맞대결: 명단이 없는 경기 (정규시즌)')}경기, "
          f"포스트시즌 {g('맞대결: 명단이 없는 경기 (포스트시즌)')}경기다.", "",
          "## 파일", "", "sha256 의 앞 16자다. `.gz` 는 풀어서 잰다.", "", "| 파일 | 해시 |", "|---|---|"]
    L += [f"| `{k[3:]}` | `{v}` |" for k, v in nums.items() if k.startswith("파일 ")]
    L += ["", "## 직전 보고서와 달라진 숫자", ""]
    if not prev:
        L.append("직전 보고서가 없다.")
    else:
        diff = [(k, prev.get(k), v) for k, v in nums.items() if prev.get(k) != v] + [(k, v, None) for k, v in prev.items() if k not in nums]
        L.append(f"직전 보고서({prev_built})와 견준 것이다." if diff else f"직전 보고서({prev_built})와 달라진 숫자가 없다.")
        if diff:
            L += ["", "| | 직전 | 지금 |", "|---|---|---|"] + [f"| {k} | {fmt(a, k)} | {fmt(b, k)} |" for k, a, b in diff]
    L += ["", "## 이번에 돈 단계", ""]
    L += ["| 단계 | 걸린 시간 |", "|---|---|"] + [f"| {s} | {sec:.0f}초 |" for s, sec in ran] if ran else ["다시 만든 단계가 없다 (모두 건너뜀)."]
    (ctx.lex / "build_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    store.write_text(json.dumps({"built": built, "holdout_from": ctx.holdout, "numbers": nums, "previous": prev, "previous_built": prev_built},
                                ensure_ascii=False, indent=1), encoding="utf-8")


# ------------------------------------------------------------------ 차례대로
# 어느 단계의 출력을 어느 단계가 읽는가. --dry-run 에서 '앞 단계가 다시 돌면 따라 도는 단계'를 보여 줄 때만 쓴다
# (실제로 돌 때는 지문이 알아서 가린다).
DEPS = {"pbp_es": ["extract"], "units_en": ["extract"], "units_es": ["extract", "pbp_es"], "net_en": ["extract", "units_en"],
        "net_es": ["extract", "pbp_es", "units_es"], "official": ["extract", "pbp_es", "units_en", "units_es", "net_en", "net_es"],
        "bilingual": ["extract", "units_es", "net_en"], "lexicon": ["extract", "pbp_es", "units_en", "units_es", "net_en", "net_es", "bilingual"],
        "relations": ["extract", "lexicon"], "figs": ["net_en", "bilingual"]}


def main() -> int:
    ap = argparse.ArgumentParser(description="표현 사전과 맞대결 자료를 원본에서 다시 만든다")
    ap.add_argument("--root", default=".", help="저장소 루트 (기본: 지금 폴더)")
    ap.add_argument("--holdout-from", default="2026-09-01", help="이 날짜부터의 경기는 점검에만 쓴다 (YYYY-MM-DD)")
    ap.add_argument("--force", action="store_true", help="모든 단계를 다시 만든다")
    ap.add_argument("--from", dest="from_", choices=STEPS, help="이 단계부터 끝까지 다시 만든다")
    ap.add_argument("--only", choices=STEPS, help="이 단계만 다시 만든다")
    ap.add_argument("--figs", action="store_true", help="그림도 다시 그린다 (docs/figs/lexnet/)")
    ap.add_argument("--procs", type=int, default=min(8, os.cpu_count() or 4))
    ap.add_argument("--dry-run", action="store_true", help="무엇을 왜 다시 만들지만 보여 준다")
    a = ap.parse_args()
    datetime.date.fromisoformat(a.holdout_from)
    if a.from_ and a.only:
        ap.error("--from 과 --only 는 같이 쓰지 않는다")
    root = Path(a.root).resolve()
    ctx = Ctx(root, a.holdout_from, a.procs)
    ctx.lex.mkdir(parents=True, exist_ok=True)
    state_path = ctx.lex / "build_state.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}

    def save():
        state_path.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")

    work = [s for s in STEPS if s != "report" and (s != "figs" or a.figs or "figs" in (a.only, a.from_))]
    if a.only:
        work = [a.only] if a.only != "report" else []
    elif a.from_:
        work = work[work.index(a.from_):] if a.from_ in work else []
    forced = a.force or bool(a.only) or bool(a.from_)
    t_all, ran, stale = time.time(), [], set()
    print(f"기준 날짜 {ctx.holdout} | 프로세스 {ctx.procs}개 | {root}", flush=True)
    for name in work:
        material, outs = step_spec(ctx, name)
        fp = fingerprint(material)
        st = state.get(name) or {}
        missing = [p.name for p in outs if not p.exists()]
        if forced:
            why = "다시 만들라고 함"
        elif a.dry_run and stale & set(DEPS.get(name, ())):
            why = "앞 단계(" + ", ".join(d for d in DEPS[name] if d in stale) + ")가 다시 돎"
        elif st.get("fp") != fp:
            why = "입력이나 스크립트가 바뀜" if st.get("fp") else "끝낸 기록이 없음"
        elif st.get("status") != "done":
            why = "지난번에 끝나지 않음"
        elif missing:
            why = f"출력이 없음 ({missing[0]}" + (f" 등 {len(missing)}개)" if len(missing) > 1 else ")")
        else:
            print(f"  {name:10s} 건너뜀 (입력과 스크립트가 그대로)", flush=True)
            continue
        if a.dry_run:
            print(f"  {name:10s} 다시 만든다: {why}", flush=True)
            stale.add(name)
            continue
        resume = st.get("status") == "running" and st.get("fp") == fp and not forced
        since = st["started"] if resume else time.time()
        state[name] = {"fp": fp, "status": "running", "started": since}
        save()
        print(f"  {name:10s} 만드는 중 ({why}{', 끊긴 데서 이어서' if resume else ''}) ...", end="", flush=True)
        ctx.logs.mkdir(parents=True, exist_ok=True)
        (ctx.logs / f"{name}.log").write_text("", encoding="utf-8")
        t0 = time.time()
        run_step(ctx, name, since)
        sec = time.time() - t0
        missing = [p.name for p in outs if not p.exists()]
        if missing:
            print(f"\n[{name}] 끝났는데 출력이 없다: {missing[:5]}", flush=True)
            return 1
        state[name] = {"fp": fp, "status": "done", "started": since, "seconds": round(sec, 1), "holdout_from": ctx.holdout}
        save()
        ran.append((name, sec))
        print(f" {sec:.0f}초", flush=True)
    if a.dry_run:
        return 0
    write_report(ctx, ran)
    print(f"끝 ({time.time() - t_all:.0f}초). 보고서: {(ctx.lex / 'build_report.md').relative_to(root)}", flush=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n끊겼다. 같은 명령을 다시 돌리면 끝난 단계와 조각은 건너뛰고 이어서 만든다.", flush=True)
        sys.exit(130)
