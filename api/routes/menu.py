"""
Add to a NEW file: api/routes/menu.py
"""
from fastapi import APIRouter

from api.supabase_client import supabase

router = APIRouter(prefix="/menu", tags=["menu"])


@router.get("/{restaurant_id}")
def get_public_menu(restaurant_id: str):
    """
    Public-facing menu view — no authentication required.
    Only returns dishes with status='published'.

    Uses `supabase` (anon key), not `supabase_admin`, deliberately: this is
    the one endpoint where we actually want Row Level Security to apply,
    since your "Anyone can view published dishes" policy already restricts
    this to exactly the right rows — no need to duplicate that logic in
    Python when the database already enforces it correctly.
    """
    result = (
        supabase.table("dishes")
        .select("id, name, description_en, description_ta, description_hi, price_low, price_high, allergens, portion_size, photo_url")
        .eq("restaurant_id", restaurant_id)
        .eq("status", "published")
        .execute()
    )
    return result.data