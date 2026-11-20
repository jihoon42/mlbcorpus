# CC 작업 보고 01: 표현 사전을 한 줄로 다시 만들고, 스페인어 기록 문장을 넣었다

작성 2026-11-21. `docs/cc/01-build-pipeline.md`의 지시에 대한 보고다. 숫자는 `data/tables/lex/` 아래의 표와 `data/tables/lex/build_report.md`에서 옮겼다.

## 0. 한눈에

두 목표는 모두 되었다.

1. `uv run --group analysis python analysis/lex_build.py` 한 줄로 사전과 맞대결 자료를 원본에서 다시 만든다. M1 Pro 맥에서 처음부터 약 9분 걸리고, 기준 날짜는 `--holdout-from`으로 바꾼다. 같은 원본이면 결과 파일이 글자 그대로 같다.
2. 사전의 스페인어 표현 1,045개에 묶음(`g`)이 모두 채워졌고, 기록 문장 빈도(`fo`)는 134개, 바꿔 쓸 말(`alt`)은 279개에 있다. 영어와 스페인어의 기록 문장을 견준 숫자는 `official_compare.json`과 이 보고서 3절에 있다.

지시서와 다르게 했거나 지시서의 예상과 달랐던 것이 여섯 가지 있다. 뒤에서 하나씩 설명한다.

| 무엇 | 지시서 | 실제로 한 것 | 까닭 |
|---|---|---|---|
| scipy 버전 | 1.15.3으로 고정 | Python 3.11 이상에서는 1.16.3 | 1.15.3의 macOS wheel이 macOS 27에서 읽히지 않는다. 사용자가 올리자고 했다 (2.3절) |
| 영어 쪽 결과 | 바꾸지 않는다 | 영어 표현 92개의 묶음(`g`)이 바뀌었다 | 기준 결과의 커뮤니티가 다시 만들 수 없는 것이었다. 사용자가 기준을 새로 잡기로 했다 (2절) |
| 스페인어 묶음(MWE) | 기록 문장을 더해 다시 찾는다 | 기록 문장과 캡션에서 따로 센다 | 한데 세면 `jardín central`과 `último out`이 빠진다 (3.2절) |
| 스페인어 `alt` | 영어와 같은 조건 | 명사끼리는 조건을 하나 더 건다 | 영어 조건만으로는 `elevado`에 `victoria`가 붙는다 (4.4절) |
| 남은 이름을 재는 잣대 | 대문자 낱말 둘이 이어진 것 | 문장 첫머리에 남은 이름 | 지시서의 잣대는 두 언어 모두 0이 나온다 (3.1절) |
| 경기를 더 받은 뒤의 사전 | 그대로일 것 | 처음에는 조금 달라졌고, 고쳐서 그대로이게 했다 | 표의 줄 순서가 동률을 가르는 데 쓰이고 있었다 (6.1절) |

영어 쪽에서 달라진 것을 모으면 셋이다. 묶음(`g`) 92개(1단계, 커뮤니티를 다시 뽑음), 다른 언어의 표현(`x`) 6개(4단계, 스페인어 굳은 구), 동률의 순서 46개 표현(6단계, `ev`와 `fm`과 `co`와 `alt`의 순서나 동률에서 잘리는 자리). 처음 사전(`b3e0cbf266ec2f3c`)과 견주면 하나라도 달라진 영어 표현은 1,052개 가운데 140개다. 표현의 이름과 품사, 빈도(`f`, `fo`), 등급(`t`), 한국어 뜻, 타구 수치(`num`), 글에 나오는 꼴에서 표현을 찾는 표(`forms`)는 모든 표현에서 처음과 같다.

6단계(9월 18일 이후 경기 받기)와 7단계(실제 API 점검)도 물어본 뒤에 했다. 175경기를 더 받아 점검용 경기가 225개에서 400개가 되었고, 페이지 점검 18개는 모두 통과했다 (6절).

## 1. 단계별로 한 일

| 단계 | 한 일 | 바뀐 파일 | 걸린 시간 |
|---|---|---|---|
| 준비 | 문서와 코드 읽기, 계획 | | 7분 |
| 1 | `analysis` group 추가, 기준 결과 재현, 원인 찾기, 노드 순서 고정 | `pyproject.toml`, `uv.lock`, `lex_network.py`, `lex_bilingual.py`, `web/lexicon.json`, `web/lexicon.js` | 26분 |
| 2 | 스페인어 기록 문장 표 | `lex_extract.py` | 9분 |
| 3 | 스페인어 단위 규칙, 보정을 `lexlib.py`로, `lex_network.py --lang`, 두 언어 비교 | `lex_units.py`, `lexlib.py`, `lex_network.py`, `lex_bilingual.py`, `lex_lexicon.py`, `lex_official.py`(새 파일) | 31분 |
| 4 | 사전의 스페인어 칸 | `lex_lexicon.py`, `web/lexicon.json`, `web/lexicon.js` | 7분 |
| 5 | 한 줄 빌드, 기준 날짜 옵션, 테스트, 문서 | `lex_build.py`(새 파일), `lexlib.py`, `lex_lexicon.py`, `lex_relations.py`, `tests/test_lexicon_files.py`(새 파일), `docs/04-lexnet.md` 7절, `web/README.md` | 34분 |
| 6 | 175경기 수집, 다시 만들기, 줄 순서 고정 | `lexlib.py`, `web/lexicon.json`, `web/lexicon.js`, `web/relations.js`, `docs/04-lexnet.md` 7절 | 32분 (수집 5분, 빌드 세 번 20분) |
| 7 | 페이지를 실제 API에 붙여 점검 | `tools/check_web_live.py`(새 파일), `pyproject.toml`, `uv.lock`, `docs/04-lexnet.md` 7절 | 8분 |

시작할 때의 `git status`는 `?? docs/cc/`, `?? docs/slides/` 둘뿐이었다. `docs/slides/`는 건드리지 않았다. `web/index.html`, `web/app.css`, `web/app.js`, `analysis/lex_gloss_ko.tsv`도 고치지 않았다. `data/raw/`에는 쓰지 않았다.

## 2. 1단계: 기준 결과는 재현되는가

### 2.1 결과

표에서 시작해 뒤 단계를 임시 폴더에서 다시 돌렸다.

| 파일 | 기준 해시 | 다시 만든 것 | |
|---|---|---|---|
| `net_en.json` | `baec5e275676e506` | 실행마다 다름 | 재현 안 됨 |
| `nodes_en.csv` | `512342787c07fe97` | 실행마다 다름 | 재현 안 됨 |
| `bilingual.json` | `185a1967bbe13f67` | `185a1967bbe13f67` | 같음 |
| `lexicon_eval.json` | `7d7e58683f2fa7fe` | `7d7e58683f2fa7fe` | 같음 |
| `rel_eval.json` | `a60b1eff25d97e47` | `a60b1eff25d97e47` | 같음 |
| `web/lexicon.json` | `b3e0cbf266ec2f3c` | 기준의 `nodes_en.csv`와 `net_en.json`을 넣으면 `b3e0cbf266ec2f3c` | 커뮤니티에 달림 |
| `web/relations.js` | `1b1afc1cd8da0077` | `1b1afc1cd8da0077` | 같음 |

그 밖에 확인한 것은 다음과 같다.

- spaCy 단계: 영어 한 조각(43,167문장)을 다시 만들어 `units_en.s00.jsonl.gz`와 견줬더니 한 줄도 다르지 않았다. 나중에 영어 네 조각 172,668문장 전체와 스페인어 캡션 176,449문장도 견줬고 모두 같았다. 리눅스에서 맥으로 옮겨도 품사 태깅은 그대로다.
- `seqs_en.pkl`을 다시 만든 것은 기준과 내용이 같다.
- 공출현 엣지(`cooc_*_en.csv`), 계열 관계(`para_en.csv`, `slots_en.csv`), 머리 표현(`lead_en.csv`), 타구 수치(`nuance_*.csv`), 묶음(`mwe_en.json`)은 해시가 같다.
- 2단계에서 표를 원본에서 통째로 다시 뽑아 봤다. 타석, 캡션, 리캡 표 48개가 기존과 내용이 같다.

### 2.2 달라진 곳과 까닭

기계나 버전의 차이가 아니었다. `lex_network.py`가 set을 순회한 순서대로 그래프에 노드를 넣는데, 그 순서는 Python의 문자열 해시를 따라 실행마다 달라진다. Louvain은 seed를 7로 고정해도 노드 순서에 따라 다른 커뮤니티를 낸다. 표본으로 구하는 매개 중심성(`btw_*`)과 `nodes_en.csv`, `bip_en.csv`의 행 순서도 같은 까닭으로 흔들린다.

확인한 방법은 셋이다.

- `PYTHONHASHSEED`를 같게 주면 두 실행이 글자 그대로 같고, 다르게 주면 달라진다.
- 기준 실행의 노드 순서가 `net_cap_en.gexf`에 남아 있다. 그 순서대로 그래프를 만들어 Louvain을 돌리면 995개 노드의 커뮤니티 번호가 모두 기준과 같고 모듈성도 0.4802로 같다. 계산은 이 맥에서 정확히 재현된다.
- 다만 기준 실행의 해시 씨앗은 남아 있지 않다. Python 3.10과 3.12는 문자열 해시 함수도 다르다. 그래서 처음부터 다시 만들어서는 기준의 커뮤니티를 얻을 수 없다.

커뮤니티를 새로 뽑으면 사전에서 달라지는 것은 영어 표현의 `g`뿐이다. 다른 칸, 스페인어, `lexicon_eval.json`은 그대로였다.

### 2.3 정한 것

지시서대로 멈추고 물었다. 사용자가 기준을 새로 잡기로 했다. 노드를 정렬해서 넣고 seed 7은 그대로 둔다. 고친 곳은 `lex_network.py`의 네 줄과 `lex_bilingual.py`의 네 줄이다.

| | 옛 기준 | 새 기준 |
|---|---|---|
| `nodes_en.csv` | `512342787c07fe97` | `759331fe294fb91a` |
| `net_en.json` | `baec5e275676e506` | `1df39c1fb55a35e3` |
| 캡션 네트워크의 커뮤니티 수, 모듈성 | 13, 0.4802 | 11, 0.4788 |
| 큰 묶음 넷의 크기 | 313, 257, 216, 156 | 305, 254, 207, 179 |
| 기록 문장 네트워크의 모듈성 | 0.4179 | 0.4186 |
| 사전의 영어 묶음 (bat, field, pitch, run, off, etc) | 309, 255, 215, 155, 65, 53 | 301, 205, 253, 178, 65, 50 |
| 커뮤니티와 사건의 일치도 (표현 수, NMI 사건, NMI 주인공) | 449, 0.492, 0.584 | 444, 0.496, 0.546 |

`g`가 바뀐 영어 표현은 1,052개 가운데 92개이고 캡션 쓰임으로는 5.6%다. 많이 옮긴 쪽은 field에서 run(31개), etc에서 pitch(15개), field에서 pitch(12개)다. 사전은 `g`를 빼면 옛 기준과 글자 그대로 같다. `bilingual.json`, `lexicon_eval.json`, `rel_eval.json`, `relations.js`의 해시는 바뀌지 않았다. 고친 뒤에는 해시 씨앗을 달리해 돌려도 표와 사전이 모두 같다.

6단계에서 표의 줄 순서를 고정하면서 두 파일의 해시가 한 번 더 바뀌었다(`nodes_en.csv` `af57bbd652fa9a37`, `net_en.json` `e90a5936466ec41e`). 내용에서 달라진 것은 사건 빈도가 동률인 표현 88개의 `top_event_cap`과 `net_en.json`의 `contexts` 키 순서뿐이다. 커뮤니티는 세 네트워크 모두 노드마다의 번호까지 위의 새 기준과 같다(기록 문장 125개, 캡션 995개, 전체 1,023개 노드).

옛 기준의 표는 `data/tables/lex.base-20261120/`에 통째로 남겨 두었다(245MB, git 밖).

`docs/04-lexnet.md` 3.2절의 숫자는 옛 기준 파일과도 맞지 않는다. 문서는 묶음 크기 322, 262, 201, 132와 표현 443개, NMI 0.52와 0.62로 적었는데, 옛 기준 파일은 313, 257, 216, 156과 449개, 0.492와 0.584다. 문서가 그보다 앞선 실행에서 나온 것으로 보인다. 어느 기준을 쓰든 3.2절의 숫자는 다시 적어야 한다.

scipy는 사용자의 뜻에 따라 버전을 올렸다. uv가 고르는 1.15.3의 `macosx_14_0` wheel은 macOS 27의 dyld가 `_spropack` 모듈을 거부해서 `scipy.sparse`와 scikit-learn이 import되지 않는다. 1.16.0부터는 읽힌다. 1.16은 Python 3.11부터라서 3.10에서는 1.15.3을 그대로 쓰게 조건을 달았다. scipy는 scikit-learn의 NMI 계산에만 쓰이고, 1.15.3과 1.16.3으로 낸 네트워크 단계의 출력 14개는 글자 그대로 같다.

## 3. 스페인어 기록 문장

### 3.1 표로 만들기 (2단계)

`lex_extract.py --step pbp_es`가 `pbp_es.cNN.csv.gz`를 쓴다. 16개 조각이 14초에 끝난다. 조각의 경기 목록은 `plays.cNN`을 그대로 따른다.

아래는 6단계 전, 18,067경기일 때의 수다. 175경기를 더 받은 뒤에는 1,378,815행이고, `plays`와 1:1인 것과 빈 문장 1개, `eventType`이 다른 타석 0건은 그대로다.

| 점검 | 결과 |
|---|---|
| 행 수 | 1,365,695 (지시서와 같음) |
| `plays`와 `(game_pk, at_bat_index)`로 1:1 | 그렇다. 줄 순서도 같다 |
| 문장이 빈 타석 | 1개 (2020-07-24, 경기 631641, 타석 40) |
| `eventType`이 영어와 다른 타석 | 0건 |
| 영어와 글자가 같은 문장 | 30개 (`Status Change - Delayed: Rain` 8개, 영어 약식 문장 22개) |
| 마침표 없이 문장이 붙은 줄 | 51,430줄 (3.77%). 영어는 0줄 |

마침표 없이 붙는 자리는 `anota` 뒤다(`... anota Elvis Andrus anota .`). 모두 57,658곳이다. 지시대로 고치지 않고 세기만 했다. `anota .`처럼 마침표 앞에 빈칸이 있는 줄은 13,874줄이다.

이와 별개로 가리개가 문장을 붙이는 일이 두 언어 모두에 있다. 이름이 `Jr.`로 끝나고 다음 문장이 이름으로 시작하면 두 이름이 `<P>` 하나로 합쳐진다. `... a jardinero izquierdo Dwight Smith Jr. Brian Dozier anota.`가 `... a jardinero izquierdo <P> anota.`가 된다. 영어 5,624줄, 스페인어 4,591줄이다. 전부터 있던 일이고, 고치면 영어 문장도 달라지므로 그대로 두었다.

가린 뒤에 남은 이름. 지시서의 잣대(대문자로 시작하는 낱말이 둘 이어진 것)는 두 언어 모두 0이 나온다. 가리개가 문장 첫머리가 아닌 대문자 낱말을 모두 `<N>`으로 바꾸기 때문이다. 그래서 문장 첫머리에 남은 이름으로 다시 셌다.

| | 스페인어 | 영어 |
|---|---|---|
| 문장 조각 | 1,758,426 | 1,816,027 |
| 첫머리에 이름이 남은 조각 | 2,103 (0.120%) | 2,187 (0.120%) |

남은 이름은 두 언어가 같다. 그 경기의 명단과 다르게 적힌 이름들이다(Nate Lowe, Ji Hwan Bae, Josh Fuentes, Andy Young, Mike Soroka 등. 명단에는 Nathaniel, Jihwan, Joshua, Andrew, Michael로 있다).

스페인어판만 다르게 적는 이름도 있었다. 2019년의 Nicholas Castellanos 873건과 Michael Brosseau 132건이 그렇다. 영어 문장을 가릴 때는 명단의 이름 토막(법적 이름 Nicholas 따위)을 같이 썼는데 `names.cNN`에는 그 토막이 남아 있지 않았다. `names.cNN`에 `extra` 칸을 더해 토막을 남기게 고쳤고, 그 뒤 스페인어 쪽 남은 이름이 3,107개에서 2,103개로 줄었다. 악센트를 붙여 적은 이름은 가리개가 악센트를 떼고 맞추므로 문제없이 가려진다(이름에 악센트가 있는 줄 64,581개 가운데 남은 것 0).

`<P>`의 수는 스페인어가 18,375개 적다. 스페인어 틀의 차이다. 주자가 움직인 땅볼에서 영어는 `grounds out, second baseman A to first baseman B`로 야수 둘을 적고 스페인어는 `batea rodado de out a primera base B`로 하나만 적는다(18,038타석).

그 밖에 본 원본의 흠. 문장 첫머리에 `Null`이 붙은 줄이 134개 있다(`Null Athletics reto ...`). `avanza a la 3ra, on error en tiro ...`처럼 영어 `on`이 남은 줄이 4,300개쯤 있다. `a cabo a 2da`(영어의 out at 2nd)와 `en jugada de infield fly`는 스페인어판의 틀이 잘못 옮겨진 것으로 보이는데 각각 25,000타석, 8,000타석쯤에 나온다. 문장은 그대로 두었다.

### 3.2 표현 단위와 묶음 (3단계)

캡션 문장의 단위. 문장만 다시 모았을 때(`--force`)는 캡션 문장 176,449개의 단위가 전과 하나도 다르지 않았다. 기록 문장에서 새로 들어온 문장은 6,020가지뿐이다. 규칙을 더한 뒤에는 캡션 문장 1,292개(0.73%)의 단위가 달라졌다. 영어 단위는 전부 그대로다.

기록 문장에서 태거가 틀리던 자리와 더한 규칙(`lex_units.py`, 스페인어에만 적용).

| 틀리던 자리 | 건수 | 규칙 |
|---|---|---|
| `batea rodado batea para ...`의 둘째 `batea`를 명사로 | 26,641 | `ES_VERB_LEX`: `batea`는 어느 자리에서나 동사 |
| 판정 문구 뒤의 주어(`... la decisión: <P> se poncha`)를 주어로 못 봄 | 약 3,500 | 판정 문구 끝과 쌍점 뒤의 이름도 주어로 본다 |
| `<P> reto (...) negado`의 `reto`를 동사나 형용사로 | 8,949 | `ES_NOUN_LEX`에 `reto`, `elevadito`. 주어 뒤에 와도 명사(`ES_NOUN_HARD`) |
| `Null`, `on` | 4,500 | 단위로 세지 않는다(`ES_SKIP`) |
| `atrapado`, `sorprendido`의 기본형 | 1,600 | `ES_E_VERBS`에 더함 |
| 전치사가 낀 굳은 구 | | `ES_MWE`에 `territorio de foul`, `error en tiro`, `error en fildeo`, `reglas de terreno` |

캡션에서 달라진 단위는 `error en tiro` 357건, `territorio de foul` 286건, `error en fildeo` 106건, `reglas de terreno` 81건, 빠진 `on` 447건(대부분 스페인어 칸에 남은 영어 문장이라 뒤에서 걸러진다), 동사로 돌아온 `batea` 17건이고, 나머지는 열 건 안쪽이다. 지시서가 든 것 가운데 `pega`, `anota`, `out`은 `ES_MERGE`가 이미 고치고, 서수는 `normalize`가 이미 지우고 있었다. `base por bolas`, `toque de sacrificio`, `elevado de sacrificio`, `doble matanza`는 `ES_MWE`에 있었고, `jardinero central`과 `campo corto`는 통계로 묶인다.

고치지 못한 것. 문장 첫머리에 이름이 남은 문장(`Nate <P> se poncha`)에서는 주어를 못 찾아서 `ponchar`가 기록 문장에 534번 나온 것으로 세어진다(실제로는 `poncharse`다). `atrapado`는 주어 바로 뒤에서는 `atrapar`로, 그 밖의 자리에서는 `atrapado|M`으로 갈린다. `jardinero derecho`는 1%가 명사로 읽혀 `jardinero derecho|N`이 따로 생긴다.

보정 옮기기. `ES_FIX`, `ES_MERGE`, `DROP`을 `lexlib.py`로 글자 그대로 옮겼고 내용은 바꾸지 않았다. 스페인어 네트워크와 사전은 같은 단위열(`seqs_es.pkl`)을 쓴다. `lex_bilingual.py`는 전과 같은 계산(캡션만, 자체 보정 `es_fix`, 캡션 안에서 찾은 묶음)을 그대로 둔다. 같은 단위열로 맞추면 영어 사전의 `x` 비율이 넓게 흔들리기 때문이다. 그래서 스페인어 캡션 설명의 머리 동사 유효 가짓수가 두 파일에서 조금 다르다(`lead_reg_es.csv`의 홈런 21.51, `lead_es.csv`의 홈런 21.69).

묶음(`mwe_es.json`). 지시서는 기록 문장을 더해 다시 찾으라고 했다. 세 글을 한데 세어 다시 찾으면 57쌍이 나오는데, 캡션에서 굳은 쌍 둘이 빠진다. `jardín central`(12,341번)과 `último out`(3,121번)이다. 기록 문장 150만 개에서 `out`과 `central`의 빈도가 수십 배가 되어 조건에서 밀린 것이다. 둘 다 `lex_gloss_ko.tsv`에 뜻이 달려 있다. 그래서 스페인어는 기록 문장과 캡션에서 따로 세고, 어느 한쪽에서라도 조건을 채운 쌍을 묶게 했다(`lex_network.MWE_GROUPS`). 영어는 전과 같이 한데 센다.

- 기존 41쌍은 모두 그대로다.
- 새로 생긴 16쌍: `primero base`(292,475), `jardinero central`(159,747), `jardinero derecho`(147,862), `jardinero izquierdo`(144,263), `segundo base`(134,796), `campo corto`(133,303), `tercero base`(101,283), `línea fuerte`(45,019), `infield fly`(8,172), `base por bolas intencional`(4,283), `batazo dejado`(669), `sorprendido fuera`(403), `territorio foul`(203), `strike automático`(155), `intento fallido`(135), `pelota bateado`(79).
- 건수가 늘어난 쌍: `jardín izquierdo` 15,902에서 37,789, `jardín derecho` 15,124에서 28,812, `jardín central` 12,341에서 21,941, `foul tip` 223에서 20,454.

한데 세는 쪽이 낫다고 보면 `MWE_GROUPS["es"]`를 `None`으로 바꾸면 된다. 묶음의 이름은 기본형을 이은 꼴이라 `primera base`가 `primero base`로 적힌다(전부터 `parte alto` 따위가 그랬다). 글에 나오는 꼴(`fm`)은 `primera base`다.

`lex_network.py --lang es`는 `nodes_es.csv`, `cooc_{off,cap,all}_es.csv`, `bip_es.csv`, `para_es.csv`, `slots_es.csv`, `net_es.json`, `mwe_es.json`을 낸다. 기록 문장까지 든 머리 표현 표는 `lead_reg_es.csv`로 냈다(`lead_es.csv`는 `lex_bilingual.py`의 것 그대로다). 영어 출력은 이름과 내용이 그대로이고 새 기준과 해시가 같다. 2026-09-01 이후 경기는 영어와 똑같이 뺀다.

### 3.3 두 언어의 기록 문장을 견준 숫자

2026년 8월 31일까지의 1,348,514타석이다(`official_compare.json`, `lex_official.py`).

문장 수와 표현 가짓수.

| | 영어 | 스페인어 |
|---|---|---|
| 문장 (표현이 하나라도 있는 것) | 1,556,314 | 1,537,461 |
| 표현 가짓수 | 168 | 174 |
| 30번 넘게 나온 표현 | 129 | 117 |

사건별 머리 표현의 유효 가짓수.

| 사건 | 영어 기록 문장 | 스페인어 기록 문장 | 스페인어 캡션 제목 | 스페인어 캡션 설명 |
|---|---|---|---|---|
| 단타 | 1.03 | 1.00 | 16.28 | 20.88 |
| 2루타 | 1.23 | 1.00 | 15.36 | 19.19 |
| 홈런 | 1.13 | 1.00 | 26.29 | 21.51 |
| 범타 | 3.56 | 1.00 | 63.81 | 50.94 |
| 삼진 | 1.72 | 1.01 | 30.15 | 6.69 |
| 볼넷 | 1.00 | 1.00 | 16.24 | 9.83 |

스페인어 기록 문장은 여섯 사건 모두 머리 동사가 하나다. 안타는 `pegar`, 범타와 홈런은 `batear`, 삼진은 `poncharse`, 볼넷은 `recibir`가 100%다. 영어는 범타에서 `ground out` 42.9%, `fly out` 30.8%, `line out` 14.3%로 갈리고 삼진도 `strike out` 77.0%와 `call out` 23.0%로 갈린다. 스페인어는 그 차이를 명사에 싣는다(`batea rodado de out`, `batea elevado de out`, `batea línea de out`). 스페인어 캡션 제목의 가짓수가 영어 제목(단타 3.3, 홈런 4.7)보다 훨씬 큰 것은 스페인어 제목이 동사 문장이기 때문이다. 영어 제목은 명사구라서 머리가 명사다.

문장 틀. 가린 문장에서 `<P>`는 그대로 두고 숫자는 `#`, 표현 단위는 `<S>`로 바꿨다. 서비스처럼 표현이 하나도 없는 문장(`<P> to 3rd.`)은 뺐다.

| | 영어 | 스페인어 |
|---|---|---|
| 틀의 가짓수 | 992 | 1,232 |
| 100번 넘게 나온 틀 | 122 | 143 |
| 많이 쓰인 5개가 덮는 문장 | 65.4% | 62.6% |
| 많이 쓰인 20개가 덮는 문장 | 93.6% | 90.1% |

9월 17일 경기 하나에서 잰 것(영어 17가지에 64%, 스페인어 25가지에 59%)과 같은 방향이다. 가장 흔한 틀은 영어가 `<P> <S> to <S> <P>.`(16.2%), `<P> <S>.`(14.3%), `<P> <S> <S>.`(13.4%)이고, 스페인어가 `<P> <S> <S>.`(20.7%), `<P> <S> <S> de <S> a <S> <P>.`(17.0%), `<P> <S> <S> de <S>, <S> <P> a <S> <P>.`(10.2%)다. 스페인어의 틀이 많은 데는 마침표 없이 붙은 문장도 한몫한다. 표현이 없는 문장까지 세면 영어 995가지에 상위 5개 60.2%, 스페인어 1,235가지에 62.3%다.

기록 문장 네트워크.

| | 영어 | 스페인어 |
|---|---|---|
| 표현 | 125 | 114 |
| 엣지 | 1,057 | 909 |
| 커뮤니티 | 7 | 7 |
| 모듈성 | 0.4186 | 0.4312 |

스페인어의 묶음도 문장 틀의 조각이다. 땅볼 아웃(`batear`, `out`, `rodado`, `primero base`, `campo corto`), 안타(`pegar`, `sencillo`, `línea`, `jardinero central`), 홈런(`elevado`, `jonrón`, `jardín izquierdo`), 삼진(`poncharse`, `tirar`, `foul tip`), 볼넷(`recibir`, `base por bolas`), 실책 출루(`embasarse`, `error en tiro`), 판정 문구(`reto`, `decisión`, `mantener`)로 갈린다.

## 4. 사전

### 4.1 달라진 점

| | 전 | 지금 |
|---|---|---|
| 영어 표현 | 1,052 | 1,052 |
| 스페인어 표현 | 1,007 | 1,045 |
| 한국어 뜻이 달린 표현 (영어, 스페인어) | 585, 426 | 585, 427 |
| `fo`가 0보다 큰 스페인어 표현 | 칸 없음 | 134 |
| `g`가 있는 스페인어 표현 | 칸 없음 | 1,045 (bat 261, pitch 250, field 230, off 118, etc 93, run 93) |
| `alt`가 있는 스페인어 표현 | 칸 없음 | 279 (동사 194, 명사 85) |
| 캡션에는 30번이 안 되지만 기록 문장 덕에 들어온 표현 | | 25 |
| 파일 크기 | 569KB | 623KB |

스페인어 표현은 38개가 새로 생겼고 없어진 것은 없다. 새 표현은 수비 위치(`primero base`, `jardinero central`, `campo corto`), 굳은 구(`territorio de foul`, `error en tiro`), 기록 문장의 꾸미는 말(`fuertemente`, `suavemente`, `línea fuerte`), 판정 문구(`sustentado`, `negado`) 따위다. 칸의 이름과 꼴은 영어와 같다(`u, c, f, fo, t, g, ev, co, alt, x, fm`, 있으면 `ko`). `f`는 영어처럼 캡션 빈도이고 등급(`t`)도 캡션 빈도 순위로 매긴다. `num`(타구 수치)은 영어에만 있다.

### 4.2 묶음에 이름 붙이기

스페인어 캡션 공출현 네트워크(표현 933개, 엣지 12,627개, 모듈성 0.4577)의 커뮤니티마다, 표현 하나가 `align_units.csv`에서 가장 잘 맞는 영어 표현의 묶음에 한 표를 던지게 했다.

| 커뮤니티 | 표현 수 | 붙인 이름 | 다수결 | 표 | 대표 표현 |
|---|---|---|---|---|---|
| 1 | 261 | bat | bat 92% | bat 62, pitch 3, etc 1, run 1 | entrada, ventaja, sencillo, carrera, conectar, doble, jonrón, pegar, remolcar, dar |
| 8 | 230 | field | field 75% | field 61, run 11, pitch 4, bat 3, etc 2 | out, retirar, hacer, gran, roletazo, atrapado, atrapar, atrapada, sacar, tiro |
| 5 | 215 | pitch | pitch 80% | pitch 61, run 8, field 4, etc 2, bat 1 | juego, victoria, ponchar, primero, sellar, ponche, segundo, conseguir, triunfo, salir |
| 4 | 93 | run | run 68% | run 28, pitch 7, etc 3, field 1, bat 1, off 1 | base, jugada, home, segundo base, llegar, robarse, revisión, mantener, ser, tercero base |
| 2 | 67 | etc | run 52% | run 12, etc 4, pitch 3, bat 2, field 2 | anotar, producir, plato, error, recibir, lanzamiento, gracias, jugada de selección, out forzado, lanzamiento descontrolado |
| 6 | 35 | pitch | pitch 71% | pitch 10, bat 3, field 1 | hit, partido, impulsor, empate, romper, salvar, racha, consecutivo, igualar, récord |
| 7 | 12 | etc | 표 없음 | | fly, single, play, double, catch, rbi, diving, sliding, run, groundout |
| 3 | 10 | etc | pitch 86% | pitch 6, etc 1 | superar, lista, regreso, lesión, regresar, lugar, puesto, lesionado, histórico, sufrir |
| 0 | 2 | etc | pitch 100% | pitch 1 | ayudar, causa |
| 9 | 2 | etc | bat 100% | bat 2 | cumpleaños, celebrar |

- 다수결이 60%에 못 미쳐 `etc`로 둔 것은 2번 커뮤니티 하나다(67개, run 52%). 득점과 출루가 섞인 묶음이라 `anotar`와 `recibir`가 `etc`가 되었다.
- 표현이 20개가 안 되는 커뮤니티 넷은 표가 몇 개 안 되어 `etc`로 두었다. 지시서에는 없는 조건이고 `lex_lexicon.GROUP_MIN_SIZE`로 바꿀 수 있다. 영어가 큰 묶음 넷에만 이름을 붙이는 것에 맞춘 것이다.
- 6번(35개)은 pitch 71%로 이름이 붙어 pitch가 두 커뮤니티다. 영어의 pitch 묶음에 `game`, `win`, `save`가 들어 있어서 경기 상황의 말이 그쪽으로 간다.
- 표를 던진 표현은 커뮤니티마다 4분의 1쯤이다. `align_units.csv`에서 30번 넘게 만나고 score가 0.05를 넘는 짝만 썼다.
- 7번(12개)은 스페인어 칸에 남은 영어 낱말이다. 전부터 사전에 있던 것이다.

### 4.3 처음 보는 경기에서 얼마나 통하는가

6단계 전, 곧 2026년 9월 1일부터 17일까지의 225경기(타석 17,180개, 캡션 2,959건)로 잰 것이다. 경기를 더 받은 뒤의 숫자는 6.1절에 나란히 있다.

| 글 | 사전이 알아본 표현 | 표현을 전부 알아본 문장 | 한국어 뜻까지 달린 표현 |
|---|---|---|---|
| 영어 캡션 설명 | 98.4% | 90.1% | 96.0% |
| 영어 캡션 제목 | 98.9% | 97.8% | |
| 영어 기록 문장 | 100% | 99.99% | 99.3% |
| 스페인어 캡션 설명 | 98.2% | 90.5% | 93.4% |
| 스페인어 캡션 제목 | 98.1% | 96.7% | |
| 스페인어 기록 문장 | 100% | 100% | 73.1% |

- 영어 숫자는 하나도 달라지지 않았다.
- 스페인어 기록 문장은 표현 68,465개를 모두 알아본다. 한국어 뜻까지 달린 비율이 73.1%인 것은 새 표현에 뜻이 없어서다. `primero base` 5.3%, `jardinero` 셋 8.5%, `segundo base` 2.5%, `campo corto` 2.3%, `tercero base` 1.7%, `elevadito` 1.2%를 차지한다. 수비 위치 일곱과 `elevadito`, `fuertemente`, `línea fuerte`, `territorio de foul`, `foul tip`의 열두 개에 뜻을 달면 97%쯤이 된다.
- 스페인어 캡션 설명의 뜻 달린 비율이 94.2%에서 93.4%로 내려갔다. 뜻이 있던 `primero`와 `base`가 뜻이 없는 `primero base`로 묶였기 때문이다.

### 4.4 눈으로 본 `alt`와 `g`

| 표현 | `g` | `alt` |
|---|---|---|
| jonrón\|N | bat | hr, cuadrangular, bambinazo, grand slam, tablazo, vuelacercas |
| cuadrangular\|N | bat | jonrón, hr, bambinazo, grand slam, tablazo, vuelacercas |
| doble\|N | bat | doblete |
| sencillo\|N | bat | hit, imparable |
| ponchar\|V | pitch | lograr, conseguir, abanicar, registrar, cerrar, terminar |
| poncharse\|V | field | ponchar, abanicar, registrar, completar, terminar, concretar |
| abanicar\|V | pitch | ponchar, lograr, conseguir, registrar, cerrar, recetar |
| batear\|V | bat | conectar, pegar, remolcar, impulsar, producir, empujar |
| pegar\|V | bat | conectar, empatar, disparar, extender, abrir, sacudir |
| conectar\|V | bat | pegar, batear, disparar, extender, abrir, sacudir |
| recibir\|V | etc | negociar, caminar, golpear, abandonar |
| base por bolas\|N | pitch | boleto, pasaporte |
| rodado\|N | pitch | roletazo, roleta, rola, revés, inicial |
| roletazo\|N | field | rodado, roleta, rola, revés |
| elevado\|N | pitch | elevadito |
| anotar\|V | etc | llegar, embasarse, ganar, cruzar, ruedar, alcanzar |
| remolcar\|V | bat | pegar, impulsar, producir, batear, empujar, traer |
| impulsar\|V | bat | remolcar, producir, batear, empujar, traer, extender |
| atrapada\|N | field | salto, captura |
| ventaja\|N | bat | (없음) |

판단.

- 지시서가 기대한 넷은 모두 맞다. `jonrón`에 `cuadrangular`와 `bambinazo`, `rodado`에 `roletazo`, `base por bolas`에 `boleto`, `doble`에 `doblete`가 왔다. `ventaja`에는 `jonrón`이 오지 않는다.
- 처음에는 틀린 짝이 있었다. 영어와 같은 조건만 쓰면 `elevado`에 `atrapada`, `victoria`, `captura`, `espectacular`가, `rodado`에 `jugada`, `fildeo`, `parada`가, `sencillo`에 `racha`가, `atrapada`에 `elevado`, `pelota`, `victoria`, `cabeza`가 붙었다. 같은 장면의 캡션에서 목적어 자리에 올 뿐 바꿔 쓸 수 있는 말이 아니다.
- 그래서 조건을 하나 조였다. 스페인어 명사끼리는 두 명사를 목적어로 삼는 동사의 분포가 닮아야 한다(코사인 0.2 이상, 두 명사 모두 목적어로 20번 넘게 나올 것. `lex_lexicon.same_verbs`). `conecta un jonrón`과 `conecta un cuadrangular`는 통과하고 `atrapa un elevado`와 `hace una atrapada`는 걸러진다. 맞는 짝은 0.25에서 0.98(jonrón과 cuadrangular 0.96, doble과 doblete 0.95, rodado와 roletazo 0.78), 틀린 짝은 대부분 0.00에서 0.07(elevado와 victoria 0.01, rodado와 jugada 0.03, ventaja와 jonrón 0.01)이었다. 이 조건으로 `alt`가 있는 명사가 114개에서 85개로 줄었다.
- 남은 흠. `rodado`의 `revés`와 `inicial`, `atrapada`의 `salto`는 바꿔 쓸 말이 아니다. 빈도가 낮은 명사에는 틀린 짝이 더 남아 있다. `jardín`에 `jonrón`과 `cuadrangular`, `corredor`와 `bateador`와 `hombre`에 구종 이름(`recta`, `curva`, `slider`), `territorio de foul`에 `captura`와 `velocidad`가 붙는다. `poncha al corredor`와 `poncha con una recta`를 가르지 못해서다. 목적어를 "동사 뒤 다섯 토큰 안의 첫 명사"로 잡는 규칙의 한계다.
- 동사는 영어와 같은 조건 그대로다. `ponchar`에 `lograr`, `conseguir`, `registrar`가 `abanicar`보다 먼저 온다. `logra el ponche`의 가벼운 동사들이고, 후보를 빈도순으로 고르기 때문이다. 영어도 `strike out`에 `end`와 `collect`가 온다. 동사에도 조건을 걸지는 정해 주면 된다.
- `g`는 대체로 그럴듯하다. `poncharse`가 field, `rodado`와 `elevado`가 pitch인 것은 캡션에서 이 말들이 야수나 투수의 장면에 같이 나오기 때문이다. 영어의 `walk|V`가 pitch인 것과 같은 까닭이다.

### 4.5 영어 쪽은 그대로인가

`web/lexicon.json`의 `en` 부분은 1단계에서 확인한 것과 견줘 표현 1,052개의 키와 순서, `forms`가 같고, 달라진 칸은 `x` 여섯 개뿐이다.

| 영어 표현 | 전 | 지금 |
|---|---|---|
| throwing error\|N | error 0.45, error de tiro 0.17, tiro 0.09 | error 0.26, error de tiro 0.17, error en tiro 0.18, tiro 0.09 |
| foul territory\|N | territorio 0.40, terreno de foul 0.20 | terreno de foul 0.25, territorio de foul 0.22 |
| error\|N | error 0.54, carrera 0.07 | error 0.46, carrera 0.07 |
| fielding error\|N | error de fildeo 0.35, error 0.29 | error de fildeo 0.35, error 0.22 |
| pop\|N | elevado 0.66 | elevado 0.67 |
| smack\|V | conectar, pegar, batear, disparar | conectar, batear, pegar, disparar (순서만) |

가리키는 대상이 달라진 것이 2건, 대상은 같고 비율만 달라진 것이 3건, 순서만 달라진 것이 1건이다. 모두 스페인어 굳은 구 넷과 `batea` 규칙에서 나왔다. `relations.js`는 이때까지 해시가 그대로였다.

6단계에서 한 번 더 달라졌다. 표의 줄 순서를 고정하면서 동률을 가르는 순서가 바뀌었기 때문이다(6.1절). 영어 표현 46개에서 `ev` 32곳, `fm` 7곳, `co` 5곳, `alt` 2곳이 달라졌다. `ev`를 보면 20곳은 비율이 같은 두 사건의 순서가 바뀐 것이고(`alds`의 범타 0.42와 삼진 0.42), 12곳은 셋째 자리가 같은 비율의 다른 사건으로 바뀐 것이다. `x`와 `g`, 표현의 수, `forms`는 그대로다. 스페인어는 50개 표현에서 `ev` 36곳, `fm` 6곳, `alt` 5곳, `co` 3곳, `t` 2곳이 달라졌고 4.4절의 스무 표현은 그대로다. `relations.js`도 달라졌다. 관계 캡션 27,594건과 쌍 26,178개는 같고, 한 타석에 캡션이 둘 붙은 두 건에서 고르는 캡션이 바뀌어 삼진이 16,644에서 16,642로, 주루 저지가 3,046에서 3,048이 되었다.

### 4.6 `x`에 기록 문장 대응을 더하면 좋을까

더하는 쪽을 권한다. 지금의 `x`는 캡션 대응뿐이라 기록 문장의 말이 비어 있다. 기록 문장에 1,000번 넘게 나온 표현 가운데 `x`가 빈 것이 영어 81개 중 21개, 스페인어 78개 중 32개다. 수비 위치와 꾸미는 말이 그렇다.

| 영어 | 기록 문장 빈도 | 스페인어 | 기록 문장 빈도 |
|---|---|---|---|
| first baseman | 290,462 | primero base | 288,984 |
| center fielder | 158,093 | jardinero central | 158,093 |
| left fielder | 142,137 | jardinero izquierdo | 142,137 |
| sharply | 50,986 | fuertemente | 50,986 |
| softly | 18,869 | suavemente | 18,869 |
| intentionally | 4,282 | base por bolas intencional | 4,282 |
| ground-rule | 3,034 | reglas de terreno | 3,034 |

두 언어의 기록 문장은 타석 번호로 1:1이고 빈도가 이렇게 딱 맞는다. 같은 타석에 함께 나온 표현을 `align_units.csv`와 같은 방식으로 세면 깨끗한 짝이 나올 것이다. 다만 동사는 1:1이 아니다. `grounds out`은 `batea rodado de out`이라서 영어 동사 하나가 스페인어 동사와 명사에 걸친다. 화면의 "두 언어 같이 보기"에서 수비 위치 카드에 짝이 뜨게 하는 정도는 반나절 일로 보인다.

## 5. 한 줄로 다시 만들기 (5단계)

```bash
uv sync --group analysis                               # 처음 한 번
uv run --group analysis python analysis/lex_build.py
```

단계와 걸린 시간(저장소에서 처음부터 돌렸을 때, 모두 520초).

| 단계 | 스크립트 | 시간 |
|---|---|---|
| extract | `lex_extract.py --step tables` | 78초 |
| pbp_es | `lex_extract.py --step pbp_es` | 14초 |
| units_en, units_es | `lex_units.py` | 127초, 152초 |
| net_en, net_es | `lex_network.py` (seqs, net) | 38초, 39초 |
| official | `lex_official.py` | 8초 |
| bilingual | `lex_bilingual.py` | 28초 |
| lexicon | `lex_lexicon.py` | 23초 |
| relations | `lex_relations.py` | 8초 |

확인한 것.

- 원본만 걸어 둔 빈 폴더에서 처음부터 돌린 결과가 저장소의 것과 같다. web 파일 3개와 표 130개의 내용이 같고, 다른 것은 걸린 시간이 적히는 집계 파일 32개뿐이다. 저장소에서 돌린 뒤에도 `web/`에는 git 변경이 없다.
- 그대로 다시 돌리면 전 단계를 건너뛰고 6초에 끝난다.
- 건너뛰는 조건은 지문이다. 단계마다 입력 파일의 목록(이름, 크기, 고친 시각)과 스크립트의 내용, 기준 날짜를 묶어 지문을 뜨고, 지문이 그대로이고 출력이 다 있으면 건너뛴다. 원본은 경기 폴더의 파일 9만 개를 훑는다(4초).
- 새 경기를 놓치지 않는지. 경기 폴더를 링크로 만든 임시 폴더에 경기 하나를 더했더니 extract부터 전 단계가 다시 도는 것으로 나왔고, 실제로 돌려서 새 경기의 83타석이 `plays`와 `pbp_es`에 들어간 것을 확인했다(18,068경기). 경기가 늘면 조각 16개를 모두 다시 만든다.
- 끊겼을 때. extract를 조각 8개가 끝난 53초에 끊고 다시 돌리니 남은 조각(`--chunks 8,9,...,15`)만 만들었다. 끝난 조각의 표시 파일이 이번 판을 시작한 시각보다 새것인지로 가린다.
- `--holdout-from 2026-08-01`. 네트워크 단계부터만 다시 돌았고(168초), `lexicon.json`과 `relations.js`의 `train_until`이 `2026-07-31`이 되었으며, 보고서에 직전 숫자와 달라진 숫자가 나란히 나왔다.
- `built`는 만든 날짜다. 다만 내용이 직전 파일과 같으면 직전 날짜를 그대로 둔다. 날짜 하나 때문에 사전 파일이 매일 달라지지 않게 하려는 것이다. 지시서의 "만든 날짜로 한다"와 조금 다르므로 적어 둔다.

테스트. `tests/test_lexicon_files.py`에 10개를 더해 61개가 통과한다. `web/`의 파일만 읽는다. 사전의 꼴, `co`와 `alt`와 `x`와 `forms`가 가리키는 표현이 실제로 있는지, 문장이 들어가지 않았는지, `lexicon.js`가 `lexicon.json`과 같은지, `relations.js`의 번호가 범위 안인지를 본다. 스페인어에 새 칸이 없는 옛 사전, 문장을 끼워 넣은 사전, 범위를 벗어난 번호를 넣었을 때 실패하는 것도 확인했다. `relations.js`의 선수 이름 15개가 `Jr.`로 끝나서, 이름 끝의 `Jr.`와 `Sr.`는 마침표로 보지 않게 했다.

맞대결 자료는 `data/tables/player_game.csv.gz`의 출전 명단을 쓴다. 이 파일은 `lex_build.py`가 만들지 않는다. 2026년 9월 17일까지의 정규시즌 경기만 들어 있어서, 기준 날짜 전 경기 가운데 정규시즌 116경기와 포스트시즌 298경기에는 명단이 없다(전부터 그랬다). 기준 날짜를 9월 17일 뒤로 옮기려면 `analysis/build_player_game.py`를 먼저 다시 돌려야 한다.

## 6. 6단계와 7단계

둘 다 물어본 뒤에 시작했다.

### 6.1 9월 18일 이후 경기 받기 (6단계)

`uv run mlbcorpus crawl --seasons 2026 --pbp es`로 받았다. 속도 제한은 그대로 두었다(초당 3요청, 동시 4경기).

| | |
|---|---|
| 받은 경기 | 175 (정규시즌 135, 와일드카드 9, 디비전시리즈 16, 챔피언십시리즈 10, 월드시리즈 5) |
| 요청 | 875개 모두 성공, 실패 0 |
| 크기와 시간 | 55.2MB, 4분 54초 |
| 받지 않은 것 | 정규시즌 1경기는 일정에 Cancelled로 나온다 |

시작하기 전에 말한 수는 정규시즌 136경기와 포스트시즌 최대 53경기였다. 지시서는 원본이 9월 19일까지라고 했는데 표에 있던 마지막 경기는 9월 17일이었다. 지금은 10월 28일(월드시리즈 5차전)이다.

받은 뒤 기준 날짜 2026-09-01 그대로 한 줄 빌드를 다시 돌렸다(493초). 자료가 이렇게 늘었다.

| | 전 | 지금 |
|---|---|---|
| 경기 | 18,067 | 18,242 |
| 타석 | 1,365,695 | 1,378,815 |
| 타석에 붙은 캡션 | 186,419 | 188,771 |
| 모델에 쓴 경기 | 17,842 | 17,842 |
| 점검용 경기 | 225 | 400 |
| 점검용 타석 | 17,180 | 30,300 |
| 점검용 캡션 | 2,959 | 5,311 |

늘어난 뒤의 점검 숫자. 왼쪽이 225경기, 오른쪽이 400경기다.

| 글 | 사전이 알아본 표현 | 표현을 전부 알아본 문장 | 한국어 뜻까지 달린 표현 |
|---|---|---|---|
| 영어 캡션 설명 | 98.4% → 98.3% | 90.1% → 89.8% | 96.0% → 95.8% |
| 영어 캡션 제목 | 98.9% → 98.7% | 97.8% → 97.4% | |
| 영어 기록 문장 | 100% → 100% | 99.99% → 99.99% | 99.3% → 99.3% |
| 스페인어 캡션 설명 | 98.2% → 97.8% | 90.5% → 88.3% | 93.4% → 92.3% |
| 스페인어 캡션 제목 | 98.1% → 97.8% | 96.7% → 96.1% | |
| 스페인어 기록 문장 | 100% → 100% | 100% → 99.99% | 73.1% → 73.1% |

- 포스트시즌이 들어오면서 캡션 쪽이 조금씩 내려갔다. 가장 큰 것은 스페인어 캡션 설명의 문장 비율로 2.2%포인트다. 기록 문장은 두 언어 모두 그대로다.
- 영어 캡션 설명에서 그전까지 한 번도 나온 적 없는 표현은 0.21%에서 0.27%가 되었다.
- 배울 순서의 곡선(빈도순으로 N개를 익혔을 때 덮는 비율)은 50개 66.7%에서 66.0%, 100개 77.6%에서 77.1%, 400개 93.5%에서 93.2%, 800개 97.8%에서 97.5%다.

사전은 그대로일 것이라는 예상은 처음에는 맞지 않았다. 기준 날짜를 그대로 두었는데도 `lexicon.json`에서 영어 10개, 스페인어 9개 표현의 `ev`, `co`, `alt`가 달라졌고 `relations.js`도 달라졌다. 까닭은 표의 줄 순서였다.

- 조각은 경기 목록을 번호순으로 나눈 것이라, 경기가 늘면 같은 경기가 다른 조각으로 옮겨 가고 조각을 이어 붙인 표의 줄 순서가 달라진다.
- 옛 경기 18,067개의 줄은 타석, 캡션, 스페인어 기록 문장 표 모두에서 내용이 같았고 순서만 달랐다. 문장의 단위도 영어 172,668문장, 스페인어 182,469문장이 모두 같았다.
- 줄 순서는 동률을 가르는 데 쓰이고 있었다. 빈도가 같은 사건 가운데 어느 것을 먼저 적는가, 점수가 같은 이웃 가운데 어느 것까지 담는가, 한 타석에 캡션이 둘일 때 어느 것을 쓰는가.

`lexlib.py`가 표를 읽을 때 경기 번호순으로 맞추게 고쳤다(`load_chunks`). 한 경기 안의 줄 순서는 그대로 둔다. 그 뒤 두 가지를 확인했다.

- 9월 17일까지의 경기만 있는 임시 폴더에서 처음부터 만든 것과, 175경기를 더 받은 저장소에서 만든 것을 견줬다. `lexicon.json`, `lexicon.js`, `relations.js`가 글자 그대로 같고, 모델에서 나오는 표 23개(네트워크, 묶음, 대응, 관계)도 같다. `seqs_en.pkl`과 `seqs_es.pkl`은 내용이 같다. 다른 것은 점검 파일(`lexicon_eval.json`)뿐이다. 이제는 지시서가 말한 대로 사전은 그대로이고 점검에 쓰는 경기만 늘어난다.
- 그 임시 폴더의 점검 숫자는 6단계 전의 것과 같다. 줄 순서를 고친 것이 점검 숫자를 건드리지 않았다는 뜻이다.

대신 사전이 5단계에서 커밋한 것과 한 번 달라졌다. 달라진 것은 모두 동률의 순서다(4.5절). 기준 날짜를 옮길지는 7절에 적었다.

### 6.2 페이지를 실제 API에 붙여 점검 (7단계)

`tools/check_web_live.py`를 만들었다. `web/`을 임시 포트로 띄우고 Playwright로 설치된 Chrome(157.0.8103.79)을 연다. 브라우저는 새로 받지 않았다. 파이썬 패키지 `playwright`는 dependency group `web`에 넣었다(1.65.2가 깔린다). 화면 하나를 볼 때마다 새 컨텍스트를 연다. 기대하는 타석 수는 페이지가 받은 `feed/live` 응답을 가로채서 세므로 API를 따로 부르지 않는다.

```bash
uv run --group web python tools/check_web_live.py
```

점검 18개가 모두 통과했다(31초). 사전을 다시 만든 뒤에도 돌렸고 결과는 같다.

| 화면 | 본 것 | 결과 |
|---|---|---|
| 10월 28일, 영어 읽기 | `.half` 18, `.pa` 70 (API의 타석 수 70), `#ghead .line a` 18 | 통과 |
| 10월 28일, 스페인어 읽기 | `.pa .empty` 0 | 통과 |
| 읽기에서 표현 누르기 | 영어 `called out`, 스페인어 `se poncha`. 문장 바로 아래 `.gls`에 `.ge`가 생기고 `#card h2`가 `call out`, `poncharse`로 채워진다 | 통과 |
| 10월 28일, 영어 문제 | `.q` 10, `.pool` 2 | 통과 |
| 10월 28일, 영어 기사 | `.recap p.sent` 34 | 통과 |
| 맞대결 (선수 660271) | `#ego .me`에 Shohei Ohtani. `.side li .u`를 누르면 `#relsent .rrow` 3개 | 통과 |
| 9월 17일 (경기 823334), 읽기 | 반 이닝 17, 타석 81. 스페인어 빈 문장 0. 표현 누르기 | 통과 |
| 9월 16일 연장 13회 (경기 823655), 읽기 | 반 이닝 26, 타석 99. 스페인어 빈 문장 0. 표현 누르기 | 통과 |
| 모든 화면 | console error와 page error 0건 | 통과 |

지시서에 없는 점검을 하나 더했다. 스페인어 읽기 화면에서 `alt`와 `fo`가 있는 표현을 눌러 이번에 채운 칸이 화면에 닿는지 보는 것이다. `se poncha`를 누르면 카드의 "말의 자리"에 세로축의 말 6개(poncha, abanicando, registrar, completar, terminar, concretar)가 그려지고 "캡션에 113번, 기록 문장에 304,679번 나왔습니다"가 적힌다. 묶음 꼬리표는 "수비"다. 읽기 화면의 `primera base`는 한 표현으로 밑줄이 붙는다.

실패한 것이 없어서 고칠 것도 없었다. 화면 코드는 건드리지 않았다. 화면에서 눈에 띈 것은 7절의 "화면에서 고쳐야 할 것"에 적었다.

## 7. 사용자가 정해야 할 것

기준 날짜.

- 지금은 2026-09-01이고 점검용 경기는 400개다(9월 1일부터 10월 28일까지). 그대로 두면 사전은 8월 31일까지의 글로 만든 것이고, 포스트시즌 글은 점검에만 쓰인다.
- 사전을 더 많은 경기로 만들고 싶으면 `--holdout-from`을 뒤로 옮긴다. 예를 들어 `--holdout-from 2026-09-29`면 정규시즌 전체로 사전을 만들고 포스트시즌 40경기로 점검한다. 옮기면 영어 커뮤니티도 다시 뽑히므로 `g`가 또 바뀐다(8월 1일로 옮겨 봤을 때 영어 표현이 1,052개에서 1,045개, 커뮤니티가 11개에서 13개였다).
- 9월 17일 뒤로 옮기려면 맞대결의 출전 명단(`data/tables/player_game.csv.gz`)을 먼저 다시 만들어야 한다. 지금 명단은 9월 17일까지이고 포스트시즌은 원래 들어 있지 않다.

한국어 뜻.

- 뜻이 없는 표현은 영어 467개, 스페인어 618개다. 스페인어 목록 100개는 부록에 있다. 수비 위치 일곱과 `elevadito`, `fuertemente`, `línea fuerte`, `territorio de foul`, `foul tip`의 열두 개만 달아도 스페인어 기록 문장의 뜻 달린 비율이 73%에서 97%쯤으로 오른다.
- `cabo`(`a cabo a 2da`)와 `infield fly`는 스페인어판 틀의 흠에서 나온 말이라 뜻을 달지 `DROP`에 넣을지 정해야 한다.

`DROP`에 넣을지 볼 것. 보정의 내용은 바꾸지 않았다.

- 스페인어: 이름이 벗겨지지 않은 `nate|N`(기록 문장 759번), `josh|N`(499번), `andy|N`(38번), `mike|N`(33번). 앞의 둘은 전부터 사전에 있었고 뒤의 둘은 기록 문장 때문에 새로 들어왔다.
- 스페인어: 캡션 칸에 남은 영어 낱말 12개(`fly`, `single`, `play`, `double`, `catch`, `rbi`, `diving`, `sliding`, `run`, `groundout` 등).
- 영어: `nate|N`, `josh|N`.

화면에서 고쳐야 할 것. `web/index.html`, `app.css`, `app.js`는 고치지 않았다.

- `app.js` 681행. 스페인어 카드에 `alt`가 없으면 "바꿔 쓸 말은 스페인어 기록 문장 분석을 마치면 채워집니다"라고 나온다. 이제 `alt`가 없는 스페인어 표현 766개는 원래 없는 것이니 이 문구를 지워야 한다.
- 카드의 제목(`#card h2`)이 `u.u`를 쓴다. 묶인 스페인어 표현은 기본형을 이은 이름이라 `primero base`, `tercero base`로 나온다. `fm[0]`(`primera base`)을 쓰는 편이 낫다. `parte alto`는 전부터 이랬다.
- `web/README.md`의 "알려진 한계" 두 줄이 낡았다. "한국어 뜻이 아직 없는 표현이 영어 467개, 스페인어 581개"는 스페인어 618개가 되었고, "스페인어 표현에는 묶음과 바꿔 쓸 말이 아직 없어서"는 이제 사실이 아니다. 다시 만드는 법만 고치라고 해서 그대로 두었다.

`docs/04-lexnet.md`에서 고쳐야 할 숫자. 7절만 고쳤다.

- 3.2절: 묶음 크기, 표현 수, NMI (2.3절의 표)
- 3.5절: 스페인어 캡션의 숫자가 조금 달라졌다. `bilingual.json`의 `mwe_es` 41에서 42, 30번 넘게 나온 스페인어 표현 1,060에서 1,065, 목적어 명사의 유효 가짓수(스페인어) 55.70에서 55.85. 머리 동사 쪽은 0.03 안쪽이다
- 4.1절: 스페인어 표현 1,007개에서 1,045개, 뜻 426개에서 427개, 파일 크기
- 4.2절: 표에 스페인어 기록 문장 줄, 스페인어 캡션 설명의 뜻 달린 비율 94.2%에서 93.4%
- 4.4절: "스페인어는 바꿔 쓸 말이 아직 없어서 가로축만 나온다"
- 5절과 6절: 스페인어 기록 문장을 아직 넣지 않았다는 대목
- 그림(`docs/figs/lexnet/`)은 다시 그리지 않았다. 그림 3은 옛 커뮤니티로 그린 것이다. `lex_build.py --figs`로 다시 그린다

방법에서 내가 정한 것. 바꾸려면 값 하나씩이다.

- 스페인어 묶음을 글 종류별로 따로 세는 것 (`lex_network.MWE_GROUPS`)
- 스페인어 명사의 `alt`에 건 조건 (`lex_lexicon.OBJ_MIN_COS`, `OBJ_MIN_N`)
- 작은 커뮤니티를 `etc`로 두는 크기 (`lex_lexicon.GROUP_MIN_SIZE`)
- `lex_bilingual.py`를 전과 같은 계산으로 둔 것

그 밖.

- `data/tables/lex.base-20261120/`(옛 기준 표, 245MB)은 필요 없어지면 지워도 된다. 지우지 않고 두었다.
- 저장소에 `CLAUDE.md` 초안을 만들어 두었고 커밋하지 않았다.

## 8. 커밋

| 단계 | 해시 | 메시지 |
|---|---|---|
| 1 | `5d2c0bc` | pyproject: 분석용 dependency group analysis 추가, 버전 고정 |
| 1 | `19df011` | analysis: 노드 순서를 고정해 커뮤니티가 실행마다 같게 나오게 함 |
| 2 | `270945a` | analysis: 스페인어 기록 문장 표 추가 (lex_extract --step pbp_es) |
| 3 | `9f99024` | analysis: 스페인어 기록 문장의 품사 보정 규칙 추가 |
| 3 | `17763c3` | analysis: lex_network.py에 --lang 추가, 스페인어 보정을 lexlib으로 옮김 |
| 3 | `c1e58f7` | analysis: 두 언어의 기록 문장 비교(official_compare.json) 추가 |
| 4 | `df60c15` | analysis: 사전의 스페인어 표현에 기록 문장 빈도, 묶음, 바꿔 쓸 말을 채움 |
| 5 | `1d7e0dd` | analysis: 기준 날짜를 한 곳(LEX_HOLDOUT_FROM)에서 받고 train_until과 built가 거기서 나오게 함 |
| 5 | `d944ad1` | analysis: 사전과 맞대결 자료를 한 줄로 다시 만드는 lex_build.py 추가 |
| 5 | `578ae32` | tests: 사전 파일(lexicon.json, lexicon.js, relations.js)의 꼴을 지키는 테스트 추가 |
| 5 | `1d798a5` | docs: 다시 만드는 법을 lex_build.py에 맞춤 (04-lexnet 7절, web/README) |
| 7 | `830c230` | pyproject: 페이지 점검용 dependency group web 추가 (playwright) |
| 7 | `2aecbda` | tools: 페이지를 실제 API에 붙여 점검하는 check_web_live.py 추가 |
| 7 | `85abd43` | docs: 04-lexnet 7절에 페이지 점검 도구 추가 |
| 6 | `aad9d88` | analysis: 표를 경기 번호순으로 읽어 경기가 늘어도 사전이 그대로이게 함 |
| 6 | `29ac8e8` | docs: 04-lexnet 7절에 줄 순서 고정을 적음 |

push는 하지 않았다. 커밋 메시지에 Co-Authored-By 같은 줄은 넣지 않았다. 이 보고서와 지시서는 마지막에 `docs: CC 작업 지시와 보고`로 넣는다.

지금의 결과 파일(sha256 앞 16자, `.gz`는 풀어서). 6단계까지 끝난 뒤의 것이다.

| 파일 | 해시 |
|---|---|
| `web/lexicon.json` | `51e8ff711a93677b` |
| `web/lexicon.js` | `0f055c3b32f330c0` |
| `web/relations.js` | `e1acbb0e363c779f` |
| `data/tables/lex/nodes_en.csv` | `af57bbd652fa9a37` |
| `data/tables/lex/net_en.json` | `e90a5936466ec41e` |
| `data/tables/lex/nodes_es.csv` | `bbd3f750e4404bb9` |
| `data/tables/lex/net_es.json` | `1d2cb278ca7b2163` |
| `data/tables/lex/bilingual.json` | `380722cdcfbdf511` |
| `data/tables/lex/lexicon_eval.json` | `a12fbad0aefd4b16` |
| `data/tables/lex/rel_eval.json` | `852bff34df4027ab` |
| `data/tables/lex/official_compare.json` | `d4ba2c2b66f8b042` |

사전 파일의 해시가 지나온 길은 이렇다. `web/lexicon.json`은 옛 기준 `b3e0cbf266ec2f3c`, 1단계 뒤 `b3c98043dd0ea10f`, 4단계 뒤 `9b91243492747708`, 6단계 뒤 `51e8ff711a93677b`다. `web/relations.js`는 5단계까지 옛 기준과 같은 `1b1afc1cd8da0077`였고 6단계 뒤 `e1acbb0e363c779f`다.

## 부록: 한국어 뜻이 없는 스페인어 표현 100개

빈도순(캡션 빈도와 기록 문장 빈도의 합)이다. 뜻은 달지 않았다. "새"는 이번에 사전에 새로 들어온 표현이다.

| | 표현 | 글에 나오는 꼴 | 캡션 | 기록 문장 | 묶음 | 주로 쓰이는 사건 | |
|---|---|---|---|---|---|---|---|
| 1 | primero base\|N | primera base | 2,130 | 288,984 | field | field_out | 새 |
| 2 | jardinero central\|M | jardinero central | 47 | 158,093 | off | field_out | 새 |
| 3 | jardinero derecho\|M | jardinero derecho | 48 | 143,901 | off | field_out | 새 |
| 4 | jardinero izquierdo\|M | jardinero izquierdo | 61 | 142,137 | etc | field_out | 새 |
| 5 | segundo base\|N | segunda base | 2,603 | 131,219 | run | single | 새 |
| 6 | campo corto\|M | campo corto | 389 | 131,649 | pitch | field_out | 새 |
| 7 | tercero base\|N | tercera base | 1,262 | 98,802 | run | field_out | 새 |
| 8 | elevadito\|N | elevadito | 124 | 64,411 | pitch | field_out |  |
| 9 | fuertemente\|M | fuertemente | 2 | 50,986 | off | field_out | 새 |
| 10 | línea fuerte\|M | línea fuerte | 87 | 44,932 | field | field_out | 새 |
| 11 | territorio de foul\|N | territorio de foul | 292 | 25,261 | field | field_out | 새 |
| 12 | cabo\|N | cabo | 0 | 25,020 | off | force_out | 새 |
| 13 | foul tip\|N | foul tip | 223 | 20,231 | pitch | strikeout |  |
| 14 | suavemente\|M | suavemente | 5 | 18,869 | off | field_out | 새 |
| 15 | reto\|N | reto | 245 | 8,881 | run | single |  |
| 16 | infield fly\|N | infield fly | 1 | 8,171 | off | field_out | 새 |
| 17 | error en tiro\|N | error en tiro | 393 | 7,183 | run | single | 새 |
| 18 | suave\|M | suave | 86 | 5,884 | field | field_out |  |
| 19 | fildeado\|M | fildeado | 3 | 5,487 | off | force_out | 새 |
| 20 | error en fildeo\|N | error en fildeo | 108 | 5,224 | etc | field_error | 새 |
| 21 | cambiar\|V | cambia | 209 | 4,739 | run | single |  |
| 22 | sustentado\|M | sustentado | 0 | 4,538 | off | single | 새 |
| 23 | negado\|M | negado | 0 | 4,447 | off | strikeout | 새 |
| 24 | base por bolas intencional\|M | base por bolas intencional | 1 | 4,282 | off | intent_walk | 새 |
| 25 | toque de sacrificio\|N | toque de sacrificio | 241 | 3,824 | bat | sac_bunt |  |
| 26 | reglas de terreno\|N | reglas de terreno | 92 | 3,034 | bat | double | 새 |
| 27 | llamado\|M | llamada | 214 | 2,249 | run | single |  |
| 28 | asistencia\|N | asistencia | 215 | 1,626 | pitch | double_play |  |
| 29 | jardinero derecho\|N | jardinero derecho | 0 | 1,672 | off | single | 새 |
| 30 | interferencia\|N | interferencia | 162 | 1,072 | run | catcher_interf |  |
| 31 | umpire\|N | umpire | 44 | 791 | run | home_run |  |
| 32 | nate\|N | nate | 69 | 759 | bat | home_run |  |
| 33 | completado\|M | completada | 2 | 786 | off | home_run | 새 |
| 34 | sorprender\|V | sorprende | 183 | 524 | run | pickoff_1b |  |
| 35 | batazo dejado\|M | batazo dejado | 0 | 669 | off | field_error | 새 |
| 36 | josh\|N | josh | 52 | 499 | bat | single |  |
| 37 | pisar\|V | pisa | 512 | 0 | field | sac_fly |  |
| 38 | perder\|V | pierde | 223 | 229 | field | single |  |
| 39 | bateador\|N | bateador | 227 | 224 | pitch | strikeout |  |
| 40 | sorprendido fuera\|M | sorprendido fuera | 0 | 403 | off | pickoff_caught_stealing_2b | 새 |
| 41 | pasbol\|N | pasbol | 159 | 220 | etc | strikeout |  |
| 42 | girar\|V | gira | 361 | 0 | field | field_out |  |
| 43 | sacrificarse\|V | se sacrifica | 18 | 323 | off | sac_bunt | 새 |
| 44 | limpiar\|V | limpia | 308 | 0 | bat | double |  |
| 45 | golpeado\|M | golpeado | 225 | 75 | run | hit_by_pitch |  |
| 46 | parque\|N | parque | 128 | 159 | bat | home_run |  |
| 47 | vencer\|V | vence | 286 | 0 | field | single |  |
| 48 | barrer\|V | barre | 270 | 0 | bat | double |  |
| 49 | embasar\|V | embasa | 228 | 36 | pitch | single |  |
| 50 | terreno de foul\|N | terreno de foul | 264 | 0 | field | field_out |  |
| 51 | día\|N | día | 262 | 0 | pitch | home_run |  |
| 52 | varado\|M | varados | 262 | 0 | pitch | strikeout |  |
| 53 | mano\|N | mano | 261 | 0 | field | field_out |  |
| 54 | banda contrario\|M | banda contraria | 260 | 0 | bat | home_run |  |
| 55 | fantástico\|M | fantástica | 258 | 0 | field | field_out |  |
| 56 | recoger\|V | recoge | 254 | 0 | field | field_out |  |
| 57 | guante\|M | guante | 252 | 0 | field | field_out |  |
| 58 | leñazo\|N | leñazo | 252 | 0 | bat | home_run |  |
| 59 | remontado\|M | remontada | 251 | 0 | pitch | field_out |  |
| 60 | preservar\|V | preservar | 247 | 0 | pitch | field_out |  |
| 61 | cartón\|N | cartones | 245 | 0 | bat | home_run |  |
| 62 | salvo\|N | salvo | 245 | 0 | run | single |  |
| 63 | emergente\|M | emergente | 243 | 0 | bat | home_run |  |
| 64 | hueco\|N | hueco | 243 | 0 | bat | single |  |
| 65 | rolo\|M | rola | 241 | 0 | pitch | field_out |  |
| 66 | equipo\|N | equipo | 240 | 0 | pitch | home_run |  |
| 67 | ruedar\|V | rueda | 240 | 0 | etc | force_out |  |
| 68 | alto\|M | alto | 232 | 0 | field | home_run |  |
| 69 | pleno\|M | plena | 232 | 0 | field | field_out |  |
| 70 | puerta\|N | puerta | 231 | 0 | pitch | field_out |  |
| 71 | parado\|M | parado | 230 | 0 | pitch | strikeout |  |
| 72 | llamada\|N | llamada | 229 | 0 | run | single |  |
| 73 | tempranero\|M | tempranera | 229 | 0 | bat | home_run |  |
| 74 | envíar\|V | envía | 228 | 0 | bat | home_run |  |
| 75 | hombro\|N | hombro | 227 | 0 | field | field_out |  |
| 76 | reloj\|N | reloj | 225 | 0 | etc | strikeout |  |
| 77 | hábil\|M | hábil | 218 | 0 | field | field_out |  |
| 78 | revertido\|M | revertida | 216 | 0 | run | single |  |
| 79 | difícil\|M | difícil | 215 | 0 | field | field_out |  |
| 80 | montículo\|N | montículo | 215 | 0 | field | field_out |  |
| 81 | decidir\|V | decide | 212 | 0 | pitch | home_run |  |
| 82 | intermedia\|N | intermedia | 212 | 0 | run | single |  |
| 83 | lista\|N | lista | 211 | 0 | etc | home_run |  |
| 84 | rebotar\|V | rebota | 211 | 0 | bat | double |  |
| 85 | lineazo\|N | lineazo | 210 | 0 | field | field_out |  |
| 86 | eliminar\|V | elimina | 209 | 0 | run | strikeout |  |
| 87 | infield\|N | infield | 209 | 0 | bat | single |  |
| 88 | defensivo\|M | defensiva | 197 | 10 | field | field_out |  |
| 89 | curva\|N | curva | 206 | 0 | pitch | strikeout |  |
| 90 | arrebatar\|V | arrebatar | 205 | 0 | field | field_out |  |
| 91 | marca\|N | marca | 205 | 0 | pitch | strikeout |  |
| 92 | revisar\|V | revisar | 204 | 0 | run | single |  |
| 93 | territorio foul\|M | territorio foul | 203 | 0 | field | field_out | 새 |
| 94 | confirmado\|M | confirmada | 201 | 0 | run | single |  |
| 95 | segunda\|N | segunda | 200 | 0 | field | force_out |  |
| 96 | árbitro\|N | árbitros | 197 | 0 | run | single |  |
| 97 | almohadilla\|N | almohadilla | 196 | 0 | field | field_out |  |
| 98 | pitcheo descontrolado\|M | pitcheo descontrolado | 196 | 0 | run | walk |  |
| 99 | irse\|V | se va | 195 | 0 | bat | home_run |  |
| 100 | lujo\|N | lujo | 194 | 0 | field | field_out |  |
