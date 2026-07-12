import mimetypes
import sys

from clients import call_gemini, call_groq
from schemas import ComparisonResult, ModelResult
from scoring import CONFIDENCE_THRESHOLD, compute_agreement, needs_review


def _guess_mime_type(path: str) -> str:
    mime_type, _ = mimetypes.guess_type(path)
    return mime_type or "image/jpeg"

def generate_menu_entry(
    image_path: str,
    threshold: float = CONFIDENCE_THRESHOLD,
) -> ComparisonResult:
    """Run the full dual-model pipeline against a photo already saved on disk."""
    with open(image_path, "rb") as f:
        image_bytes = f.read()
    mime_type = _guess_mime_type(image_path)
    return generate_menu_entry_from_bytes(image_bytes, mime_type, threshold)


def generate_menu_entry_from_bytes(
    image_bytes: bytes,
    mime_type: str = "image/jpeg",
    threshold: float = CONFIDENCE_THRESHOLD,
) -> ComparisonResult:
    """Run the full dual-model pipeline against photo bytes already in memory
    (used by the API, where an uploaded photo never touches local disk)."""
    gemini_result = call_gemini(image_bytes, mime_type)
    groq_result = call_groq(image_bytes, mime_type)
    return compare_results(gemini_result, groq_result, threshold)
def compare_results(gemini_result: ModelResult, groq_result: ModelResult, threshold: float = CONFIDENCE_THRESHOLD) -> ComparisonResult:
    if not gemini_result.succeeded or not groq_result.succeeded:
        failed = []
        if not gemini_result.succeeded:
            failed.append(gemini_result.model_name)
        if not groq_result.succeeded:
            failed.append(groq_result.model_name)
        return ComparisonResult(
            gemini_result=gemini_result,
            groq_result=groq_result,
            agreement_score=0.0,
            needs_review=True,
            final_entry=None,
            review_reason=f"model call failed for: {', '.join(failed)}",
        )

    score = compute_agreement(gemini_result.dish_entry, groq_result.dish_entry)
    review = needs_review(score, threshold)

    return ComparisonResult(
        gemini_result=gemini_result,
        groq_result=groq_result,
        agreement_score=score,
        needs_review=review,
        final_entry=gemini_result.dish_entry if not review else None,
        review_reason=None if not review else f"agreement {score:.2f} below threshold {threshold}",
    )
if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python menuai_pipeline.py path/to/dish.jpg")
        sys.exit(1)

    result = generate_menu_entry(sys.argv[1])
    print(result.model_dump_json(indent=2))
