"""
Endpoints for uploading, listing, editing, and publishing dishes.
"""
import uuid
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from api.supabase_client import supabase, supabase_admin
from menuai_pipeline import generate_menu_entry_from_bytes

router = APIRouter(prefix="/dishes", tags=["dishes"])


@router.post("/upload")
async def upload_dish(
    restaurant_id: str = Form(...),
    photo: UploadFile = File(...),
):
    """
    Accepts a dish photo + restaurant_id, runs the AI pipeline,
    stores the photo in Supabase Storage, and saves the result
    as a draft (or needs_review) row in the dishes table.
    """
    # Step 1: read the uploaded photo into memory
    image_bytes = await photo.read()
    mime_type = photo.content_type or "image/jpeg"

    # Step 2: upload the photo to Supabase Storage under a unique filename,
    # so two owners uploading "dish.jpg" at the same time never collide
    file_extension = photo.filename.split(".")[-1] if "." in photo.filename else "jpg"
    storage_path = f"{restaurant_id}/{uuid.uuid4()}.{file_extension}"

    supabase_admin.storage.from_("dish-photos").upload(
        storage_path,
        image_bytes,
        {"content-type": mime_type},
    )
    photo_url = supabase_admin.storage.from_("dish-photos").get_public_url(storage_path)

    # Step 3: run the Day 1 pipeline against the photo bytes
    try:
        comparison = generate_menu_entry_from_bytes(image_bytes, mime_type)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"AI pipeline failed: {e}")

    # Step 4: decide what to save — auto-approved dishes get Gemini's answer,
    # flagged dishes still get saved as a draft using Gemini's answer as a
    # starting point, so the owner has something to edit rather than a blank form
    entry = comparison.final_entry or comparison.gemini_result.dish_entry
    if entry is None:
        raise HTTPException(status_code=502, detail="Both models failed to produce a valid result")

    status = "draft" if not comparison.needs_review else "needs_review"

    # Step 5: insert the dish row into Postgres
    result = supabase_admin.table("dishes").insert({
        "restaurant_id": restaurant_id,
        "photo_url": photo_url,
        "name": entry.name,
        "description_en": entry.description_en,
        "description_ta": entry.description_ta,
        "description_hi": entry.description_hi,
        "price_low": entry.price_band_inr[0],
        "price_high": entry.price_band_inr[1],
        "allergens": entry.allergens,
        "portion_size": entry.portion_size,
        "agreement_score": comparison.agreement_score,
        "status": status,
    }).execute()

    return {
        "dish": result.data[0],
        "needs_review": comparison.needs_review,
        "gemini_result": comparison.gemini_result.dish_entry,
        "groq_result": comparison.groq_result.dish_entry,
    }


@router.get("/{restaurant_id}")
def list_dishes(restaurant_id: str):
    """List all dishes (draft, needs_review, published) for a restaurant."""
    result = supabase_admin.table("dishes").select("*").eq("restaurant_id", restaurant_id).execute()
    return result.data


class DishUpdate(BaseModel):
    """
    All fields optional — the owner might only want to fix the price,
    not retype every field. Only fields actually sent get updated.
    """
    name: Optional[str] = None
    description_en: Optional[str] = None
    description_ta: Optional[str] = None
    description_hi: Optional[str] = None
    price_low: Optional[int] = None
    price_high: Optional[int] = None
    allergens: Optional[list[str]] = None
    portion_size: Optional[str] = None


@router.patch("/{dish_id}")
def update_dish(dish_id: str, updates: DishUpdate):
    """Owner edits one or more fields of a draft/needs_review dish."""
    # exclude_unset=True means: only include fields the caller actually sent,
    # not every field defaulting to None (which would wipe out untouched fields)
    update_data = updates.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(status_code=400, detail="No fields provided to update")

    if "price_low" in update_data and "price_high" in update_data:
        if update_data["price_low"] > update_data["price_high"]:
            raise HTTPException(status_code=400, detail="price_low must be <= price_high")

    result = supabase_admin.table("dishes").update(update_data).eq("id", dish_id).execute()

    if not result.data:
        raise HTTPException(status_code=404, detail="Dish not found")

    return result.data[0]
@router.post("/{dish_id}/publish")
def publish_dish(dish_id: str):
    """Marks a dish as published, making it visible on the public menu."""
    result = (
        supabase_admin.table("dishes")
        .update({"status": "published"})
        .eq("id", dish_id)
        .execute()
    )

    if not result.data:
        raise HTTPException(status_code=404, detail="Dish not found")

    return result.data[0]