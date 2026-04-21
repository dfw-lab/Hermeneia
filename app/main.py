from __future__ import annotations

import html
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import FileResponse, HTMLResponse

from app.config import GENERATED_DIR, load_settings
from app.services.pdf_extractor import PdfExtractionError, extract_text_from_pdf
from app.services.pdf_renderer import PdfRenderError, render_text_pdf
from app.services.translator import TranslationError, translate_text


app = FastAPI(title="pdftranslator demo")
settings = load_settings()


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return f"""
    <!doctype html>
    <html lang="ko">
    <head>
      <meta charset="utf-8" />
      <title>pdftranslator demo</title>
      <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, sans-serif; max-width: 900px; margin: 40px auto; padding: 0 20px; line-height: 1.5; }}
        h1 {{ margin-bottom: 8px; }}
        .card {{ border: 1px solid #ddd; border-radius: 12px; padding: 20px; margin-top: 20px; }}
        button {{ padding: 10px 16px; border-radius: 10px; border: 0; background: #111827; color: white; cursor: pointer; }}
        input, select {{ padding: 8px; border-radius: 8px; border: 1px solid #ccc; width: 100%; }}
        label {{ display:block; font-weight: 600; margin: 12px 0 6px; }}
        code {{ background: #f3f4f6; padding: 2px 6px; border-radius: 6px; }}
      </style>
    </head>
    <body>
      <h1>pdftranslator demo</h1>
      <p>텍스트형 PDF를 업로드하면 텍스트를 추출하고 번역한 뒤 번역 PDF를 다시 생성하는 최소 데모입니다.</p>
      <div class="card">
        <form action="/translate" method="post" enctype="multipart/form-data">
          <label>PDF 파일</label>
          <input type="file" name="pdf_file" accept="application/pdf" required />

          <label>번역 엔진</label>
          <select name="provider">
            <option value="{settings.default_provider}">기본값 ({settings.default_provider})</option>
            <option value="google">google</option>
            <option value="openai">openai</option>
          </select>

          <label>번역 대상 언어</label>
          <input type="text" name="target_lang" value="{settings.default_target_lang}" />

          <p style="margin-top:12px;color:#555;">데모 제한: 최대 {settings.max_pages}페이지 / {settings.max_chars}자까지만 처리합니다.</p>
          <button type="submit">업로드 후 번역하기</button>
        </form>
      </div>
    </body>
    </html>
    """


@app.post("/translate", response_class=HTMLResponse)
async def translate_demo(
    pdf_file: UploadFile = File(...),
    provider: str = Form(settings.default_provider),
    target_lang: str = Form(settings.default_target_lang),
) -> str:
    try:
        if not pdf_file.filename or not pdf_file.filename.lower().endswith(".pdf"):
            return render_error("PDF 파일만 업로드할 수 있습니다.")

        pdf_bytes = await pdf_file.read()
        extracted = extract_text_from_pdf(
            pdf_bytes=pdf_bytes,
            max_pages=settings.max_pages,
            max_chars=settings.max_chars,
        )

        translated_text, _chunks = translate_text(
            text=extracted.text,
            provider=provider,
            target_lang=target_lang,
            openai_api_key=settings.openai_api_key,
            openai_model=settings.openai_model,
        )

        job_id = uuid.uuid4().hex[:12]
        safe_stem = Path(pdf_file.filename).stem[:80]
        txt_path = GENERATED_DIR / f"{job_id}_{safe_stem}_translated.txt"
        pdf_path = GENERATED_DIR / f"{job_id}_{safe_stem}_translated.pdf"

        txt_path.write_text(translated_text, encoding="utf-8")
        render_text_pdf(
            output_path=pdf_path,
            title=f"{safe_stem} 번역본",
            text=translated_text,
            font_path=settings.pdf_render_font_path,
        )

        preview = html.escape(translated_text[:5000])

        return f"""
        <!doctype html>
        <html lang="ko">
        <head>
          <meta charset="utf-8" />
          <title>번역 완료 - pdftranslator demo</title>
          <style>
            body {{ font-family: -apple-system, BlinkMacSystemFont, sans-serif; max-width: 1000px; margin: 40px auto; padding: 0 20px; line-height: 1.6; }}
            .card {{ border: 1px solid #ddd; border-radius: 12px; padding: 20px; margin-top: 20px; }}
            .actions a {{ display:inline-block; margin-right: 12px; margin-bottom: 8px; text-decoration:none; background:#111827; color:white; padding:10px 14px; border-radius:10px; }}
            pre {{ white-space: pre-wrap; word-break: break-word; background:#f9fafb; border:1px solid #e5e7eb; border-radius:12px; padding:16px; max-height:600px; overflow:auto; }}
          </style>
        </head>
        <body>
          <h1>번역 완료</h1>
          <div class="card">
            <p><strong>파일명:</strong> {html.escape(pdf_file.filename)}</p>
            <p><strong>전체 페이지:</strong> {extracted.page_count}</p>
            <p><strong>실제 처리 페이지:</strong> {extracted.extracted_pages}</p>
            <p><strong>번역 엔진:</strong> {html.escape(provider)}</p>
            <p><strong>대상 언어:</strong> {html.escape(target_lang)}</p>
            <div class="actions">
              <a href="/downloads/{txt_path.name}">번역 TXT 다운로드</a>
              <a href="/downloads/{pdf_path.name}">번역 PDF 다운로드</a>
              <a href="/">다시 업로드</a>
            </div>
          </div>
          <div class="card">
            <h2>미리보기</h2>
            <pre>{preview}</pre>
          </div>
        </body>
        </html>
        """
    except (PdfExtractionError, TranslationError, PdfRenderError) as exc:
        return render_error(str(exc))
    except Exception as exc:
        return render_error(f"예상치 못한 오류가 발생했습니다: {html.escape(str(exc))}")


@app.get("/downloads/{filename}")
def download_generated_file(filename: str):
    path = GENERATED_DIR / filename
    if not path.exists():
        return HTMLResponse("파일을 찾을 수 없습니다.", status_code=404)
    return FileResponse(path)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}



def render_error(message: str) -> str:
    return f"""
    <!doctype html>
    <html lang="ko">
    <head><meta charset="utf-8" /><title>오류 - pdftranslator demo</title></head>
    <body style="font-family:-apple-system,BlinkMacSystemFont,sans-serif;max-width:800px;margin:40px auto;padding:0 20px;">
      <h1>오류</h1>
      <p>{html.escape(message)}</p>
      <p><a href="/">← 다시 돌아가기</a></p>
    </body>
    </html>
    """
