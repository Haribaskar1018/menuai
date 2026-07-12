"""
Compares each model's predictions against your hand-labeled ground truth,
and reports per-model accuracy: exact name match rate, allergen recall,
and average price band overlap.

Usage:
    python score_against_ground_truth.py batch_results.json ground_truth.json
"""
from __future__ import annotations

import json
import sys

from scoring import name_similarity, price_band_overlap

# A name counts as a "close match" (not exact, but recognizably the same dish)
# above this similarity score. Purely for reporting nuance, not used elsewhere.
CLOSE_MATCH_THRESHOLD = 0.6


def allergen_recall(predicted: list[str], true_allergens: list[str]) -> float:
    """
    Recall = of the allergens that ARE actually present, how many did the
    model catch? This matters more than precision here — missing a real
    allergen is dangerous, flagging one extra "just in case" is just annoying.
    """
    true_set = set(a.lower() for a in true_allergens)
    pred_set = set(a.lower() for a in predicted)
    if not true_set:
        return 1.0  # no real allergens to miss = perfect recall by definition
    return len(true_set & pred_set) / len(true_set)


def score_model(predictions: dict, ground_truth: dict) -> dict:
    """
    predictions:   {filename: {"name":..., "price_band_inr":..., "allergens":...}}
    ground_truth:  same shape, but hand-labeled correct answers
    """
    exact_name_matches = 0
    close_name_matches = 0
    recalls = []
    price_overlaps = []
    total = 0

    for filename, truth in ground_truth.items():
        if filename not in predictions:
            continue  # model failed on this photo entirely — skip, don't penalize the average
        pred = predictions[filename]
        total += 1

        similarity = name_similarity(pred["name"], truth["name"])
        if pred["name"].strip().lower() == truth["name"].strip().lower():
            exact_name_matches += 1
        elif similarity >= CLOSE_MATCH_THRESHOLD:
            close_name_matches += 1

        recalls.append(allergen_recall(pred["allergens"], truth["allergens"]))

        overlap = price_band_overlap(tuple(pred["price_band_inr"]), tuple(truth["price_band_inr"]))
        price_overlaps.append(overlap)

    if total == 0:
        return {"total": 0}

    return {
        "total": total,
        "exact_name_match_pct": 100 * exact_name_matches / total,
        "close_name_match_pct": 100 * close_name_matches / total,
        "avg_allergen_recall_pct": 100 * sum(recalls) / len(recalls),
        "avg_price_overlap_pct": 100 * sum(price_overlaps) / len(price_overlaps),
    }


def main(results_path: str, ground_truth_path: str) -> None:
    with open(results_path, encoding="utf-8") as f:
        batch = json.load(f)
    with open(ground_truth_path, encoding="utf-8") as f:
        ground_truth = json.load(f)

    gemini_predictions = {}
    groq_predictions = {}

    for item in batch:
        filename = item["filename"]
        result = item["result"]
        if result is None:
            continue

        gemini_entry = result["gemini_result"].get("dish_entry")
        if gemini_entry:
            gemini_predictions[filename] = gemini_entry

        groq_entry = result["groq_result"].get("dish_entry")
        if groq_entry:
            groq_predictions[filename] = groq_entry

    gemini_scores = score_model(gemini_predictions, ground_truth)
    groq_scores = score_model(groq_predictions, ground_truth)

    print(f"Evaluated against {len(ground_truth)} hand-labeled dishes\n")

    for label, scores in [("Gemini 2.5 Flash", gemini_scores), ("Groq (Qwen)", groq_scores)]:
        print(f"--- {label} ---")
        if scores["total"] == 0:
            print("  No valid predictions to score.\n")
            continue
        print(f"  Exact name match:     {scores['exact_name_match_pct']:.0f}%")
        print(f"  Close name match:     {scores['close_name_match_pct']:.0f}%")
        print(f"  Avg allergen recall:  {scores['avg_allergen_recall_pct']:.0f}%")
        print(f"  Avg price overlap:    {scores['avg_price_overlap_pct']:.0f}%")
        print()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python score_against_ground_truth.py batch_results.json ground_truth.json")
        sys.exit(1)

    main(sys.argv[1], sys.argv[2])