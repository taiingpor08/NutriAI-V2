# ============================================================
# config.py — NutriAI Configuration
# ============================================================
# All values are loaded from .env via python-dotenv.
# No credentials are hardcoded here.
# ============================================================

import os
from dotenv import load_dotenv

# Load .env from the project root (same directory as this file)
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

# ── Supabase ──────────────────────────────────────────────────
SUPABASE_URL             = os.environ.get("SUPABASE_URL", "")
SUPABASE_ANON_KEY        = os.environ.get("SUPABASE_ANON_KEY", "")
SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")

# ── Database ──────────────────────────────────────────────────
DATABASE_URL = os.environ.get("DATABASE_URL", "")

# ── Flask ─────────────────────────────────────────────────────
SECRET_KEY = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-in-production")

# ── Gemini AI ─────────────────────────────────────────────────
# ACTION REQUIRED if not in .env: set GEMINI_API_KEY in your .env file.
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "YOUR_GEMINI_API_KEY")
GEMINI_MODEL   = "gemini-1.5-flash"
