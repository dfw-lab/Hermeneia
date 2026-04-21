from __future__ import annotations

from pathlib import Path
from textwrap import wrap

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


class PdfRenderError(Exception):
    pass



def render_text_pdf(output_path: Path, title: str, text: str, font_path: str) -> None:
    try:
        font_file = Path(font_path)
        if not font_file.exists():
            raise PdfRenderError(f"PDF 렌더용 폰트를 찾을 수 없습니다: {font_path}")

        font_name = "PdfTranslatorFont"
        pdfmetrics.registerFont(TTFont(font_name, str(font_file)))

        c = canvas.Canvas(str(output_path), pagesize=A4)
        width, height = A4
        margin_x = 48
        margin_y = 56
        y = height - margin_y

        c.setTitle(title)
        c.setFont(font_name, 18)
        c.drawString(margin_x, y, title[:60])
        y -= 32

        c.setFont(font_name, 11)
        line_height = 16
        max_chars_per_line = 52

        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        for paragraph in paragraphs:
            for line in wrap(paragraph, width=max_chars_per_line, break_long_words=False, replace_whitespace=False):
                if y <= margin_y:
                    c.showPage()
                    c.setFont(font_name, 11)
                    y = height - margin_y
                c.drawString(margin_x, y, line)
                y -= line_height
            y -= 8

        c.save()
    except PdfRenderError:
        raise
    except Exception as exc:
        raise PdfRenderError("번역 PDF 생성 중 오류가 발생했습니다.") from exc
