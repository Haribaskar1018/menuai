"""
Two Supabase clients, for two different trust levels.

- `supabase` (anon key): respects Row Level Security. Use this for anything
  where a specific logged-in user's permissions should apply.

- `supabase_admin` (service_role key): BYPASSES Row Level Security entirely.
  Only ever used by trusted backend code — never expose this key to a
  frontend/browser. Since we haven't wired up real per-request user auth yet,
  our backend endpoints use this for writes, and are responsible for their
  own authorization checks in code instead of relying on RLS.
"""
import os
from supabase import create_client, Client

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY")
SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")

if not SUPABASE_URL or not SUPABASE_ANON_KEY:
    raise RuntimeError("SUPABASE_URL and SUPABASE_ANON_KEY must be set in .env")

if not SUPABASE_SERVICE_ROLE_KEY:
    raise RuntimeError("SUPABASE_SERVICE_ROLE_KEY must be set in .env")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
supabase_admin: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)