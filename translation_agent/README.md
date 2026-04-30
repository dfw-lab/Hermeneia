# Translation Agent

Hermes/Codex 같은 로컬 AI 에이전트 CLI를 이용해 PDF/TXT를 장편 번역 프로젝트로 관리하는 범용 번역 에이전트입니다.
기존 `app/` FastAPI 데모와 별개로 동작합니다.

중요한 구분:

- Hermes 본체나 인증정보를 이 repo에 복사하지 않습니다.
- 이 repo에는 Hermes를 호출하는 내장 adapter와 번역 workflow가 들어 있습니다.
- Hermes 설정/토큰/세션은 계속 `~/.hermes/`에 남습니다.
- repo에는 API key, OAuth token, 저작권 있는 작업 산출물을 넣지 않습니다.

저작권이 있는 책을 repo 예시로 사용하지 않습니다. 예시는 Project Gutenberg의 퍼블릭 도메인 텍스트를 사용합니다.

예시 공개 텍스트:

```text
examples/public_domain/gutenberg_10800_anatomy_of_melancholy.txt
```

출처:
- https://www.gutenberg.org/ebooks/10800
- Robert Burton, *The Anatomy of Melancholy*

## 지원 흐름

### A. 공개 TXT/PDF를 처음부터 번역

1. TXT 또는 PDF에서 원문 TXT 준비
2. 문단 기준 chunk 생성
3. Hermes/Codex backend로 chunk별 한국어 번역 생성
4. chunk별 QA 기록
5. 숫자/참조 보존 audit
6. 최종 TXT 조립

### B. 기존 번역본을 기반으로 개정/revision

1. 원문 chunk와 기존 번역 chunk를 연결
2. style bible 기준으로 기존 번역을 원문 대조 개정
3. Hermes/Codex backend로 chunk별 revision 생성
4. chunk별 QA 기록
5. audit
6. 최종 TXT 조립

## 디렉터리 구조

```text
translation_agent/
  config.example.json
  README.md
  templates/
    public_domain_literary_style_bible.md
    literary_translation_prompt_template.txt
    literary_revision_prompt_template.txt
  scripts/
    agent_backend.py              # Hermes/Codex adapter
    doctor.py                     # backend readiness check
    create_translation_project.py
    create_revision_project.py
    chunk_text.py
    extract_and_chunk_pdf.py
    run_translation.py            # 기본: Hermes backend
    run_revision.py               # 기본: Hermes backend
    run_codex_translation.py      # 호환 wrapper
    run_codex_revision.py         # 호환 wrapper
    audit_translation.py
    assemble_translation.py
```

작업 프로젝트는 repo root의 `translation_work/<project>/` 아래 생성됩니다.
`translation_work/`는 git ignore 대상입니다.

```text
translation_work/<project>/
  source_chunks/              # 원문 chunk
  translated/                 # source-only 번역 결과
  base_translation/           # revision 프로젝트의 기존 번역 chunk
  revised/                    # revision 결과
  qa/                         # chunk별 QA
  logs/                       # prompt/backend log/last message
  reports/                    # audit/assembly report
  style_bible.md
  translation_progress.json
```

## 루트 CLI 명령

repo 루트에서 `./translate` 명령으로 번역 에이전트를 사용할 수 있습니다.

```bash
cd ~/Desktop/pdftranslator
./translate doctor --backend hermes
./translate demo-create
./translate run --only 1 --dry-run
./translate run --only 1 --backend hermes --model gpt-5.5 --skip-existing
./translate audit
./translate assemble --output anatomy_of_melancholy_ko.txt
```

기본 workdir는 `translation_work/gutenberg_10800_demo`입니다. 다른 프로젝트를 사용할 때는 `--workdir translation_work/<project>`를 붙입니다.

## Hermes 내장 adapter

새 기본 실행기는 Hermes입니다.

```bash
python3 translation_agent/scripts/run_translation.py --backend hermes ...
python3 translation_agent/scripts/run_revision.py --backend hermes ...
```

내부적으로는 현재 workdir에서 다음과 같은 형태로 Hermes CLI를 호출합니다.

```bash
hermes chat -q '<chunk prompt>' -m gpt-5.5 --toolsets file,terminal --source pdftranslator-translation-agent -Q
```

Hermes가 파일을 쓸 수 있도록 prompt에는 다음 파일을 생성하라고 명시되어 있습니다.

- 번역: `translated/chunk_XXXX.ko.txt`
- 개정: `revised/chunk_XXXX.ko.txt`
- QA: `qa/chunk_XXXX.qa.md`

준비 상태 확인:

```bash
cd ~/Desktop/pdftranslator
python3 translation_agent/scripts/doctor.py --backend hermes
```

Hermes 자체 점검:

```bash
hermes doctor
```

## 공개 TXT 예시: Gutenberg 10800

### 1. 번역 프로젝트 생성

```bash
cd ~/Desktop/pdftranslator
python3 translation_agent/scripts/create_translation_project.py \
  --name gutenberg_10800_demo \
  --txt examples/public_domain/gutenberg_10800_anatomy_of_melancholy.txt \
  --style translation_agent/templates/public_domain_literary_style_bible.md \
  --max-chars 7000
```

생성 위치:

```text
~/Desktop/pdftranslator/translation_work/gutenberg_10800_demo/
```

### 2. dry-run으로 prompt 생성만 확인

```bash
cd ~/Desktop/pdftranslator/translation_work/gutenberg_10800_demo
python3 ../../translation_agent/scripts/run_translation.py --only 1 --dry-run
```

### 3. 샘플 chunk 번역: Hermes backend

```bash
cd ~/Desktop/pdftranslator/translation_work/gutenberg_10800_demo
python3 ../../translation_agent/scripts/run_translation.py \
  --only 1 \
  --backend hermes \
  --model gpt-5.5 \
  --skip-existing
```

만약 Hermes가 파일쓰기 승인 prompt에서 멈추는 환경이면, 신뢰하는 로컬 workdir에서만 `--yolo`를 붙일 수 있습니다.

```bash
python3 ../../translation_agent/scripts/run_translation.py --only 1 --backend hermes --model gpt-5.5 --yolo
```

### 4. 범위 번역

```bash
python3 ../../translation_agent/scripts/run_translation.py --start 1 --end 20 --backend hermes --model gpt-5.5 --skip-existing
```

### 5. Audit

```bash
python3 ../../translation_agent/scripts/audit_translation.py
```

### 6. 조립

모든 chunk가 번역된 뒤:

```bash
python3 ../../translation_agent/scripts/assemble_translation.py --output anatomy_of_melancholy_ko.txt
```

## PDF에서 원문 chunk 생성

텍스트형 PDF의 경우:

```bash
python3 translation_agent/scripts/extract_and_chunk_pdf.py \
  --pdf /path/to/public-domain-book.pdf \
  --workdir translation_work/my_book \
  --max-chars 7000
```

그 뒤 `translation_work/my_book/style_bible.md`를 준비하고 `run_translation.py`를 실행합니다.

## 기존 번역본 revision 프로젝트 생성

기존 번역 chunk가 있는 경우:

```bash
python3 translation_agent/scripts/create_revision_project.py \
  --name my_book_revision \
  --source /path/to/source_chunks \
  --base-translation /path/to/base_translation_chunks \
  --style translation_agent/templates/public_domain_literary_style_bible.md
```

실행:

```bash
cd translation_work/my_book_revision
python3 ../../translation_agent/scripts/run_revision.py --start 1 --end 20 --backend hermes --model gpt-5.5 --skip-existing
```

## Codex 호환 backend

기존 Codex CLI 방식도 남겨두었습니다.

```bash
python3 ../../translation_agent/scripts/run_translation.py --only 1 --backend codex --model gpt-5.5
python3 ../../translation_agent/scripts/run_revision.py --only 1 --backend codex --model gpt-5.5
```

이전 명령도 계속 동작합니다.

```bash
python3 ../../translation_agent/scripts/run_codex_translation.py --only 1 --model gpt-5.5
python3 ../../translation_agent/scripts/run_codex_revision.py --only 1 --model gpt-5.5
```

## 병렬 실행

긴 책은 범위를 나눠 실행합니다.

```bash
# 터미널 A
python3 ../../translation_agent/scripts/run_translation.py --start 1 --end 100 --backend hermes --model gpt-5.5 --skip-existing

# 터미널 B
python3 ../../translation_agent/scripts/run_translation.py --start 101 --end 200 --backend hermes --model gpt-5.5 --skip-existing
```

## 주의

- Hermes/Codex CLI 인증은 각 도구의 표준 위치에 둡니다. 인증정보를 repo에 저장하지 않습니다.
- `translation_work/`는 대용량 결과물/저작권 텍스트가 들어갈 수 있으므로 git ignore 대상입니다.
- repo에 넣는 예시는 Project Gutenberg 등 퍼블릭 도메인/명시적으로 허용된 텍스트만 사용합니다.
- 저작권 있는 텍스트는 사용자가 로컬에서 개인적으로 처리할 수는 있지만, repo 예시/커밋/공유 산출물로 포함하지 않습니다.
