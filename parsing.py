import json, re
from pydantic import ValidationError
from schemas import DishEntry

_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)
_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)
class DishParseError(Exception):
    def __init__(self, message, raw_text):
        super().__init__(message)
        self.raw_text = raw_text

def strip_markdown_fence(text: str) -> str:
    # Some reasoning models (like Qwen) emit a <think>...</think> block before
    # the real answer, even when told to return only JSON. Strip it first.
    text = _THINK_RE.sub("", text).strip()

    match = _FENCE_RE.search(text)
    return match.group(1).strip() if match else text.strip()

def parse_dish_entry(raw_text: str) -> DishEntry:
    cleaned = strip_markdown_fence(raw_text)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise DishParseError(f"invalid JSON: {e}", raw_text) from e

    if isinstance(data, list):
        if len(data) == 1:
            data = data[0]
        else:
            raise DishParseError(f"expected one object, got list of {len(data)}", raw_text)

    if isinstance(data, dict) and isinstance(data.get("price_band_inr"), list):
        data["price_band_inr"] = tuple(data["price_band_inr"])

    try:
        return DishEntry.model_validate(data)
    except ValidationError as e:
        raise DishParseError(f"schema validation failed: {e}", raw_text) from e