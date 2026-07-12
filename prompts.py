BASE_PROMPT = """You are a menu-writing assistant for Indian restaurants. Look at the photo of a single dish and return ONLY a JSON object (no markdown fences, no commentary) with this exact shape:

{
  "name": "string",
  "description_en": "string",
  "description_ta": "string",
  "description_hi": "string",
  "price_band_inr": [low_integer, high_integer],
  "allergens": ["nuts, peanuts, dairy, gluten, egg, soy, shellfish, fish, sesame, mustard, none"],
  "portion_size": "small, medium, or large"
}

Rules:
- - price_band_inr must be a realistic INR range for a casual/mid-range Indian restaurant (not fine dining), typically Tamil Nadu pricing, low <= high.
- allergens must only use the listed values.
- Return valid JSON only, no fences, no extra text.
"""

def build_retry_prompt(original_prompt: str, error_message: str) -> str:
    return (
        f"{original_prompt}\n\n"
        f"Your previous response didn't match the required format. "
        f"Here is the error: {error_message}\n"
        f"Please return only the corrected JSON object."
    )