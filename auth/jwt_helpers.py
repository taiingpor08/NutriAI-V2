# ============================================================
# auth/jwt_helpers.py — JWT Verification & Route Protection
# ============================================================
# Supabase issues RS256 JWTs. We verify them using Supabase's
# JWKS endpoint so we never need to hardcode the signing secret.
#
# Usage:
#   @require_auth
#   def my_route():
#       user_id = g.user_id   # UUID string of the logged-in user
# ============================================================

import functools
import requests
from functools import lru_cache

from flask import request, jsonify, g
from jose import jwt, JWTError, ExpiredSignatureError

from config import SUPABASE_URL


# ── JWKS fetching ─────────────────────────────────────────────
@lru_cache(maxsize=1)
def _get_jwks() -> dict:
    """Fetch Supabase's public JWKS (cached for the process lifetime)."""
    url = f"{SUPABASE_URL}/auth/v1/jwks"
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    return resp.json()


def _extract_bearer(auth_header: str) -> str:
    """Strip 'Bearer ' prefix from an Authorization header value."""
    if not auth_header or not auth_header.startswith("Bearer "):
        raise ValueError("Missing or malformed Authorization header.")
    return auth_header[len("Bearer "):]


def verify_jwt(token: str) -> dict:
    """Verify a Supabase JWT and return its decoded payload.

    Raises:
        ExpiredSignatureError — token has expired
        JWTError              — token is invalid / tampered
        Exception             — JWKS fetch failed or misconfiguration
    """
    if not SUPABASE_URL or "YOUR_PROJECT" in SUPABASE_URL:
        raise RuntimeError("SUPABASE_URL is not configured.")

    jwks = _get_jwks()
    # jose automatically selects the right key via the token's 'kid' header
    payload = jwt.decode(
        token,
        jwks,
        algorithms=["RS256"],
        options={"verify_aud": False},  # Supabase doesn't always include aud
    )
    return payload


# ── Route decorator ───────────────────────────────────────────
def require_auth(f):
    """Decorator that verifies the Bearer JWT on every request.

    On success:  sets g.user_id (str UUID) and g.user_payload (dict)
    On failure:  returns a JSON error with an appropriate HTTP status
    """
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        try:
            token   = _extract_bearer(auth_header)
            payload = verify_jwt(token)
        except ExpiredSignatureError:
            return jsonify({"error": "Token expired. Please log in again."}), 401
        except (JWTError, ValueError) as e:
            return jsonify({"error": f"Invalid token: {e}"}), 401
        except RuntimeError as e:
            return jsonify({"error": str(e)}), 503
        except Exception as e:
            return jsonify({"error": f"Authentication error: {e}"}), 500

        # Make user identity available to the route
        g.user_id      = payload.get("sub")   # Supabase user UUID
        g.user_payload = payload
        return f(*args, **kwargs)

    return decorated


def get_current_user_id() -> str | None:
    """Return the authenticated user's UUID from Flask g, or None."""
    return getattr(g, "user_id", None)
