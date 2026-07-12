from difflib import SequenceMatcher
from schemas import DishEntry

WEIGHT_NAME = 0.5
WEIGHT_ALLERGENS = 0.3
WEIGHT_PRICE = 0.2
CONFIDENCE_THRESHOLD = 0.7

def name_similarity(name_a, name_b) -> float:
    a, b = name_a.strip().lower(), name_b.strip().lower()
    if not a and not b: return 1.0
    if not a or not b: return 0.0
    return SequenceMatcher(None, a, b).ratio()

def allergen_jaccard(allergens_a, allergens_b) -> float:
    set_a, set_b = set(a.lower() for a in allergens_a), set(b.lower() for b in allergens_b)
    if not set_a and not set_b: return 1.0
    union = set_a | set_b
    return len(set_a & set_b) / len(union) if union else 1.0

def price_band_overlap(band_a, band_b) -> float:
    low_a, high_a = band_a
    low_b, high_b = band_b
    intersection = max(0, min(high_a, high_b) - max(low_a, low_b))
    union = max(high_a, high_b) - min(low_a, low_b)
    if union == 0:
        return 1.0 if low_a == low_b else 0.0
    return intersection / union

def compute_agreement(entry_a: DishEntry, entry_b: DishEntry) -> float:
    score = (
        WEIGHT_NAME * name_similarity(entry_a.name, entry_b.name)
        + WEIGHT_ALLERGENS * allergen_jaccard(entry_a.allergens, entry_b.allergens)
        + WEIGHT_PRICE * price_band_overlap(entry_a.price_band_inr, entry_b.price_band_inr)
    )
    return max(0.0, min(1.0, score))

def needs_review(agreement_score, threshold=CONFIDENCE_THRESHOLD) -> bool:
    return agreement_score < threshold