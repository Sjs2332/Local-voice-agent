import os
import time
import traceback
from typing import Generator, Tuple, Dict, Any

from openai import OpenAI


def _prepare_messages(system_prompt: str, user_text: str):
    system = system_prompt.strip() or "You are a helpful assistant."
    user = user_text.strip() or "..."
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user}
    ]


def _build_client(config):
    api_key = config.openai_api_key or os.getenv("OPENAI_API_KEY", "")

    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set. Please export it before running the agent.")

    return OpenAI(api_key=api_key)


def generate_reply(config, text):
    client = _build_client(config)
    messages = _prepare_messages(config.system_prompt, text)

    try:
        response = client.chat.completions.create(
            model=config.openai_model,
            messages=messages,
            temperature=config.temperature,
        )
        raw_reply = response.choices[0].message.content or ""
        reply = raw_reply.strip()
        if not reply:
            raise ValueError("Empty reply from OpenAI.")
        return reply
    except Exception as err:
        print("❌ OpenAI request failed:", err)
        traceback.print_exc()
        return config.fallback_reply


def stream_reply_chunks(config, text) -> Generator[Tuple[str, Dict[str, float]], None, None]:
    """Yield incremental reply text from OpenAI to enable low-latency TTS."""
    client = _build_client(config)
    messages = _prepare_messages(config.system_prompt, text)

    try:
        t_llm_start = time.time()
        stream = client.chat.completions.create(
            model=config.openai_model,
            messages=messages,
            temperature=config.temperature,
            stream=True,
        )
        first_token = True
        
        for chunk in stream:
            payload = chunk.choices[0].delta
            content = None
            
            if payload and payload.content:
                if isinstance(payload.content, list):
                    parts = []
                    for item in payload.content:
                        if item.get("type") == "text" and item.get("text"):
                            parts.append(item["text"])
                    if parts:
                        content = "".join(parts)
                else:
                    content = payload.content

            if content:
                metrics = {}
                if first_token:
                    metrics["t_llm_start"] = t_llm_start
                    metrics["t_ttft"] = time.time() - t_llm_start
                    first_token = False
                yield content, metrics

    except Exception as err:
        print("❌ OpenAI streaming request failed:", err)
        traceback.print_exc()
        yield config.fallback_reply, {}
