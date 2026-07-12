"""
Vision model clients for MenuAI.

Both call_gemini() and call_groq() share the same shape:
    (image_bytes, mime_type) -> ModelResult

Each does up to one retry: if the first response fails JSON parsing or
schema validation, the error is appended to the prompt and the model
gets one more shot. If that also fails, ModelResult.succeeded=False.

Real API keys are read from GEMINI_API_KEY and GROQ_API_KEY env vars.
"""
from __future__ import annotations

import base64
import os

from parsing import DishParseError, parse_dish_entry
from prompts import BASE_PROMPT, build_retry_prompt
from schemas import ModelResult

GROQ_VISION_MODEL = os.environ.get("GROQ_VISION_MODEL", "qwen/qwen3.6-27b")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")

MAX_ATTEMPTS = 2  # one original call + one retry


def call_gemini(image_bytes: bytes, mime_type: str = "image/jpeg") -> ModelResult:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set")

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    prompt = BASE_PROMPT
    last_raw = ""
    last_error = ""

    for attempt in range(1, MAX_ATTEMPTS + 1):
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                prompt,
            ],
        )
        last_raw = response.text or ""
        try:
            dish_entry = parse_dish_entry(last_raw)
            return ModelResult(
                model_name=f"gemini:{GEMINI_MODEL}",
                dish_entry=dish_entry,
                raw_response=last_raw,
                parse_attempts=attempt,
                succeeded=True,
            )
        except DishParseError as e:
            last_error = str(e)
            prompt = build_retry_prompt(BASE_PROMPT, last_error)

    return ModelResult(
        model_name=f"gemini:{GEMINI_MODEL}",
        dish_entry=None,
        raw_response=last_raw,
        parse_attempts=MAX_ATTEMPTS,
        succeeded=False,
        error=last_error,
    )


def call_groq(image_bytes: bytes, mime_type: str = "image/jpeg") -> ModelResult:
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set")

    from groq import Groq

    client = Groq(api_key=api_key)
    prompt = BASE_PROMPT
    last_raw = ""
    last_error = ""
    b64_image = base64.b64encode(image_bytes).decode("utf-8")

    for attempt in range(1, MAX_ATTEMPTS + 1):
        completion = client.chat.completions.create(
            model=GROQ_VISION_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime_type};base64,{b64_image}"},
                        },
                    ],
                }
            ],
        )
        last_raw = completion.choices[0].message.content or ""
        try:
            dish_entry = parse_dish_entry(last_raw)
            return ModelResult(
                model_name=f"groq:{GROQ_VISION_MODEL}",
                dish_entry=dish_entry,
                raw_response=last_raw,
                parse_attempts=attempt,
                succeeded=True,
            )
        except DishParseError as e:
            last_error = str(e)
            prompt = build_retry_prompt(BASE_PROMPT, last_error)

    return ModelResult(
        model_name=f"groq:{GROQ_VISION_MODEL}",
        dish_entry=None,
        raw_response=last_raw,
        parse_attempts=MAX_ATTEMPTS,
        succeeded=False,
        error=last_error,
    )