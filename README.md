# mlbcorpus / Play-by-Word

홍익대학교 문과대학 불어불문학과 〈언어의미와정보〉 2026-2 팀 프로젝트(김지훈 · 이은서 · 이혜지 · 지수연) 저장소입니다. MLB Stats API에서 수집한 **18,242경기(2019~2026년, 1,378,815타석)**의 공식 기록, 영어·스페인어 하이라이트 캡션, MLB.com 리캡 기사를 구조적 경기 기록(Statcast, 승리확률 WPA)과 정렬해 분석하고, 그 결과를 바탕으로 인터랙티브 야구 영어·스페인어 학습 웹앱(**Play-by-Word**)과 전략 제언 보고서를 제작했습니다.

## 바로 열어 보기

- **Play-by-Word (듀오링고형 인터랙티브 야구 언어 학습 웹앱)**: https://thankful-water-09d84501e.4.azurestaticapps.net
- **최종 연구·전략 보고서 제1편 (MLB 사무국 제언, 28쪽 PDF)**: [reports/01_MLB_Global_Language_Strategy_myeongjo.pdf](reports/01_MLB_Global_Language_Strategy_myeongjo.pdf)
- **최종 연구·전략 보고서 제2편 (KBO 사무국 · 티빙 제언, 21쪽 PDF)**: [reports/02_KBO_Open_Language_Pipeline_Proposal_myeongjo.pdf](reports/02_KBO_Open_Language_Pipeline_Proposal_myeongjo.pdf)
- **캡션 표현 공출현 네트워크 (995노드, 인터랙티브 HTML)**: https://jihoon42.github.io/mlbcorpus/talk-1130/09_network_interactive.html
- **12월 14일 기말 발표 슬라이드**: [docs/talk-1214/slides.pdf](docs/talk-1214/slides.pdf)

> **저작권 및 원문 비저장 원칙**: MLB 경기 문장 원문(기록, 캡션, 리캡)은 저장소와 앱 번들에 저장하지 않습니다. Play-by-Word는 570KB 통계적 표현 사전만 포함하며, 실제 경기 문장은 사용자가 경기를 열 때마다 브라우저가 MLB Stats API에서 직접 실시간 조회해 표시합니다.

## 프로젝트 문서 및 산출물 지도

9월 설계부터 12월 최종 보고서·앱 배포까지의 작업 기록과 문서는 아래와 같습니다.

- [reports/](reports/) : 최종 데이터 사이언스 연구 및 전략 제언서 1·2편(Markdown 원고, 나눔명조 출판 PDF, 300 DPI 도표 15종, 재현 스크립트)
- [docs/00-team-guide.md](docs/00-team-guide.md) : 팀원 안내(프로젝트 개요, Colab 노트북 안내, 저장소 이용 원칙)
- [docs/01-statsapi-findings.md](docs/01-statsapi-findings.md) : MLB Stats API 실측 조사(엔드포인트, 응답 구조, 시즌별 커버리지)
- [docs/02-schema.md](docs/02-schema.md) : 원본 캐시 레이아웃과 정규화 테이블 스키마 설계
- [docs/03-progress.md](docs/03-progress.md) : MLB.com 리캡 헤드라인 예측 모델(LightGBM·로지스틱 회귀), 서사 프리미엄, 구단 담당 기자 편향 분석 정리
- [docs/04-lexnet.md](docs/04-lexnet.md) : 영어·스페인어 이중 레이어 어휘 네트워크, Statcast 물리 뉘앙스, 통시적 다양성 및 사전 검증 정리
- [docs/dissect/824464.md](docs/dissect/824464.md) : 초기 1경기(LAD@CIN 2026-09-17) 세 레지스터 타석 정렬 요약표(원문 비저장 원칙에 따라 구조·통계 요약본 수록, 로컬 전문 재생성 지원)
- [docs/talk-1130/](docs/talk-1130/) : 11월 30일 발표용 네트워크 분석 그림 01~08, 인터랙티브 네트워크 HTML, 그림 해설(`notes.md`)
- [notebooks/mlb_playground.ipynb](notebooks/mlb_playground.ipynb) : 설치 없이 경기 하나를 API에서 직접 받아 표·기사·그래프와 기본 NLP 분석을 실습하는 독립 실행형 Colab 노트북

## 요구 사항 및 설치

- Python 환경: [uv](https://docs.astral.sh/uv/) (Python 3.12 자동 관리)
- 프론트엔드(`app/`): Node.js 20+
- 네트워크: `statsapi.mlb.com` (인증·API 키 불필요)

```bash
uv sync                     # 수집기 및 기본 의존성 설치
uv run pytest -q            # 네트워크 없이 실행되는 단위 테스트 (61개)
uv sync --group analysis    # 분석용 패키지(spaCy·LightGBM·NetworkX 등) 설치
```

## 데이터 수집 및 분석 파이프라인 사용법

```bash
# 1. 연결·형식 확인: 경기 하나를 받아 요약 출력 (2026-09-17 LAD@CIN)
uv run mlbcorpus sample --pk 824464

# 2. 코드표 저장 (eventTypes, pitchTypes, gameTypes 등)
uv run mlbcorpus meta

# 3. 본 수집 (2019~2026 정규시즌·포스트시즌 18,242경기, 영어·스페인어 content)
#    중단 뒤 재실행해도 manifest.sqlite 기준으로 이어서 수집한다.
uv run mlbcorpus crawl
uv run mlbcorpus crawl --seasons 2025 --game-types R --limit 50
uv run mlbcorpus crawl --rps 2 --concurrency 2

# 4. 수집 현황 확인
uv run mlbcorpus status

# 5. 로컬 1경기 정렬 보고서 생성 (원문 포함 로컬 출력)
uv run mlbcorpus dissect --pk 824464 --out /tmp/824464.md

# 6. 어휘 네트워크·사전·맞대결 자료 일괄 재생성
uv run --group analysis python analysis/lex_build.py
```

경기당 요청 4개(`feed/live`, `content` EN/ES, `winProbability`), 초당 3요청 기본값으로 8개 시즌 18,242경기 전체 수집에는 약 6~7시간이 소요되며 원본 gzip 용량은 약 5.3 GB입니다.

## 웹앱 로컬 실행 (`app/`)

```bash
cd app
npm install
npm run dev      # 로컬 개발 서버 실행
npm run build    # 정적 배포 번들 생성
```

## 저장소 구조

```text
src/mlbcorpus/        MLB Stats API 수집기, SQLite 매니페스트, 1경기 정렬기(dissect)
analysis/             헤드라인 ML 모델(run_model.py), 어휘 네트워크·사전(lex_*.py), KBO 자막 파일럿(lex_kbo.py)
web/                  초기 정적 프로토타입 및 검증된 통계 표현 사전(lexicon.json, lexicon.js, relations.js)
app/                  Play-by-Word v2 듀오링고형 인터랙티브 React 학습 웹앱 (Azure Static Web Apps 배포)
reports/              최종 데이터 사이언스 연구·전략 제언서 1·2편(Markdown, PDF, 300 DPI 도표, 조판 스크립트)
docs/                 단계별 설계·진행 정리, 1경기 요약, 발표 자료 및 작업 보고
notebooks/            Colab 실습 노트북 및 오프라인 실행 검증 스크립트
tests/                respx 모의 응답 및 사전 무결성(원문 비포함) 단위 테스트
data/                 (.gitignore 제외) 원본 JSON.gz 및 가공 테이블 (로컬에서 crawl/analysis로 재생성)
```

## Colab 노트북

`notebooks/mlb_playground.ipynb`는 `notebooks/build_playground.py`가 생성합니다. 셀 내용을 고칠 때는 스크립트를 수정한 뒤 다시 생성합니다.

```bash
uv run --group notebooks python notebooks/build_playground.py
uv run --group notebooks python notebooks/test_playground_offline.py
```

## 저장소 운영 원칙

- 브랜치는 `main` 하나를 유지하며, 커밋 메시지는 영역을 앞에 붙인 한 줄 요약으로 작성합니다(예: `crawl:`, `analysis:`, `app:`, `docs:`, `reports:`).
- `data/`, `.venv/`, `node_modules/`, `.env` 등 원본 데이터와 로컬 산출물은 `.gitignore`로 제외합니다.
- 커밋 전 `uv run pytest -q`로 수집기·사전 무결성 테스트 통과를 확인합니다.

## 데이터 이용 고지

MLB Stats API 응답에는 `"Use of any content on this page acknowledges agreement to the terms posted here http://gdx.mlb.com/components/copyright.txt"` 고지가 포함되어 있습니다. 본 저장소는 수업용 비상업 연구·교육 목적으로만 사용하며, 원본 덤프와 문장 원문은 저장소에 올리지 않습니다.

엔드포인트와 파라미터는 [toddrob99/MLB-StatsAPI](https://github.com/toddrob99/MLB-StatsAPI)의 `statsapi/endpoints.py`를 참고 문서로 활용했으며, 외부 래퍼 라이브러리에 의존하지 않고 `httpx` 기반으로 직접 구현했습니다.
