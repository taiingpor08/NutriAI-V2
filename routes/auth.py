# ============================================================
# routes/auth.py — Authentication Endpoints
# ============================================================
# These routes proxy Supabase Auth so the frontend only needs
# to talk to Flask. The service role key never leaves the server.
#
# POST /auth/signup   — create a new account
# POST /auth/login    — sign in and get JWT tokens
# POST /auth/logout   — invalidate the session
# GET  /auth/me       — return the current user (requires JWT)
# ============================================================

from flask import Blueprint, request, jsonify
from auth.supabase_client import supabase_client
from auth.jwt_helpers import require_auth, get_current_user_id
from supabase_auth.errors import AuthApiError

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _supabase_unavailable():
    return jsonify({"error": "Supabase is not configured. Set credentials in .env."}), 503


# ──────────────────────────────────────────────────────────────
# POST /auth/signup
# Body: {"email": "...", "password": "..."}
# ──────────────────────────────────────────────────────────────
@auth_bp.route("/signup", methods=["POST"])
def signup():
    if not supabase_client:
        return _supabase_unavailable()

    data     = request.get_json(silent=True) or {}
    email    = data.get("email", "").strip()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    try:
        res = supabase_client.auth.sign_up({"email": email, "password": password})
        user = res.user
        return jsonify({
            "message": "Account created. Check your email to confirm your address.",
            "user": {"id": str(user.id), "email": user.email},
        }), 201
    except AuthApiError as e:
        # e.g. "User already registered"
        return jsonify({"error": str(e.message)}), 409
    except Exception as e:
        return jsonify({"error": f"Signup failed: {e}"}), 500


# ──────────────────────────────────────────────────────────────
# POST /auth/login
# Body: {"email": "...", "password": "..."}
# Returns: {access_token, refresh_token, user}
# ──────────────────────────────────────────────────────────────
@auth_bp.route("/login", methods=["POST"])
def login():
    if not supabase_client:
        return _supabase_unavailable()

    data     = request.get_json(silent=True) or {}
    email    = data.get("email", "").strip()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    try:
        res     = supabase_client.auth.sign_in_with_password({"email": email, "password": password})
        session = res.session
        user    = res.user
        return jsonify({
            "access_token":  session.access_token,
            "refresh_token": session.refresh_token,
            "user": {"id": str(user.id), "email": user.email},
        })
    except AuthApiError as e:
        return jsonify({"error": str(e.message)}), 401
    except Exception as e:
        return jsonify({"error": f"Login failed: {e}"}), 500


# ──────────────────────────────────────────────────────────────
# POST /auth/logout
# Requires: Authorization: Bearer <access_token>
# ──────────────────────────────────────────────────────────────
@auth_bp.route("/logout", methods=["POST"])
@require_auth
def logout():
    if not supabase_client:
        return _supabase_unavailable()

    try:
        supabase_client.auth.sign_out()
        return jsonify({"message": "Logged out successfully."})
    except Exception as e:
        return jsonify({"error": f"Logout failed: {e}"}), 500


# ──────────────────────────────────────────────────────────────
# GET /auth/me
# Requires: Authorization: Bearer <access_token>
# Returns the authenticated user's identity.
# ──────────────────────────────────────────────────────────────
@auth_bp.route("/me", methods=["GET"])
@require_auth
def me():
    return jsonify({
        "user_id": get_current_user_id(),
        "email":   g_email(),
    })


def g_email():
    from flask import g
    payload = getattr(g, "user_payload", {})
    return payload.get("email") or payload.get("user_metadata", {}).get("email", "")
