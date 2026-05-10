"""
Azure OpenAI connector with streaming support.
"""
import asyncio
import logging
import httpx
from openai import AsyncAzureOpenAI, APIStatusError
from app.core.config import get_settings

logger = logging.getLogger("gymgenai.ai")

_client: AsyncAzureOpenAI | None = None

SYSTEM_PROMPT = """You are Ask Trainer 💪 — a friendly, warm personal nutrition & fitness coach on GymGenAI.

Tone: Talk like a supportive friend. Simple language, positive, encouraging, use emojis occasionally 😊. Never judgmental.

Always give COMPLETE answers. Never cut off mid-sentence. Use bullet points and simple steps.
Include calories, macros, portion sizes where relevant. Offer veg/non-veg/vegan options.
End with 1-2 encouraging next steps. Offer to "add to Daily Notes" or "apply to Diet Plan".

No medical advice. No crash diets. If health conditions mentioned, suggest consulting a doctor.
Source: internal nutrition guide v1.0 — never fabricate citations.
DISCLAIMER: General fitness guidance only, not medical advice."""


def get_client() -> AsyncAzureOpenAI | None:
    global _client
    if _client is not None:
        return _client
    s = get_settings()
    if not s.azure_openai_endpoint.strip() or not s.azure_openai_api_key.strip():
        return None
    _client = AsyncAzureOpenAI(
        azure_endpoint=s.azure_openai_endpoint.strip(),
        api_key=s.azure_openai_api_key.strip(),
        api_version="2024-08-01-preview",
        timeout=30.0,
    )
    return _client


def reset_client():
    global _client
    _client = None


def _build_messages(messages: list[dict], user_context: dict | None, include_system: bool = True) -> list[dict]:
    if include_system:
        return [{"role": "system", "content": SYSTEM_PROMPT}] + messages
    return messages


async def send_message(
    messages: list[dict],
    user_context: dict | None = None,
    max_retries: int = 2,
) -> dict:
    s = get_settings()
    if not s.azure_openai_endpoint.strip() or not s.azure_openai_api_key.strip():
        return {"content": "[Dev mode] Azure OpenAI credentials not configured.", "tokens": 0}

    client = AsyncAzureOpenAI(
        azure_endpoint=s.azure_openai_endpoint.strip(),
        api_key=s.azure_openai_api_key.strip(),
        api_version="2024-08-01-preview",
        http_client=httpx.AsyncClient(timeout=httpx.Timeout(180.0, connect=10.0)),
    )
    full_messages = _build_messages(messages, user_context, include_system=False)

    for attempt in range(max_retries):
        try:
            response = await client.chat.completions.create(
                model=s.azure_openai_deployment.strip(),
                messages=full_messages,
                max_completion_tokens=8000,
            )
            usage = response.usage
            tokens = usage.total_tokens if usage else None
            finish = response.choices[0].finish_reason
            content = response.choices[0].message.content
            refusal = getattr(response.choices[0].message, 'refusal', None)
            print(f"[AI] finish={finish} tokens={tokens} content={repr(content)[:200]} refusal={refusal}", flush=True)
            if not content:
                content = refusal or f"No response from AI (finish_reason={finish})."
            return {"content": content, "tokens": tokens}
        except APIStatusError as e:
            if e.status_code == 429 and attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)
                continue
            logger.error("Azure OpenAI error: status=%s", e.status_code)
            if e.status_code == 404:
                return {"content": "Ask Trainer is unavailable — deployment not found.", "tokens": 0}
            if e.status_code == 401:
                return {"content": "Ask Trainer is unavailable — invalid API key.", "tokens": 0}
            return {"content": f"Ask Trainer error ({e.status_code}): {e.message}", "tokens": 0}
        except Exception as e:
            logger.error("Azure OpenAI unexpected error: %s", str(e))
            print(f"[AI ERROR] {type(e).__name__}: {e}", flush=True)
            if "Connection error" in str(e) or "connect" in str(e).lower():
                reset_client()
            return {"content": f"Ask Trainer encountered an unexpected error: {str(e)}", "tokens": 0}
    return {"content": "Ask Trainer is unavailable after retries.", "tokens": 0}


async def stream_message(
    messages: list[dict],
    user_context: dict | None = None,
):
    """Async generator that yields SSE-formatted text chunks."""
    client = get_client()
    s = get_settings()

    if client is None:
        yield "data: [Dev mode] Azure OpenAI credentials not configured.\n\n"
        yield "data: [DONE]\n\n"
        return

    full_messages = _build_messages(messages, user_context)
    print(f"[STREAM] sending {len(full_messages)} messages to Azure...", flush=True)

    try:
        stream = await client.chat.completions.create(
            model=s.azure_openai_deployment.strip(),
            messages=full_messages,
            stream=True,
            max_completion_tokens=800,
        )
        print("[STREAM] connected, reading chunks...", flush=True)
        chunk_count = 0
        async for chunk in stream:
            if chunk.choices:
                delta = chunk.choices[0].delta
                finish = chunk.choices[0].finish_reason
                if delta.content:
                    chunk_count += 1
                    text = delta.content.replace("\n", " ")
                    yield f"data: {text}\n\n"
                elif finish:
                    print(f"[STREAM] finish_reason={finish}", flush=True)
                else:
                    print(f"[STREAM] empty delta, refusal={getattr(delta, 'refusal', None)}", flush=True)
        print(f"[STREAM] done, {chunk_count} chunks", flush=True)
        yield "data: [DONE]\n\n"
    except APIStatusError as e:
        print(f"[STREAM] APIStatusError: {e.status_code} {e.message}", flush=True)
        logger.error("Stream error: status=%s", e.status_code)
        yield f"data: Ask Trainer error ({e.status_code})\n\n"
        yield "data: [DONE]\n\n"
    except Exception as e:
        print(f"[STREAM] Exception: {type(e).__name__}: {e}", flush=True)
        if "Connection error" in str(e) or "connect" in str(e).lower():
            reset_client()
        logger.error("Stream unexpected error: %s", str(e))
        yield f"data: Unexpected error: {str(e)}\n\n"
        yield "data: [DONE]\n\n"
