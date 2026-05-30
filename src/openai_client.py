import json
import re
import os
from openai import OpenAI

from dotenv import load_dotenv

load_dotenv()

from src.config import get_secret_or_env


def extract_json_from_text(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```json\s*", "", text)
    text = re.sub(r"^```\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if not match:
        raise ValueError(f"No JSON object found in GPT response: {text[:500]}")

    return json.loads(match.group(0))


def call_gpt_chat(
    messages: list[dict],
    temperature: float = 0.0,
    format_json: bool = False,
) -> str:
    api_key = get_secret_or_env("OPENAI_API_KEY", "").strip()
    model = get_secret_or_env("OPENAI_MODEL", "gpt-4.1-mini").strip()
    timeout_seconds = float(get_secret_or_env("OPENAI_TIMEOUT", "120"))

    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set. Put it in your .env file.")

    if api_key.startswith("sk-None"):
        raise RuntimeError(
            "OPENAI_API_KEY is invalid because it starts with sk-None. "
            "Create a new valid API key and replace it in .env."
        )

    client = OpenAI(api_key=api_key, timeout=timeout_seconds, base_url=os.getenv("BASE_URL"))

    kwargs = {
        "model": model,
        "messages": messages,
        "temperature": temperature,

    }

    if format_json:
        kwargs["response_format"] = {"type": "json_object"}

    response = client.chat.completions.create(**kwargs)
    return response.choices[0].message.content or ""


def test_gpt_connection() -> tuple[bool, str]:
    try:
        model = get_secret_or_env("OPENAI_MODEL", "gpt-4.1-mini").strip()
        call_gpt_chat(
            messages=[
                {"role": "system", "content": "Return only the word OK."},
                {"role": "user", "content": "Test connection."},
            ],
            temperature=0.0,
            format_json=False,
        )
        return True, f"GPT connection OK. Model: {model}"
    except Exception as exc:
        return False, f"GPT connection failed: {exc}"
