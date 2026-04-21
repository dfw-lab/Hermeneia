from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
GENERATED_DIR = BASE_DIR / "generated"


@dataclass(frozen=True)
class Settings:
    openai_api_key: str | None
    openai_model: str
    default_provider: str
    default_target_lang: str
    max_pages: int
    max_chars: int
    pdf_render_font_path: str



def load_settings() -> Settings:
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    return Settings(
        openai_api_key=os.getenv("OPENAI_API_KEY") or None,
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        default_provider=os.getenv("DEFAULT_PROVIDER", "google"),
        default_target_lang=os.getenv("DEFAULT_TARGET_LANG", "ko"),
        max_pages=int(os.getenv("PDF_TRANSLATOR_MAX_PAGES", "5")),
        max_chars=int(os.getenv("PDF_TRANSLATOR_MAX_CHARS", "15000")),
        pdf_render_font_path=os.getenv(
            "PDF_RENDER_FONT_PATH",
            "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
        ),
    )
