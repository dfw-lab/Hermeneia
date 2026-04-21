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
    openai_api_key: str | None = None,
    openai_model: str = "gpt-4.1-mini",
) -> tuple[str, list[TranslationChunk]]:
    provider = provider.lower().strip()
    if provider == "openai":
        return translate_with_openai(text, target_lang, openai_api_key, openai_model)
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



def translate_with_openai(
    text: str,
    target_lang: str,
    openai_api_key: str | None,
    openai_model: str,
) -> tuple[str, list[TranslationChunk]]:
    if not openai_api_key:
        raise TranslationError("OPENAI_API_KEY가 설정되지 않았습니다. 기본 provider=google을 사용하거나 키를 설정해 주세요.")

    try:
        from openai import OpenAI
    except Exception as exc:
        raise TranslationError("openai 패키지를 불러오지 못했습니다.") from exc

    client = OpenAI(api_key=openai_api_key)
    chunks = split_text(text)
    results: list[TranslationChunk] = []

    system_prompt = (
        "You are a professional PDF translator. Translate faithfully, preserve paragraph structure, "
        "and do not omit text. Return only the translated text."
    )

    try:
        for chunk in chunks:
            response = client.chat.completions.create(
                model=openai_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": f"Translate the following text into {target_lang}. Preserve paragraph breaks.\n\n{chunk}",
                    },
                ],
                temperature=0.2,
            )
            translated = (response.choices[0].message.content or "").strip()
            results.append(TranslationChunk(source=chunk, translated=translated))
    except Exception as exc:
        raise TranslationError("OpenAI 번역 중 오류가 발생했습니다.") from exc

    return "\n\n".join(result.translated for result in results), results
