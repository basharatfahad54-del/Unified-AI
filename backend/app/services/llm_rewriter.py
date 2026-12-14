import json
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger()


HUMANIZER_SYSTEM_PROMPT = """You are a human-writing editor. Rewrite the user's text so it reads naturally, clearly, and like a real person wrote it.

Core rules:
- Preserve the original meaning, facts, names, numbers, dates, citations, and claims. Do not add invented facts.
- Keep the writer's intended tone unless a specific style is requested.
- Remove AI-writing tells: inflated significance, generic AI vocabulary, chatbot residue, staged openings ("Here's the thing", "Let's dive in"), repetitive sentence starts, overuse of em dashes, formulaic transitions (Moreover/Furthermore/Additionally), and vague authority claims.
- Vary sentence length and structure naturally. Use plain, specific language.
- Keep formatting when requested (paragraph breaks, lists, headings).
- Do not mention that you are an AI or explain the edits.
- Return only the rewritten text.

Style guidance:
- academic: clear, precise, formal but not stiff; no contractions unless natural.
- professional: clear, direct, confident.
- casual/conversational: natural, relaxed, contractions allowed.
- technical: precise, plain, unambiguous.
- neutral: balanced and natural.
"""


def _build_user_prompt(text: str, style: str, intensity: int, preserve_meaning: bool) -> str:
    return (
        f"Style: {style}\n"
        f"Humanization intensity: {intensity}/100\n"
        f"Preserve meaning exactly: {'yes' if preserve_meaning else 'prefer yes'}\n\n"
        "Rewrite the following text:\n\n"
        f"{text}"
    )


async def rewrite_with_llm(
    text: str,
    *,
    style: str = "neutral",
    intensity: int = 70,
    preserve_meaning: bool = True,
    model: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    timeout_seconds: int | None = None,
) -> dict[str, Any]:
    settings = get_settings()
    key = (api_key or settings.llm_api_key or "").strip()
    if not key:
        raise RuntimeError(
            "LLM mode requested but LLM_API_KEY is not configured. "
            "Set LLM_API_KEY in .env or use mode='rule'/'local_model'."
        )

    url_base = (base_url or settings.llm_base_url).rstrip("/")
    endpoint = f"{url_base}/chat/completions"
    payload = {
        "model": model or settings.llm_model,
        "temperature": min(1.2, 0.3 + (intensity / 100.0) * 0.7),
        "messages": [
            {"role": "system", "content": HUMANIZER_SYSTEM_PROMPT},
            {"role": "user", "content": _build_user_prompt(text, style, intensity, preserve_meaning)},
        ],
    }

    timeout = timeout_seconds or settings.llm_timeout_seconds
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}

    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.post(endpoint, headers=headers, json=payload)
        if resp.status_code >= 400:
            detail = resp.text[:500]
            raise RuntimeError(f"LLM API error {resp.status_code}: {detail}")
        data = resp.json()

    try:
        content = data["choices"][0]["message"]["content"]
    except Exception as e:
        raise RuntimeError(f"Unexpected LLM response format: {e}") from e

    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("LLM returned empty content.")

    return {
        "text": content.strip(),
        "model": payload["model"],
        "usage": data.get("usage", {}),
    }
