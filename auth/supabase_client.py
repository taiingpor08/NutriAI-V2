# ============================================================
# auth/supabase_client.py — Supabase Python Client
# ============================================================
# Provides two clients:
#   supabase_client — uses the ANON key (limited, public operations)
#   supabase_admin  — uses the SERVICE_ROLE key (bypasses RLS)
#                     NEVER expose this key to the browser.
# ============================================================

from supabase import create_client, Client
from config import SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY


def _make_client(key: str) -> Client | None:
    if not SUPABASE_URL or not key or "YOUR_PROJECT" in SUPABASE_URL:
        return None
    return create_client(SUPABASE_URL, key)


# Public client — used for auth operations initiated by the user
supabase_client: Client | None = _make_client(SUPABASE_ANON_KEY)

# Admin client — used server-side only (e.g. verifying tokens, admin queries)
supabase_admin: Client | None = _make_client(SUPABASE_SERVICE_ROLE_KEY)
