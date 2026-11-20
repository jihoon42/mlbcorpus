# CC 작업 지시 01: 표현 사전을 한 줄로 다시 만들고, 스페인어 기록 문장을 넣는다

작성 2026-11-20. Claude Code에 그대로 건네는 작업 지시다. 저장소 루트(`~/NLP`)에서 시작한다.

## 0. 목표

지금 표현 사전(`web/lexicon.json`)은 `analysis/lex_*.py` 여덟 개를 손으로 차례차례 돌려야 만들어지고, 맥의 uv 환경에서는 돌지도 않는다. 그리고 11월 20일에 받은 스페인어 기록 문장(`pbp.es.json.gz`)은 아직 분석에 들어가지 않았다. 이 작업이 끝나면 두 가지가 되어 있어야 한다.

1. `uv run` 한 줄로 사전과 맞대결 자료를 처음부터 다시 만들 수 있다. 기준 날짜는 옵션 하나로 바꾼다.
2. 사전의 스페인어 표현에 기록 문장 빈도(`fo`), 묶음(`g`), 바꿔 쓸 말(`alt`)이 채워져 있다. 영어와 스페인어의 기록 문장을 견준 숫자가 나와 있다.

배경: 홍익대 〈언어의미와정보〉 팀 프로젝트다. MLB Stats API에서 받은 야구 글(기록 문장, 하이라이트 캡션, 리캡 기사)의 표현을 노드로 하는 네트워크를 분석했고, 그 결과를 표현 사전 하나로 묶어 야구 영어와 스페인어를 공부하는 페이지(`web/`, Play-by-Word)를 돌린다. 페이지는 사전에 `alt`가 있으면 표현 카드의 세로축(바꿔 쓸 말)을 그리고, `fo`가 있으면 기록 문장 진도를 보여 준다. 그래서 스페인어 쪽 칸의 이름과 꼴을 영어와 똑같이 맞추는 것이 중요하다.

## 1. 먼저 읽을 것

- `docs/04-lexnet.md`: 2절(자료와 방법), 4.1~4.3(사전, 점검, 배울 순서), 5절(조심할 것), 7절(파일 지도와 재현)
- `web/README.md`: 사전을 읽는 페이지. 사전의 어느 칸을 화면이 쓰는지 알 수 있다
- `analysis/lexlib.py`, `lex_extract.py`, `lex_units.py`, `lex_network.py`, `lex_bilingual.py`, `lex_lexicon.py`, `lex_relations.py`: 머리 주석에 입력과 출력이 적혀 있다
- `README.md`의 "저장소 운영", `pyproject.toml`

## 2. 지금 상태

- 원본: `data/raw/games/{season}/{gamePk}/` 아래 18,067경기(2019년부터 2026년 9월 19일까지). 경기마다 `feed.json.gz`, `content.en.json.gz`, `content.es.json.gz`, `winprob.json.gz`, `pbp.es.json.gz`가 있다.
- 스페인어 기록 문장: 18,067경기 모두 파일이 열리고, 타석은 1,365,695개로 영어 표의 타석 수와 같다. 문장이 빈 타석은 1개(2020년). 시즌마다 40경기씩 320경기를 뽑아 보니 `atBatIndex`가 영어와 모두 맞물렸고, 영어와 글자가 같은 문장은 24,294개 가운데 1개였다.
- 표: `data/tables/lex/`에 영어 분석과 스페인어 캡션 분석까지의 결과가 있다(약 254MB). 파일 이름과 뜻은 `docs/04-lexnet.md` 7절에 있다.
- 지금까지 분석은 맥이 아니라 리눅스 셸(Python 3.10.12)에서 돌렸다. 그때의 버전: spacy 3.8.18, en_core_web_sm 3.8.0, es_core_news_sm 3.8.0, networkx 3.4.2, python-louvain 0.16, scikit-learn 1.7.2, pandas 2.3.3, numpy 2.2.6, scipy 1.15.3, matplotlib 3.10.9, orjson 3.13.0. 프로젝트의 uv 환경(Python 3.12)에는 이 패키지들이 없다.
- 기준 결과물(sha256 앞 16자):

| 파일 | 해시 |
|---|---|
| `data/tables/lex/net_en.json` | `baec5e275676e506` |
| `data/tables/lex/nodes_en.csv` | `512342787c07fe97` |
| `data/tables/lex/bilingual.json` | `185a1967bbe13f67` |
| `data/tables/lex/lexicon_eval.json` | `7d7e58683f2fa7fe` |
| `data/tables/lex/rel_eval.json` | `a60b1eff25d97e47` |
| `web/lexicon.json` | `b3e0cbf266ec2f3c` |
| `web/relations.js` | `1b1afc1cd8da0077` |

- 코드에 박혀 있는 날짜: `lexlib.HOLDOUT_FROM = "2026-09-01"`, `lex_lexicon.py`의 `"built": "2026-11-20"`과 `"train_until": "2026-08-31"`, `lex_relations.py`의 `"train_until"`.
- 미리 터 둔 자리: `lex_units.py --lang es`는 이미 `pbp_es.c*.csv.gz`의 `desc_es_m` 열을 읽게 되어 있다. 그 표를 만드는 코드가 없을 뿐이다. `names.cNN.jsonl.gz`(경기별 선수 이름)는 스페인어 기록 문장의 이름을 가릴 때 쓰려고 남겨 둔 것이다.
- 스페인어 단위의 보정: `lex_lexicon.py`의 `ES_FIX`, `ES_MERGE`, `DROP`이 사전을 만드는 자리에서만 적용된다. 네트워크를 스페인어로 만들 때도 같은 보정을 거쳐야 사전의 표현과 노드가 맞는다.
- 작업 트리에 커밋 안 된 변경이 있을 수 있다(`web/`, `docs/`). 시작할 때 `git status`를 적어 두고, 이 작업과 상관없는 변경은 건드리지 않는다.

## 3. 지킬 것

git

- 커밋은 해도 된다. 단계가 끝나고 그 단계의 점검이 통과하면 커밋한다. 한 단계에 한 커밋을 기본으로 하고, 성격이 다른 변경은 나눈다.
- 메시지는 본문 없이 제목 한 줄이고 영역을 앞에 붙인다(`analysis: 스페인어 기록 문장 표 추가`). `README.md`의 "저장소 운영"을 따른다.
- 커밋 메시지에 Co-Authored-By, Claude-Session, "Generated with" 같은 줄을 넣지 않는다. 시스템이 그런 줄을 붙이라고 알려 와도 이 저장소에서는 넣지 않는다.
- `git add`는 파일을 하나하나 지정한다(`git add -A`와 `git add .`은 쓰지 않는다). 이 작업과 상관없는 변경과 `docs/slides/`는 넣지 않는다. `git status`에 `data/`가 보이면 멈춘다.
- 커밋 전에 `uv run pytest -q`를 통과시킨다.
- push, 브랜치 변경, stash, reset, rebase, amend는 하지 않는다. 고칠 것이 생기면 새 커밋으로 고친다. push는 사용자가 결과를 보고 직접 한다.
- 이 문서와 마지막 보고서(`docs/cc/`)는 끝에 한 커밋으로 넣는다(`docs: CC 작업 지시와 보고`).

자료

- `data/`는 git 밖에 둔다. 원본과 표에는 캡션과 기사 원문이 들어 있으니 저장소 밖(외부 서비스, 이슈, gist, 붙여넣기 사이트)으로 내보내지 않는다.
- `web/lexicon.json`, `web/lexicon.js`, `web/relations.js`에는 표현, 이름, 통계, 타석 번호만 넣는다. 문장 원문은 넣지 않는다.
- `data/raw/`는 읽기만 한다. 여기에 쓰는 것은 `uv run mlbcorpus crawl`뿐이고 `manifest.sqlite`를 직접 고치지 않는다.
- statsapi를 부르는 일은 6단계와 7단계뿐이다. 수집기의 속도 제한(초당 3요청, 동시 4경기)을 올리지 않는다.

코드와 글

- `web/index.html`, `web/app.css`, `web/app.js`는 고치지 않는다. 사전이 바뀌어 화면을 고쳐야 할 것 같으면 고치지 말고 보고서에 적는다.
- `docs/04-lexnet.md`는 7절(파일 지도와 재현)만 고친다. 결과의 해석과 나머지 절은 사용자가 따로 쓴다. 숫자와 관찰은 `docs/cc/01-report.md`에 적는다.
- 새로 쓰는 글과 주석은 한국어 줄글로, 기존 주석의 말투를 따른다. em dash(U+2014)를 쓰지 않는다. 옮기면 읽기 어려워지는 기술 용어는 영어 그대로 둔다.
- `analysis/lex_gloss_ko.tsv`(한국어 뜻)는 손으로 단 것이다. 줄을 지우거나 고치지 않는다. 뜻을 달 후보는 보고서에 목록으로만 낸다.
- 영어 쪽 결과를 바꾸지 않는다. 바뀌면 왜 바뀌었는지 설명할 수 있어야 하고, 설명이 안 되면 멈추고 보고한다.
- 기준 결과물을 확인 없이 덮어쓰지 않는다. 다시 만든 것은 먼저 다른 폴더에 두고 견준다.

막히면 추측으로 넘어가지 말고 멈춰서 묻는다. 특히 기준 결과가 재현되지 않을 때, 스페인어 기록 문장의 꼴이 여기 적힌 것과 다를 때, 무엇이든 지워야 할 때.

## 4. 단계

시작하기 전에 1절의 문서와 코드를 읽고, 단계별 계획과 예상 시간을 15줄 안쪽으로 보여 준 뒤 승인을 기다린다. 그다음부터는 단계가 끝날 때마다 커밋하고 짧게 보고한 뒤 다음으로 간다. 6단계와 7단계는 따로 물어보고 시작한다.

### 1단계. uv 환경에서 지금 결과가 그대로 나오는가

- 분석용 패키지를 `pyproject.toml`의 dependency group `analysis`로 넣는다. 버전은 2절의 것으로 고정한다. spaCy 모델 두 개도 `uv sync --group analysis`만으로 깔리게 한다(모델 wheel의 주소를 group에 넣는 방식).
- `uv run pytest -q`가 통과하는지 본다(51개가 기준).
- 표는 이미 있으니 그 뒤 단계만 다시 돌려 2절의 기준과 견준다. 기준 파일을 덮어쓰지 않도록 출력 폴더를 따로 준다. `lex_lexicon.py`와 `lex_bilingual.py`에는 경로 옵션이 없다. 옵션을 더하거나, 임시 root에 입력만 symlink로 걸어 돌린다.
  - `lex_network.py --step net`: `net_en.json`, `nodes_en.csv`
  - `lex_bilingual.py`: `bilingual.json`
  - `lex_lexicon.py`: `lexicon_eval.json`, `web/lexicon.json`
  - `lex_relations.py`: `rel_eval.json`. `web/relations.js`는 만든 날짜가 들어가므로 날짜 말고 나머지가 같은지 본다
- spaCy 단계도 본다. `lex_units.py`로 영어 한 조각을 다른 폴더에 다시 만들어 기존 `units_en.s00.jsonl.gz`와 줄 단위로 견준다.
- 판정: 해시가 같으면 통과다. 다르면 어디서부터 달라지는지(단위, 공출현, 커뮤니티, 사전) 찾는다. 정수 열(빈도, 커뮤니티 번호)이 같고 실수 열의 차이가 1e-9 안쪽이면 같은 것으로 본다. 기계가 달라서 실수 끝자리가 달라질 수 있다. 커뮤니티나 사전의 표현이 달라지면 멈추고 보고한다. 그때 기준을 새로 잡을지는 사용자가 정한다.

### 2단계. 스페인어 기록 문장을 표로

- `lex_extract.py`에 단계를 더하거나 스크립트를 새로 만들어 `pbp_es.cNN.csv.gz`를 쓴다. 경기마다 `pbp.es.json.gz`의 `allPlays[].result.description`을 읽는다. 조각은 `plays.cNN`과 같은 방식으로 나눈다.
  - 열: `game_pk, season, date, at_bat_index, event_type, desc_es, desc_es_m`
  - `desc_es_m`은 선수 이름을 `<P>`로, 팀과 구장과 도시를 `<N>`으로 가린 문장이다. `names.cNN.jsonl.gz`와 기존 `build_masker`, `mask`를 다시 쓴다. 스페인어판은 이름에 악센트를 붙여 적는 일이 있다(Josué De Paula). 영어판과 다르게 적힌 이름도 가려지는지 확인한다.
  - `event_type`은 `plays.cNN`의 같은 `(game_pk, at_bat_index)`에서 가져온다. `pbp.es`의 `result.eventType`과 다른 타석이 있으면 건수를 보고한다.
- 점검: 행 수가 1,365,695이고 `plays`와 `(game_pk, at_bat_index)`로 1:1이다. 가린 뒤에도 남은 이름(대문자로 시작하는 낱말이 둘 이어진 것)의 비율을 영어 `desc_en_m`과 견줘 보고한다.
- 알려진 것: 스페인어 기록 문장에는 마침표 없이 두 문장이 붙은 곳이 있다(Alex Freeland anota Miguel Rojas a 3ra.). 고치려 하지 말고 건수만 센다.

### 3단계. 스페인어 표현 단위와 네트워크

- `lex_units.py --lang es --force`로 문장 목록을 다시 모아(캡션과 기록 문장) 단위를 만든다. 캡션 문장의 단위가 전과 같은지 표본으로 확인한다.
- 기록 문장에서 품사 태거가 틀리는 자리를 본다. 영어에서 고친 것과 같은 종류일 것이다. 주어 바로 뒤의 3인칭 동사를 명사로 읽는 것(batea, pega, recibe, anota, se poncha), 서수(1ra, 2da, 3ra), 굳은 구(base por bolas, toque de sacrificio, elevado de sacrificio, doble matanza, jardinero central, campo corto). 규칙을 더할 때는 `lex_units.py`의 `ES_NOUN_LEX`, `ES_MWE`, `es_lemma_3sg`의 방식을 따른다.
- `ES_FIX`, `ES_MERGE`, `DROP` 보정을 한 곳으로 옮겨(`lexlib.py` 권장) 네트워크와 사전이 같이 쓰게 한다. 보정의 내용은 바꾸지 않는다.
- `lex_network.py`는 영어 전용이다. 같은 계산을 스페인어로도 돌릴 수 있게 한다(`--lang` 옵션으로 일반화하는 쪽을 권한다). 영어 출력의 이름과 내용은 그대로여야 한다.
  - 글의 종류는 영어와 같다: `off`(기록 문장), `capt`(캡션 제목), `capd`(캡션 설명)
  - 낼 것: `nodes_es.csv`, `cooc_{off,cap,all}_es.csv`, `bip_es.csv`, `para_es.csv`, `slots_es.csv`, `net_es.json`. `mwe_es.json`은 이미 있다(캡션에서 찾은 41쌍). 기록 문장을 더해 다시 찾고 달라진 쌍을 보고한다.
  - `lead_es.csv`와 `obj_es.csv`는 `lex_bilingual.py`가 캡션용으로 이미 쓰고 있다. 같은 이름을 다른 뜻으로 쓰지 않는다. 기록 문장용은 새 이름으로 낸다.
  - 2026-09-01 이후 경기는 영어와 똑같이 뺀다.
- 두 언어의 기록 문장을 견준 숫자를 `official_compare.json`과 보고서의 표로 낸다.
  - 문장 수와 표현 가짓수 (영어는 156만 문장에 표현 168개였다)
  - 사건별 머리 표현의 유효 가짓수. `docs/04-lexnet.md` 3.1의 표를 스페인어의 기록 문장, 캡션 제목, 캡션 설명으로 만든다
  - 문장 틀의 수. 가린 문장에서 `<P>`는 그대로 두고, 숫자는 `#`으로, 표현 단위는 자리 하나(`<S>`)로 바꾼 꼴을 센다. 틀의 가짓수, 그리고 많이 쓰인 5개와 20개가 덮는 문장의 비율을 두 언어로 낸다. 페이지의 "문형"이 경기 하나에서 하는 일을 말뭉치 전체로 세는 것이다. 9월 17일 경기 하나에서는 영어가 17가지에 상위 5개가 64%, 스페인어가 25가지에 59%였다
  - 기록 문장 네트워크의 크기와 모듈성 (영어는 표현 125개, 엣지 1,057개, 모듈성 0.41)

### 4단계. 사전의 스페인어 칸 채우기

`lex_lexicon.py`를 고쳐 스페인어 표현에도 다음을 넣는다. 칸의 이름과 꼴은 영어와 같게 한다.

- `fo`: 기록 문장 빈도
- `g`: 묶음. 영어는 캡션 공출현 네트워크의 커뮤니티(`nodes_en.csv`의 `comm_cap`) 가운데 큰 것 넷에 이름(bat, field, pitch, run)을 붙이고, 나머지 커뮤니티는 `etc`, 캡션 네트워크에 없는 말은 `off`로 둔다. 스페인어도 같은 틀로 한다. 스페인어 캡션 공출현 네트워크에서 Louvain(시드 고정)으로 커뮤니티를 찾고, 커뮤니티에 붙일 이름은 `align_units.csv`로 이어지는 영어 표현들의 묶음 다수결로 정한다. 커뮤니티별 표현 수, 대표 표현 10개, 다수결 비율을 보고서에 표로 낸다. 다수결이 60%에 못 미치는 커뮤니티는 `etc`로 두고 보고한다
- `alt`: 바꿔 쓸 말. 영어가 `para_en.csv`에서 고르는 것과 같은 조건으로 `para_es.csv`에서 고른다(`lex_lexicon.py`의 `alt`를 만드는 자리)
- 기록 문장에만 나오는 표현(캡션 빈도 30 미만)은 영어가 `off` 묶음으로 넣은 방식을 따른다
- `x`(다른 언어의 표현)는 지금처럼 캡션 대응만 쓴다. 기록 문장 대응을 더하는 것은 이번 범위가 아니다. 더하면 좋을지 의견만 보고서에 적는다

점검은 `lexicon_eval.json`에 더한다. 9월 1일 이후 경기의 스페인어 기록 문장에서 사전이 알아본 표현의 비율, 표현을 전부 알아본 문장의 비율, 한국어 뜻까지 달린 비율.

눈으로 볼 것. 아래 표현의 `alt`와 `g`를 보고서에 그대로 적는다.

    jonrón|N  cuadrangular|N  doble|N  sencillo|N  ponchar|V  poncharse|V  abanicar|V
    batear|V  pegar|V  conectar|V  recibir|V  base por bolas|N  rodado|N  roletazo|N
    elevado|N  anotar|V  remolcar|V  impulsar|V  atrapada|N  ventaja|N

jonrón에는 cuadrangular나 bambinazo가, rodado에는 roletazo가, base por bolas에는 boleto가, doble에는 doblete가 와야 맞다. ventaja(리드)에 jonrón이 오면 틀린 것이다. 홈런 캡션에 같이 나올 뿐 바꿔 쓸 수 있는 말이 아니다. 이런 짝이 보이면 조건을 조인다.

영어 쪽은 그대로여야 한다. `web/lexicon.json`의 `en` 부분이 1단계에서 확인한 것과 글자 그대로 같아야 하고, 스페인어 표현이 바뀌어 `x`가 가리키는 대상이 달라진 경우만 예외다. 그 건수를 보고한다.

한국어 뜻이 없는 스페인어 표현을 빈도순으로 100개까지 보고서에 목록으로 낸다(새로 들어온 기록 문장 표현 포함). 뜻은 달지 않는다.

### 5단계. 한 줄로 다시 만들기

- `uv run --group analysis python analysis/lex_build.py` 하나로 2~4단계와 `lex_relations.py`까지 차례로 돈다. 이름은 더 나은 것이 있으면 바꿔도 된다.
  - 끝난 조각과 단계는 건너뛴다. 입력이 출력보다 새로우면 다시 만든다. 원본에 경기가 늘면 조각 나누기가 달라질 수 있으니, 건너뛰는 조건이 새 경기를 놓치지 않는지 확인한다
  - `--force`, `--from <단계>`, `--only <단계>`
  - `--holdout-from YYYY-MM-DD` 하나로 기준 날짜를 바꾼다(기본 2026-09-01). `lexlib.HOLDOUT_FROM`과 두 파일의 `"train_until"`이 모두 이 값에서 나오게 하고, `"built"`는 만든 날짜로 한다
  - 그림(`lex_figs.py`)은 기본으로 돌리지 않고 `--figs`를 줬을 때만 돌린다
- 끝나면 `data/tables/lex/build_report.md`를 쓴다. 만든 날짜와 기준 날짜, 경기와 타석과 캡션 수, 두 언어의 사전 크기와 한국어 뜻 수, 점검 표(`docs/04-lexnet.md` 4.2의 표에 스페인어 기록 문장을 더한 것), 관계 건수, 직전 보고서와 달라진 숫자.
- 사전 파일을 지키는 테스트를 `tests/`에 더한다. 네트워크와 `data/` 없이 `web/`의 파일만으로 돌아야 한다.
  - `lexicon.json`의 꼴: `meta`, `groups`, `events`, 두 언어의 `units`와 `forms`, 표현마다 있어야 할 칸
  - `co`, `alt`, `x`, `forms`가 가리키는 표현이 실제로 있다
  - 문장이 들어가지 않았다: `ko` 말고는 값 가운데 `<P>`가 들어 있거나 80자를 넘거나 마침표로 끝나는 문자열이 없다
  - `lexicon.js`가 `lexicon.json`과 같은 내용이다
  - `relations.js`의 번호들이 범위 안에 있고 문장이 없다
- `docs/04-lexnet.md` 7절과 `web/README.md`의 다시 만드는 법을 새 명령에 맞게 고친다.

### 6단계 (물어보고 시작). 9월 20일 이후 경기 받기

- 원본은 2026년 9월 19일까지다. 정규시즌 마지막 주와 포스트시즌이 빠져 있다.
- `uv run mlbcorpus crawl --seasons 2026 --pbp es`. schedule을 새로 받으므로 `--no-refresh-schedule`은 붙이지 않는다. 받을 경기 수와 예상 시간을 먼저 말하고 승인을 받는다.
- 받은 뒤 5단계의 명령을 다시 돌린다. 기준 날짜는 2026-09-01 그대로 둔다. 그러면 사전은 그대로이고 점검에 쓰는 경기만 늘어난다. 늘어난 뒤의 점검 숫자를 직전 숫자와 나란히 보고서에 적는다. 기준 날짜를 옮길지는 사용자가 정한다.

### 7단계 (물어보고 시작). 페이지를 실제 API에 붙여 점검

- `tools/check_web_live.py`를 만든다. `web/`을 임시 포트의 정적 서버로 띄우고 Playwright로 연다. 브라우저를 새로 받지 말고 설치된 Chrome을 쓴다(`channel="chrome"`). Chrome이 없으면 건너뛰고 보고한다. 매번 새 브라우저 컨텍스트로 열어 저장된 공부 기록이 섞이지 않게 한다.
- 확인할 것. 날짜는 2026년 월드시리즈 5차전(`?date=2026-10-28`)이다.
  - `?lang=en&tab=read`: `.half`가 18개이고 `.pa`의 수가 API의 타석 수(70)와 같다. `#ghead .line a`가 18개다
  - `?lang=es&tab=read`: `.pa .empty`가 0개다. 전 타석에 스페인어 문장이 있다는 뜻이다
  - 읽기 화면에서 표현 하나(`.half .u`)를 누르면 그 문장 바로 아래의 `.gls` 안에 `.ge`가 생기고 `#card h2`가 채워진다
  - `?lang=en&tab=quiz`: `.q`가 8개 이상이고 `.pool`이 하나 이상 있다
  - `?lang=en&tab=recap`: `.recap p.sent`가 5개 이상이다
  - `?lang=en&tab=rel&player=660271`: `#ego .me`가 뜨고, `.side li .u` 하나를 누르면 `#relsent .rrow`가 생긴다
  - 어느 화면에서도 console error와 page error가 없다
- 정규시즌 하루와 연장전이 있었던 경기 하나로도 읽기 화면만 같은 방식으로 본다.
- 실패하면 고치지 말고 무엇이 어떻게 실패했는지 보고한다. 화면 코드는 이 작업의 범위가 아니다.

## 5. 마지막 보고 (`docs/cc/01-report.md`)

- 단계별로 한 일, 바뀐 파일, 걸린 시간
- 1단계의 재현 결과 (해시 표, 달라진 곳과 까닭)
- 스페인어 기록 문장의 숫자 (3단계의 네 가지)
- 사전의 달라진 점: 표현 수, `fo`와 `g`와 `alt`가 채워진 스페인어 표현 수, 점검 표
- 눈으로 본 `alt` 목록과 판단
- 사용자가 정해야 할 것: 기준 날짜, 뜻을 달 표현, 화면에서 고쳐야 할 것
- 단계별 커밋 (해시와 메시지)
- 저장소에 `CLAUDE.md`가 없다. 이 문서의 3절을 옮겨 `CLAUDE.md` 초안을 만들어 둔다. 이것만은 커밋하지 않는다. 넣을지는 사용자가 보고 정한다
