from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field, field_validator

ALLOWED_ALLERGENS = {
    "nuts", "peanuts", "dairy", "gluten", "egg", "soy",
    "shellfish", "fish", "sesame", "mustard", "none",
}
ALLOWED_PORTIONS = {"small", "medium", "large"}


class DishEntry(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description_en: str = Field(..., min_length=1, max_length=500)
    description_ta: str = Field(..., min_length=1, max_length=500)
    description_hi: str = Field(..., min_length=1, max_length=500)
    price_band_inr: tuple[int, int]
    allergens: list[str] = Field(default_factory=list)
    portion_size: str

    @field_validator("price_band_inr")
    @classmethod
    def price_band_must_be_ordered_and_positive(cls, v):
        low, high = v
        if low < 0 or high < 0:
            raise ValueError("price band values must be non-negative")
        if low > high:
            raise ValueError("price band low must be <= high")
        return (low, high)

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, v):
        normalized = [a.strip().lower() for a in v if a.strip()]
        for a in normalized:
            if a not in ALLOWED_ALLERGENS:
                raise ValueError(f"allergen '{a}' not allowed: {sorted(ALLOWED_ALLERGENS)}")
        return normalized

    @field_validator("portion_size")
    @classmethod
    def normalize_portion(cls, v):
        normalized = v.strip().lower()
        return normalized if normalized in ALLOWED_PORTIONS else v.strip()


class ModelResult(BaseModel):
    model_name: str
    dish_entry: Optional[DishEntry] = None
    raw_response: str = ""
    parse_attempts: int = 1
    succeeded: bool = True
    error: Optional[str] = None


class ComparisonResult(BaseModel):
    gemini_result: ModelResult
    groq_result: ModelResult
    agreement_score: float = Field(..., ge=0.0, le=1.0)
    needs_review: bool
    final_entry: Optional[DishEntry] = None
    review_reason: Optional[str] = None
