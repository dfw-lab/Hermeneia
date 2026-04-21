# pdftranslator

텍스트형 PDF를 업로드하면 내부 텍스트를 추출하고, 번역한 뒤, 읽을 수 있는 번역 PDF를 다시 생성하는 최소 데모 프로젝트입니다.

현재 버전은 "최소 데모"에 맞춰 다음 흐름을 지원합니다.

- PDF 업로드
- 텍스트 추출 (`pypdf`)
- 번역
  - 기본: `deep-translator`의 GoogleTranslator
  - 선택: OpenAI API (`OPENAI_API_KEY` 설정 시)
- 번역 결과 `.txt` 저장
- 번역 결과 `.pdf` 생성 (`reportlab` + macOS 기본 한글 폰트)
- 브라우저에서 미리보기 + 다운로드

## 프로젝트 구조

```text
pdftranslator/
├── app/
│   ├── main.py
│   ├── config.py
│   └── services/
│       ├── pdf_extractor.py
│       ├── pdf_renderer.py
│       └── translator.py
├── generated/
├── .env.example
├── .gitignore
└── requirements.txt
```

## 빠른 시작

### 1. 가상환경 생성

```bash
cd ~/Desktop/pdftranslator
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. 환경변수 설정(선택)

Google 번역 데모만 쓸 경우 별도 키 없이도 돌아갑니다.

OpenAI 번역을 쓰고 싶으면:

```bash
cp .env.example .env
# .env 안에 OPENAI_API_KEY 입력
```

### 3. 서버 실행

```bash
source .venv/bin/activate
uvicorn app.main:app --reload --port 8010
```

브라우저 접속:
- http://localhost:8010

## 현재 데모 범위

이 프로젝트는 아직 MVP 데모입니다.

### 지원
- 텍스트형 PDF
- 영어 -> 한국어 번역
- 간단한 문단형 번역 PDF 출력

### 아직 미지원
- OCR 기반 스캔 PDF
- 표/주석/수식 레이아웃 보존
- 원본 PDF와 완전 동일한 레이아웃 재생성
- ChatGPT OAuth 기반 사용자 인증
- 장편 문서용 문맥 일관성 교정 파이프라인

## 번역 엔진

### 기본
- `google` provider
- 추가 API 키 없이 빠르게 데모 확인 가능

### 선택
- `openai` provider
- `.env`에 `OPENAI_API_KEY` 필요
- 기본 모델: `gpt-4.1-mini`

## 주의사항

- 아주 긴 PDF는 비용/시간 때문에 한 번에 전체 번역하지 않도록 데모 제한이 걸려 있습니다.
- 기본 설정은 일부 페이지만 번역하도록 되어 있습니다.
- 한글 PDF 렌더링은 macOS 기본 폰트 `AppleGothic.ttf`를 사용합니다.

## 다음 단계 아이디어

- OCR 파이프라인 추가
- 번역가 에이전트(용어집/문체 통일) 추가
- 페이지 레이아웃 보존 개선
- 비동기 작업 큐
- 사용자 업로드 이력 관리
- GitHub Actions / 배포 구성
