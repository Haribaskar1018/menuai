"""
Debug helper: prints predicted vs ground-truth price bands side by side,
so you can see exactly where price_band_hit_rate is failing and why.
"""
import json
from scoring import price_band_overlap

with open("batch_results.json", encoding="utf-8") as f:
    batch = json.load(f)
with open("ground_truth.json", encoding="utf-8") as f:
    ground_truth = json.load(f)

for item in batch:
    filename = item["filename"]
    result = item["result"]
    if result is None or filename not in ground_truth:
        continue

    truth_price = tuple(ground_truth[filename]["price_band_inr"])
    gemini_entry = result["gemini_result"].get("dish_entry")
    groq_entry = result["groq_result"].get("dish_entry")

    print(f"{filename}")
    print(f"  Ground truth: {truth_price}")
    if gemini_entry:
        g_price = tuple(gemini_entry["price_band_inr"])
        overlap = price_band_overlap(g_price, truth_price)
        print(f"  Gemini:       {g_price}  -> overlap={overlap:.2f}")
    if groq_entry:
        q_price = tuple(groq_entry["price_band_inr"])
        overlap = price_band_overlap(q_price, truth_price)
        print(f"  Groq:         {q_price}  -> overlap={overlap:.2f}")
    print()