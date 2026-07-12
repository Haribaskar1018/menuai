import pytest
from pydantic import ValidationError

from menuai_pipeline import compare_results
from parsing import DishParseError, parse_dish_entry, strip_markdown_fence
from schemas import DishEntry, ModelResult
from scoring import (
    allergen_jaccard,
    compute_agreement,
    name_similarity,
    needs_review,
    price_band_overlap,
)

GOOD_DISH_JSON = """{
  "name": "Chicken Chettinad",
  "description_en": "A fiery, aromatic Tamil Nadu chicken curry.",
  "description_ta": "காரமான செட்டிநாடு கோழி குழம்பு.",
  "description_hi": "तीखी चेट्टिनाड चिकन करी।",
  "price_band_inr": [220, 280],
  "allergens": ["dairy"],
  "portion_size": "medium"
}"""


def make_entry(**overrides) -> DishEntry:
    base = dict(
        name="Chicken Chettinad",
        description_en="A fiery Tamil Nadu curry.",
        description_ta="காரமான குழம்பு.",
        description_hi="तीखी करी।",
        price_band_inr=(220, 280),
        allergens=["dairy"],
        portion_size="medium",
    )
    base.update(overrides)
    return DishEntry(**base)


class TestDishEntrySchema:
    def test_valid_entry_constructs(self):
        entry = make_entry()
        assert entry.name == "Chicken Chettinad"
        assert entry.price_band_inr == (220, 280)

    def test_price_band_low_greater_than_high_rejected(self):
        with pytest.raises(ValidationError):
            make_entry(price_band_inr=(300, 100))

    def test_negative_price_rejected(self):
        with pytest.raises(ValidationError):
            make_entry(price_band_inr=(-10, 100))

    def test_unknown_allergen_rejected(self):
        with pytest.raises(ValidationError):
            make_entry(allergens=["durian"])

    def test_allergens_normalized_to_lowercase(self):
        entry = make_entry(allergens=["DAIRY", " Nuts "])
        assert entry.allergens == ["dairy", "nuts"]

    def test_empty_name_rejected(self):
        with pytest.raises(ValidationError):
            make_entry(name="")

    def test_none_allergen_allowed(self):
        entry = make_entry(allergens=["none"])
        assert entry.allergens == ["none"]

    def test_free_text_portion_size_allowed(self):
        entry = make_entry(portion_size="2-piece platter")
        assert entry.portion_size == "2-piece platter"


class TestParsing:
    def test_strip_markdown_fence_with_json_tag(self):
        fenced = f"```json\n{GOOD_DISH_JSON}\n```"
        assert strip_markdown_fence(fenced) == GOOD_DISH_JSON.strip()

    def test_strip_markdown_fence_without_tag(self):
        fenced = f"```\n{GOOD_DISH_JSON}\n```"
        assert strip_markdown_fence(fenced) == GOOD_DISH_JSON.strip()

    def test_strip_markdown_fence_no_fence_passthrough(self):
        assert strip_markdown_fence(GOOD_DISH_JSON) == GOOD_DISH_JSON.strip()

    def test_parse_valid_json_returns_dish_entry(self):
        entry = parse_dish_entry(GOOD_DISH_JSON)
        assert isinstance(entry, DishEntry)
        assert entry.name == "Chicken Chettinad"

    def test_parse_fenced_json_returns_dish_entry(self):
        fenced = f"```json\n{GOOD_DISH_JSON}\n```"
        entry = parse_dish_entry(fenced)
        assert entry.name == "Chicken Chettinad"

    def test_parse_malformed_json_raises_dish_parse_error(self):
        with pytest.raises(DishParseError):
            parse_dish_entry("{not valid json at all")

    def test_parse_schema_violation_raises_dish_parse_error(self):
        bad = GOOD_DISH_JSON.replace('"allergens": ["dairy"]', '"allergens": ["durian"]')
        with pytest.raises(DishParseError):
            parse_dish_entry(bad)

    def test_parse_price_band_as_list_normalized_to_tuple(self):
        entry = parse_dish_entry(GOOD_DISH_JSON)
        assert entry.price_band_inr == (220, 280)

    def test_parse_single_item_list_wrapper_unwrapped(self):
        wrapped = f"[{GOOD_DISH_JSON}]"
        entry = parse_dish_entry(wrapped)
        assert entry.name == "Chicken Chettinad"

    def test_parse_multi_item_list_raises(self):
        wrapped = f"[{GOOD_DISH_JSON}, {GOOD_DISH_JSON}]"
        with pytest.raises(DishParseError):
            parse_dish_entry(wrapped)


class TestScoring:
    def test_name_similarity_identical(self):
        assert name_similarity("Chicken Chettinad", "Chicken Chettinad") == 1.0

    def test_name_similarity_case_insensitive(self):
        assert name_similarity("chicken chettinad", "CHICKEN CHETTINAD") == 1.0

    def test_name_similarity_completely_different(self):
        assert name_similarity("Chicken Chettinad", "Gulab Jamun") < 0.4

    def test_allergen_jaccard_identical_sets(self):
        assert allergen_jaccard(["dairy", "nuts"], ["nuts", "dairy"]) == 1.0

    def test_allergen_jaccard_both_empty_is_full_agreement(self):
        assert allergen_jaccard([], []) == 1.0

    def test_allergen_jaccard_disjoint_sets(self):
        assert allergen_jaccard(["dairy"], ["gluten"]) == 0.0

    def test_allergen_jaccard_partial_overlap(self):
        assert allergen_jaccard(["dairy", "nuts"], ["dairy", "gluten"]) == pytest.approx(1 / 3)

    def test_price_band_overlap_identical(self):
        assert price_band_overlap((100, 200), (100, 200)) == 1.0

    def test_price_band_overlap_no_overlap(self):
        assert price_band_overlap((100, 150), (300, 350)) == 0.0

    def test_price_band_overlap_partial(self):
        assert price_band_overlap((100, 200), (150, 250)) == pytest.approx(50 / 150)

    def test_price_band_overlap_same_single_point(self):
        assert price_band_overlap((150, 150), (150, 150)) == 1.0

    def test_price_band_overlap_different_single_points(self):
        assert price_band_overlap((100, 100), (200, 200)) == 0.0

    def test_compute_agreement_identical_entries_is_one(self):
        a = make_entry()
        b = make_entry()
        assert compute_agreement(a, b) == pytest.approx(1.0)

    def test_compute_agreement_weights_sum_correctly(self):
        a = make_entry(name="Chicken Chettinad", allergens=["dairy"], price_band_inr=(200, 300))
        b = make_entry(name="Mutton Chettinad", allergens=["gluten"], price_band_inr=(500, 600))
        score = compute_agreement(a, b)
        assert 0.0 <= score < 0.5

    def test_needs_review_below_threshold(self):
        assert needs_review(0.5, threshold=0.7) is True

    def test_needs_review_at_or_above_threshold(self):
        assert needs_review(0.7, threshold=0.7) is False
        assert needs_review(0.9, threshold=0.7) is False


class TestCompareResults:
    def test_high_agreement_auto_approves(self):
        entry = make_entry()
        gemini = ModelResult(model_name="gemini:test", dish_entry=entry, succeeded=True)
        groq = ModelResult(model_name="groq:test", dish_entry=entry, succeeded=True)

        result = compare_results(gemini, groq, threshold=0.7)

        assert result.needs_review is False
        assert result.final_entry == entry
        assert result.agreement_score == pytest.approx(1.0)

    def test_low_agreement_flags_for_review(self):
        gemini_entry = make_entry(name="Chicken Chettinad", allergens=["dairy"])
        groq_entry = make_entry(name="Gulab Jamun", allergens=["gluten"], price_band_inr=(50, 80))
        gemini = ModelResult(model_name="gemini:test", dish_entry=gemini_entry, succeeded=True)
        groq = ModelResult(model_name="groq:test", dish_entry=groq_entry, succeeded=True)

        result = compare_results(gemini, groq, threshold=0.7)

        assert result.needs_review is True
        assert result.final_entry is None
        assert result.review_reason is not None

    def test_model_failure_forces_review(self):
        entry = make_entry()
        gemini = ModelResult(model_name="gemini:test", dish_entry=entry, succeeded=True)
        groq = ModelResult(
            model_name="groq:test", dish_entry=None, succeeded=False, error="malformed JSON"
        )

        result = compare_results(gemini, groq, threshold=0.7)

        assert result.needs_review is True
        assert result.final_entry is None
        assert "groq:test" in result.review_reason