# Hermeneia

Hermeneia는 긴 문학 텍스트와 PDF/TXT 문서를 한국어로 번역·개정하기 위한 로컬 번역 작업 시스템입니다.

이 프로젝트에는 두 가지 층이 있습니다.

1. `translation_agent/`
   - 터미널에서 명령을 내려 장편 텍스트를 chunk 단위로 번역/개정하는 CLI 번역 에이전트입니다.
   - 기본 backend는 로컬 Hermes CLI입니다.
   - Codex CLI backend도 호환용으로 지원합니다.

2. `app/`
   - 텍스트형 PDF를 업로드해 간단히 번역 PDF/TXT를 생성하는 FastAPI 데모입니다.
   - 장편 문학 번역의 주력 경로는 `translation_agent/`입니다.

## 핵심 원칙

- 웹 UI가 없어도 터미널에서 `./translate` 명령만으로 번역 작업을 수행할 수 있습니다.
- Hermes 본체와 인증정보는 이 repo에 복사하지 않습니다.
- Hermes 설정, 세션, OAuth 토큰은 로컬의 `~/.hermes/`에 유지됩니다.
- 작업 산출물은 `translation_work/`에 생성되며 git ignore 대상입니다.
- repo 예시는 Project Gutenberg 같은 퍼블릭 도메인 텍스트만 사용합니다.
- 저작권 있는 원문/번역 chunk, API key, OAuth token, client secret은 커밋하지 않습니다.

## 프로젝트 구조

```text
Hermeneia/
├── translate                         # 루트 CLI 명령
├── translation_agent/
│   ├── README.md
│   ├── config.example.json
│   ├── scripts/
│   │   ├── agent_backend.py          # Hermes/Codex adapter
│   │   ├── doctor.py                 # backend 준비 상태 확인
│   │   ├── create_translation_project.py
│   │   ├── create_revision_project.py
│   │   ├── chunk_text.py
│   │   ├── extract_and_chunk_pdf.py
│   │   ├── run_translation.py        # source-only 번역 실행
│   │   ├── run_revision.py           # 기존 번역 개정 실행
│   │   ├── run_codex_translation.py  # Codex 호환 wrapper
│   │   ├── run_codex_revision.py     # Codex 호환 wrapper
│   │   ├── audit_translation.py
│   │   └── assemble_translation.py
│   └── templates/
│       ├── public_domain_literary_style_bible.md
│       ├── literary_translation_prompt_template.txt
│       └── literary_revision_prompt_template.txt
├── app/                              # FastAPI PDF 번역 데모
├── examples/public_domain/           # 퍼블릭 도메인 예시 텍스트
├── generated/                        # FastAPI 데모 산출물, git ignore
├── translation_work/                 # 장편 번역 작업 산출물, git ignore
├── requirements.txt
└── README.md
```

## 설치

```bash
cd ~/Desktop/pdftranslator
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Hermes backend를 쓰려면 로컬에 Hermes CLI가 설치·인증되어 있어야 합니다.

```bash
hermes doctor
```

Codex backend를 쓰려면 Codex CLI가 설치·인증되어 있어야 합니다.

```bash
codex --version
```

## 빠른 시작: CLI 번역 에이전트

### 1. backend 준비 상태 확인

```bash
cd ~/Desktop/pdftranslator
./translate doctor --backend hermes
```

전체 backend 확인:

```bash
./translate doctor --backend all
```

### 2. bundled Gutenberg 예시 프로젝트 생성

예시는 Robert Burton의 Project Gutenberg 10800, The Anatomy of Melancholy입니다.

```bash
./translate demo-create
```

생성 위치:

```text
translation_work/gutenberg_10800_demo/
```

### 3. dry-run으로 prompt/log/progress 생성 확인

```bash
./translate run --only 1 --dry-run
```

### 4. chunk 1개 실제 번역

```bash
./translate run --only 1 --backend hermes --model gpt-5.5 --skip-existing
```

Hermes가 파일 쓰기 승인 prompt에서 멈추는 환경이라면, 신뢰하는 로컬 workdir에서만 `--yolo`를 붙일 수 있습니다.

```bash
./translate run --only 1 --backend hermes --model gpt-5.5 --skip-existing --yolo
```

### 5. 범위 번역

```bash
./translate run --start 1 --end 20 --backend hermes --model gpt-5.5 --skip-existing
```

### 6. audit

```bash
./translate audit
```

### 7. 최종 TXT 조립

```bash
./translate assemble --output anatomy_of_melancholy_ko.txt
```

## 다른 TXT 책 번역하기

```bash
./translate create \
  --name my_book \
  --txt /path/to/book.txt \
  --max-chars 7000
```

번역 실행:

```bash
./translate run \
  --workdir translation_work/my_book \
  --start 1 \
  --end 20 \
  --backend hermes \
  --model gpt-5.5 \
  --skip-existing
```

조립:

```bash
./translate assemble \
  --workdir translation_work/my_book \
  --output my_book_ko.txt
```

## PDF에서 chunk 생성하기

텍스트형 PDF의 경우:

```bash
python3 translation_agent/scripts/extract_and_chunk_pdf.py \
  --pdf /path/to/book.pdf \
  --workdir translation_work/my_pdf_book \
  --max-chars 7000
```

그 뒤 style bible을 준비하고 실행합니다.

```bash
cp translation_agent/templates/public_domain_literary_style_bible.md \
  translation_work/my_pdf_book/style_bible.md

./translate run \
  --workdir translation_work/my_pdf_book \
  --start 1 \
  --end 20 \
  --backend hermes \
  --model gpt-5.5 \
  --skip-existing
```

## 기존 번역본 개정하기

원문 chunk와 기존 번역 chunk가 이미 있을 때는 revision 프로젝트를 만듭니다.

```bash
python3 translation_agent/scripts/create_revision_project.py \
  --name my_book_revision \
  --source /path/to/source_chunks \
  --base-translation /path/to/base_translation_chunks \
  --style translation_agent/templates/public_domain_literary_style_bible.md
```

개정 실행:

```bash
./translate revision \
  --workdir translation_work/my_book_revision \
  --start 1 \
  --end 20 \
  --backend hermes \
  --model gpt-5.5 \
  --skip-existing
```

개정본 조립:

```bash
./translate assemble \
  --workdir translation_work/my_book_revision \
  --output my_book_revision_ko.txt
```

## 작업 폴더 구조

```text
translation_work/<project>/
├── source_chunks/              # 원문 chunk
├── translated/                 # source-only 번역 결과
├── base_translation/           # revision 프로젝트의 기존 번역 chunk
├── revised/                    # revision 결과
├── qa/                         # chunk별 QA
├── logs/                       # prompt/backend log/last message
├── reports/                    # audit/assembly report
├── style_bible.md
├── translation_manifest.json
└── translation_progress.json
```

`translation_work/`는 git ignore 대상입니다.

## Hermes backend 동작 방식

`./translate run`은 내부적으로 다음 흐름을 수행합니다.

1. `source_chunks/chunk_XXXX.txt`를 읽습니다.
2. `style_bible.md`와 prompt template을 결합합니다.
3. Hermes CLI를 호출합니다.
4. Hermes가 번역 결과를 `translated/chunk_XXXX.ko.txt`에 씁니다.
5. Hermes가 QA note를 `qa/chunk_XXXX.qa.md`에 씁니다.
6. runner가 숫자 보존 여부와 paragraph count를 `translation_progress.json`에 기록합니다.

Hermes 호출은 대략 다음 형태입니다.

```bash
hermes chat -q '<chunk prompt>' -m gpt-5.5 --toolsets file,terminal --source pdftranslator-translation-agent -Q
```

## Codex backend

기존 Codex CLI 방식도 유지됩니다.

```bash
./translate run --only 1 --backend codex --model gpt-5.5
./translate revision --only 1 --backend codex --model gpt-5.5
```

이전 wrapper도 동작합니다.

```bash
python3 translation_agent/scripts/run_codex_translation.py --only 1 --model gpt-5.5
python3 translation_agent/scripts/run_codex_revision.py --only 1 --model gpt-5.5
```

## FastAPI PDF 번역 데모

간단한 웹 데모도 남아 있습니다.

```bash
source .venv/bin/activate
uvicorn app.main:app --reload --port 8010
```

브라우저에서 접속:

```text
http://localhost:8010
```

지원 범위:

- 텍스트형 PDF
- 영어 → 한국어 등 단순 번역
- 번역 TXT/PDF 다운로드
- 기본 provider: `deep-translator`의 GoogleTranslator
- 선택 provider: OpenAI API

OpenAI provider를 쓰려면 `.env` 파일에 API key를 넣습니다. `.env`는 git ignore 대상입니다.

```bash
cp .env.example .env
# OPENAI_API_KEY=...
```

## 환경변수

`.env.example` 참고:

```text
OPENAI_API_KEY=
DEFAULT_PROVIDER=google
DEFAULT_TARGET_LANG=ko
OPENAI_MODEL=gpt-4.1-mini
```

## 보안 및 저작권 주의

- `.env`, API key, OAuth token, client secret은 절대 커밋하지 않습니다.
- Hermes 인증정보는 `~/.hermes/`에 둡니다.
- 장편 번역 작업물은 `translation_work/`에 두고 repo에 올리지 않습니다.
- 저작권 있는 원문/번역 chunk는 개인 로컬 작업물로만 다룹니다.
- repo에 포함하는 예시는 퍼블릭 도메인 또는 명시적으로 허용된 텍스트만 사용합니다.

## 현재 한계

- OCR 기반 스캔 PDF는 아직 별도 파이프라인이 필요합니다.
- 원본 PDF와 동일한 레이아웃 재생성은 목표가 아닙니다.
- 장편 번역의 품질은 style bible과 backend 모델 설정에 크게 의존합니다.
- 아주 긴 책은 chunk 범위를 나누어 실행하는 것을 권장합니다.

## 향후 작업 아이디어

- 작업 큐와 자동 재시도
- chunk별 병렬 실행 관리
- glossary/용어집 자동 추적
- EPUB 조립
- OCR 파이프라인
- 진행률 리포트 개선
