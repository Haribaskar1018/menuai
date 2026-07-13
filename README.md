# MenuAI
**Live demo:** https://menuai-snowy.vercel.app
**API docs:** https://menuai-api.onrender.com/docs

*Note: the backend is on Render's free tier and spins down after 15 minutes of inactivity — the first request after a period of inactivity may take 30-50 seconds to respond.*

A photo of a dish in, a complete structured menu entry out — generated and cross-checked by two independent vision models, then published through a real admin dashboard and a customer-facing public menu.

## What it does

A restaurant owner photographs a dish. The pipeline sends that photo to two vision models — **Gemini 2.5 Flash** (proprietary) and an **open-weight model on Groq** (Qwen3.6-27B) — and asks both, independently, for the same structured output: dish name, descriptions in English/Tamil/Hindi, a price band in INR, allergen tags, and portion size.

The two models' answers are compared using a weighted agreement score. Dishes where the models agree are auto-approved; dishes where they diverge are flagged for the owner to manually resolve, side by side, in a real admin dashboard.

**Core principle:** never trust a single model's output blindly — measure agreement, make disagreement visible, and let a human resolve genuine ambiguity.

## Architecture
| Layer | Choice |
|---|---|
| Vision Model A | Gemini 2.5 Flash (free tier) |
| Vision Model B | Qwen3.6-27B via Groq (free tier, open-weight) |
| Backend | FastAPI, Supabase (Postgres + Row Level Security + Storage) |
| Frontend | Next.js + TypeScript + Tailwind |
| Validation | Pydantic schemas, retry-on-failure |
| Testing | pytest, 37 tests, CI via GitHub Actions |

## Screenshots

*(Add screenshots here: admin upload flow, dish review with confidence badge, public menu page)*

## Setup

**Backend:**
```bash
pip install -r requirements.txt --break-system-packages
cp .env.example .env   # fill in your own keys, never commit this file
uvicorn api.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

Free API keys (no credit card required):
- Gemini: https://aistudio.google.com/apikey
- Groq: https://console.groq.com/keys
- Supabase: https://supabase.com

Run the test suite (no live API keys needed — tests logic, not real calls):
```bash
pytest test_menuai_pipeline.py -v
```

**Docker (backend only):**
```bash
docker build -t menuai-api .
docker run -p 8000:8000 --env-file .env menuai-api
```

## Evaluation

Hand-labeled ground truth (correct name, price band, allergens) for 8 dish photos spanning curries, breads, rice dishes, and desserts, scored against both models.

| Metric | Gemini 2.5 Flash | Groq (Qwen3.6-27B) |
|---|---|---|
| Exact name match | 88% | 50% |
| Close name match | 0% | 12% |
| Avg. allergen recall | 100% | 100% |
| Avg. price-band overlap | 25% | 14% |

**Sample size note:** 8 photos validates the pipeline end-to-end and surfaces real failure patterns, but is too small for firm model-superiority claims — a proper calibration would need 50-100+ labeled photos.

### What the eval surfaced

- **Both models systematically overestimated prices** relative to local (Tamil Nadu, casual-dining) ground truth. Adding a regional pricing hint to the prompt improved overlap on 6 of 8 dishes, but had **zero effect on naan** — likely because international Indian-restaurant pricing dominates both models' training data for that specific dish strongly enough to resist a single prompt hint.
- **Agreement between models does not imply accuracy.** After the prompt fix, inter-model agreement rose (fewer dishes flagged) while ground-truth accuracy barely moved — both models converged toward a similar, still-incorrect price range.
- **Composite dishes disagree more than single-component dishes.** Biryani, butter chicken, dal makhani (mixed ingredients) consistently scored lower agreement than naan, palak paneer, jalebi (visually simpler, more standardized).
- One case (gulab jamun vs. rasmalai) showed the models disagreeing on the dish's fundamental identity, not just details — exactly the high-stakes disagreement the confidence system exists to catch.
- **Qwen (Groq) produced fluent English and Tamil, but frequently ungrammatical Hindi** — a language-specific weakness worth flagging separately from identification/pricing accuracy. When agreement is high, Gemini's answer is authoritative for the saved dish, so this weakness doesn't reach the published menu in the auto-approved path.

## Known limitations

- Price calibration likely needs a correction layer trained on local pricing data, rather than prompt engineering alone.
- Groq's open-weight vision model lineup changes with short notice; check https://console.groq.com/docs/vision before relying on the current model.
- The confidence threshold (0.7) and name/allergen/price weighting (50/30/20) are starting points, not fully calibrated — see Evaluation above.
- **Authentication is not yet implemented.** The restaurant ID is currently hardcoded in the frontend rather than derived from a logged-in owner's session. Backend writes use Supabase's `service_role` key (bypassing Row Level Security) with the backend code itself responsible for authorization, rather than relying on RLS per-request — a deliberate, documented tradeoff pending real magic-link auth. The one endpoint that reads via the anon key + RLS is the public menu view, where RLS already enforces the correct "published dishes only" boundary.

## Roadmap (deferred from this build)

- Real magic-link authentication, replacing the hardcoded restaurant ID and enabling proper per-owner RLS enforcement
- Voice-based menu search for customers
- Competitor price scraping (Zomato/Swiggy) for pricing calibration
- WhatsApp-based analytics reports for owners
- Seasonal menu suggestions
- A price-correction layer trained on local restaurant data

## Tech stack

Python, FastAPI, Pydantic, Gemini 2.5 Flash, Groq API, Supabase (Postgres + Storage + Auth), Next.js, TypeScript, Tailwind CSS, pytest, GitHub Actions, Docker.