from __future__ import annotations

import re
from dataclasses import dataclass

from deep_translator import GoogleTranslator


@dataclass
class TranslationChunk:
    source: str
    translated: str


class TranslationError(Exception):
    pass


def split_text(text: str, limit: int = 1800) -> list[str]:
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    for paragraph in paragraphs:
        paragraph_len = len(paragraph)
        if current and current_len + paragraph_len + 2 > limit:
            chunks.append("\n\n".join(current))
            current = [paragraph]
            current_len = paragraph_len
            continue

        current.append(paragraph)
        current_len += paragraph_len + (2 if current_len else 0)

    if current:
        chunks.append("\n\n".join(current))

    return chunks or [text]


def translate_text(
    text: str,
    provider: str,
    target_lang: str,
) -> tuple[str, list[TranslationChunk]]:
    provider = provider.lower().strip()
    if provider != "google":
        raise TranslationError("FastAPI 데모는 현재 google provider만 지원합니다.")
    return translate_with_google(text, target_lang)


def translate_with_google(text: str, target_lang: str) -> tuple[str, list[TranslationChunk]]:
    translator = GoogleTranslator(source="auto", target=target_lang)
    chunks = split_text(text)
    results: list[TranslationChunk] = []

    try:
        for chunk in chunks:
            translated = translator.translate(chunk)
            results.append(TranslationChunk(source=chunk, translated=translated))
    except Exception as exc:
        raise TranslationError("Google 번역 중 오류가 발생했습니다.") from exc

    return "\n\n".join(result.translated for result in results), results
