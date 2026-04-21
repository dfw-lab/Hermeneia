from __future__ import annotations

from io import BytesIO
from typing import NamedTuple

from pypdf import PdfReader


class ExtractedPdf(NamedTuple):
    page_count: int
    extracted_pages: int
    text: str


class PdfExtractionError(Exception):
    pass



def extract_text_from_pdf(pdf_bytes: bytes, max_pages: int, max_chars: int) -> ExtractedPdf:
    try:
        reader = PdfReader(BytesIO(pdf_bytes))
    except Exception as exc:
        raise PdfExtractionError("PDF 파일을 열 수 없습니다.") from exc

    page_count = len(reader.pages)
    extracted_chunks: list[str] = []
    extracted_pages = 0
    current_chars = 0

    for index, page in enumerate(reader.pages[:max_pages]):
        try:
            page_text = page.extract_text() or ""
        except Exception as exc:
            raise PdfExtractionError(f"{index + 1}페이지 텍스트 추출에 실패했습니다.") from exc

        normalized = page_text.strip()
        if not normalized:
            continue

        block = f"\n\n[Page {index + 1}]\n{normalized}"
        if current_chars + len(block) > max_chars:
            remaining = max_chars - current_chars
            if remaining > 0:
                extracted_chunks.append(block[:remaining])
            extracted_pages = index + 1
            break

        extracted_chunks.append(block)
        current_chars += len(block)
        extracted_pages = index + 1

    text = "".join(extracted_chunks).strip()
    if not text:
        raise PdfExtractionError("추출 가능한 텍스트가 없습니다. 스캔 PDF이거나 암호화된 파일일 수 있습니다.")

    return ExtractedPdf(
        page_count=page_count,
        extracted_pages=extracted_pages,
        text=text,
    )
