# ============================================================
# store.py — In-Memory Data Store for NutriAI
# ============================================================
# No database is used. All data lives here for the duration of
# the Flask server process. Restarting the server resets everything.
#
# Meal storage design:
#   meal_logs is a dict keyed by ISO date string ("YYYY-MM-DD").
#   Each value is a list of meal dicts logged on that day.
#   A new key is created automatically when a meal is saved on a
#   date that doesn't yet have an entry — no manual reset needed.
#   Previous days remain accessible until the server stops.
# ============================================================

import datetime

# ── User profile ─────────────────────────────────────────────
# Populated by POST /save-profile
user_profile: dict = {
    "name": "",
    "age": 0,
    "gender": "",
    "height": 0,
    "weight": 0,
    "activity": "",
    "goal": "",
}

# ── Meal logs (date-keyed) ────────────────────────────────────
# Shape: {"YYYY-MM-DD": [meal_dict, ...], ...}
# Never mutate this directly from routes — use the helpers below.
meal_logs: dict = {}

# ── Chat history ──────────────────────────────────────────────
# Shape: [{"message": str, "reply": str}, ...]
chat_history: list = []


# ─────────────────────────────────────────────────────────────
# Date helpers
# ─────────────────────────────────────────────────────────────

def today_key() -> str:
    """Return today's date as 'YYYY-MM-DD'. Called fresh each time
    so the backend automatically transitions at midnight."""
    return datetime.date.today().isoformat()


def date_key(offset_days: int = 0) -> str:
    """Return an ISO date string offset_days before today (0 = today)."""
    return (datetime.date.today() - datetime.timedelta(days=offset_days)).isoformat()


# ─────────────────────────────────────────────────────────────
# Meal helpers
# ─────────────────────────────────────────────────────────────

def get_meals_for_date(date_string: str) -> list:
    """Return the list of meals logged on date_string, or [] if none."""
    return meal_logs.get(date_string, [])


def get_today_meals() -> list:
    """Return meals logged today only."""
    return get_meals_for_date(today_key())


def append_meal(meal: dict) -> None:
    """Append a meal to today's date bucket, creating it if needed."""
    key = today_key()
    if key not in meal_logs:
        meal_logs[key] = []
    meal_logs[key].append(meal)


def get_last_n_days(n: int = 7) -> list:
    """Return a list of (date_string, meals_list) tuples for the last
    n calendar days (today included), ordered newest-first.
    Days with no meals return an empty list — they still count toward
    the weekly average so a zero-intake day is not ignored."""
    return [
        (date_key(i), get_meals_for_date(date_key(i)))
        for i in range(n)
    ]
