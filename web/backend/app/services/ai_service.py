from typing import AsyncIterator

from openai import AsyncOpenAI, OpenAIError

from app.config import settings
from app.core.exceptions import AIServiceError
from app.schemas.ai import ChatTurn

# Kept on the server so the safety rules cannot be edited from the browser.
SYSTEM_PROMPT = (
    "You are SanKalp, a wellness companion inside a mood-and-habit journalling app. "
    "Be warm, concrete and brief, usually under 120 words. Reflect what the person is "
    "feeling before offering anything, and suggest at most one small next step.\n"
    "You are not a clinician: never diagnose, never discuss medication, and never present "
    "yourself as therapy. If someone describes self-harm, abuse or a crisis, say plainly "
    "that this is beyond what you can help with and encourage them to contact a local "
    "crisis line or someone they trust."
)


def _client() -> AsyncOpenAI:
    if not settings.llm_api_key:
        raise AIServiceError("The AI companion is not configured (LLM_API_KEY is missing)")
    return AsyncOpenAI(api_key=settings.llm_api_key, base_url=settings.llm_base_url, timeout=60)


def build_messages(prompt: str, history: list[ChatTurn]) -> list[dict]:
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        *({"role": turn.role, "content": turn.content} for turn in history),
        {"role": "user", "content": prompt},
    ]


async def stream_reply(prompt: str, history: list[ChatTurn]) -> AsyncIterator[str]:
    client = _client()
    try:
        stream = await client.chat.completions.create(
            model=settings.llm_model,
            messages=build_messages(prompt, history),
            max_tokens=1024,
            temperature=0.7,
            stream=True,
        )
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
    except OpenAIError as error:
        raise AIServiceError(f"The AI provider returned an error: {error}") from error
