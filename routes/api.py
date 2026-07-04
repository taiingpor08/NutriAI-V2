# ============================================================
# routes/api.py — Data & AI API Routes
# ============================================================
# All route URLs and JSON response shapes are UNCHANGED from
# the previous in-memory version.
#
# Changes:
#  - Routes that write/read user data now require a valid JWT
#    (via @require_auth) and scope all queries to g.user_id.
#  - Data is persisted to Supabase PostgreSQL via SQLAlchemy.
#  - Falls back to in-memory store when DATABASE_URL is not set
#    so the app works without Supabase during local dev.
# ============================================================

import datetime
import os

from flask import Blueprint, request, jsonify, g

import store                         # in-memory fallback
import ai_service
from auth.jwt_helpers import require_auth, get_current_user_id
from config import DATABASE_URL

api_bp = Blueprint("api", __name__)

# ── DB availability flag ──────────────────────────────────────
_DB_READY = bool(DATABASE_URL and "YOUR_PASSWORD" not in DATABASE_URL)


def _get_session():
    """Return a SQLAlchemy session or None if DB is not configured."""
    if not _DB_READY:
        return None
    from db.database import Session
    return Session() if Session else None


# ─────────────────────────────────────────────────────────────
# Helper: resolve user_id
# Returns the authenticated UUID if present, else None.
# ─────────────────────────────────────────────────────────────
def _uid() -> str | None:
    return getattr(g, "user_id", None)


# ──────────────────────────────────────────────────────────────
# POST /save-profile
# ──────────────────────────────────────────────────────────────
@api_bp.route("/save-profile", methods=["POST"])
@require_auth
def save_profile():
    data = request.get_json(silent=True) or {}
    profile = {
        "name":     data.get("name", ""),
        "age":      int(data.get("age", 0)),
        "gender":   data.get("gender", ""),
        "height":   float(data.get("height", 0)),
        "weight":   float(data.get("weight", 0)),
        "activity": data.get("activity", ""),
        "goal":     data.get("goal", ""),
    }

    db = _get_session()
    if db:
        try:
            import uuid
            from db.models import UserProfile
            uid = uuid.UUID(_uid())
            row = db.get(UserProfile, uid)
            if row:
                for k, v in profile.items():
                    setattr(row, k, v)
            else:
                db.add(UserProfile(user_id=uid, **profile))
            db.commit()
        finally:
            db.close()
    else:
        store.user_profile.update(profile)

    return jsonify({"status": "success"})


# ──────────────────────────────────────────────────────────────
# POST /chat
# ──────────────────────────────────────────────────────────────
@api_bp.route("/chat", methods=["POST"])
@require_auth
def chat():
    data    = request.get_json(silent=True) or {}
    message = data.get("message", "").strip()
    if not message:
        return jsonify({"reply": "Please enter a message."}), 400

    # Load history for context
    history = _load_chat_history()

    reply = ai_service.get_nutrition_reply(message, history)

    # Persist
    db = _get_session()
    if db:
        try:
            import uuid
            from db.models import ChatMessage
            db.add(ChatMessage(user_id=uuid.UUID(_uid()), message=message, reply=reply))
            db.commit()
        finally:
            db.close()
    else:
        store.chat_history.append({"message": message, "reply": reply})

    return jsonify({"reply": reply})


def _load_chat_history() -> list:
    db = _get_session()
    if db:
        try:
            import uuid
            from db.models import ChatMessage
            rows = (db.query(ChatMessage)
                    .filter_by(user_id=uuid.UUID(_uid()))
                    .order_by(ChatMessage.created_at)
                    .limit(20)        # last 20 turns for context
                    .all())
            return [{"message": r.message, "reply": r.reply} for r in rows]
        finally:
            db.close()
    return store.chat_history


# ──────────────────────────────────────────────────────────────
# POST /save-meal
# ──────────────────────────────────────────────────────────────
@api_bp.route("/save-meal", methods=["POST"])
@require_auth
def save_meal():
    data = request.get_json(silent=True) or {}
    meal = {
        "meal_type": data.get("meal_type", ""),
        "food_name": data.get("food_name", ""),
        "calories":  int(data.get("calories", 0)),
        "protein":   int(data.get("protein",  0)),
        "carbs":     int(data.get("carbs",    0)),
        "fat":       int(data.get("fat",      0)),
    }

    db = _get_session()
    if db:
        try:
            import uuid
            from db.models import MealLog
            db.add(MealLog(
                user_id=uuid.UUID(_uid()),
                log_date=datetime.date.today(),
                **meal,
            ))
            db.commit()
        finally:
            db.close()
    else:
        store.append_meal(meal)

    return jsonify({"status": "saved"})


# ──────────────────────────────────────────────────────────────
# POST /upload-food
# ──────────────────────────────────────────────────────────────
@api_bp.route("/upload-food", methods=["POST"])
@require_auth
def upload_food():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded.", "foods": []}), 400

    f = request.files["file"]
    if not f or not f.filename:
        return jsonify({"error": "Empty file received.", "foods": []}), 400

    ALLOWED = {"image/jpeg":"image/jpeg","image/jpg":"image/jpeg",
               "image/png":"image/png","image/webp":"image/webp",
               "image/gif":"image/gif","image/heic":"image/heic"}
    mime_type = ALLOWED.get((f.content_type or "").lower())
    if not mime_type:
        ext = os.path.splitext(f.filename)[1].lower()
        mime_type = {".jpg":"image/jpeg",".jpeg":"image/jpeg",
                     ".png":"image/png",".webp":"image/webp",
                     ".gif":"image/gif",".heic":"image/heic"}.get(ext,"image/jpeg")

    image_bytes = f.read()
    if not image_bytes:
        return jsonify({"error": "Uploaded file is empty.", "foods": []}), 400

    try:
        with open(os.path.join("uploads", f.filename), "wb") as fp:
            fp.write(image_bytes)
    except Exception:
        pass

    result = ai_service.scan_food_image(image_bytes, mime_type)
    if "error" in result:
        return jsonify({"error": result["error"], "foods": []}), 200

    foods_out = [{
        "name":     item.get("name", "Unknown food"),
        "portion":  item.get("portion", ""),
        "calories": int(item.get("calories", 0)),
        "protein":  int(item.get("protein",  0)),
        "carbs":    int(item.get("carbs",    0)),
        "fat":      int(item.get("fat",      0)),
    } for item in result.get("foods", [])]

    return jsonify({
        "foods":      foods_out,
        "total":      result.get("total", {}),
        "confidence": result.get("confidence", "medium"),
        "notes":      result.get("notes", ""),
    })


# ──────────────────────────────────────────────────────────────
# POST /calculate
# ──────────────────────────────────────────────────────────────
@api_bp.route("/calculate", methods=["POST"])
@require_auth
def calculate():
    data = request.get_json(silent=True) or {}

    # Load stored profile for fallback values
    profile = _load_profile()

    weight   = float(data.get("weight",   profile.get("weight",   70)))
    height   = float(data.get("height",   profile.get("height",   170)))
    age      = int(  data.get("age",      profile.get("age",       25)))
    gender   = data.get("gender",   profile.get("gender",   "male")).lower()
    activity = data.get("activity", profile.get("activity", "moderate")).lower()
    goal     = data.get("goal",     profile.get("goal",     "maintain")).lower()

    if gender == "female":
        bmr = (10 * weight) + (6.25 * height) - (5 * age) - 161
    else:
        bmr = (10 * weight) + (6.25 * height) - (5 * age) + 5

    multiplier = {"sedentary":1.2,"light":1.375,"moderate":1.55,
                  "active":1.725,"very active":1.9}.get(activity, 1.55)
    tdee = bmr * multiplier

    if "lose" in goal or "cut" in goal:
        rec = tdee - 500
    elif "gain" in goal or "bulk" in goal:
        rec = tdee + 300
    else:
        rec = tdee

    rec     = round(rec)
    protein = round((rec * 0.30) / 4)
    carbs   = round((rec * 0.45) / 4)
    fat     = round((rec * 0.25) / 9)

    return jsonify({"bmr": round(bmr), "tdee": round(tdee),
                    "recommendedCalories": rec,
                    "protein": protein, "carbs": carbs, "fat": fat})


def _load_profile() -> dict:
    db = _get_session()
    if db:
        try:
            import uuid
            from db.models import UserProfile
            row = db.get(UserProfile, uuid.UUID(_uid()))
            if row:
                return {"name":row.name,"age":row.age,"gender":row.gender,
                        "height":row.height,"weight":row.weight,
                        "activity":row.activity,"goal":row.goal}
        finally:
            db.close()
    return store.user_profile


# ──────────────────────────────────────────────────────────────
# GET /daily-goals
# ──────────────────────────────────────────────────────────────
@api_bp.route("/daily-goals", methods=["GET"])
@require_auth
def daily_goals():
    meals = _get_meals_for_date(datetime.date.today())
    return jsonify({
        "calories": sum(m["calories"] for m in meals),
        "protein":  sum(m["protein"]  for m in meals),
        "carbs":    sum(m["carbs"]    for m in meals),
        "fat":      sum(m["fat"]      for m in meals),
    })


# ──────────────────────────────────────────────────────────────
# GET /weekly-report
# ──────────────────────────────────────────────────────────────
@api_bp.route("/weekly-report", methods=["GET"])
@require_auth
def weekly_report():
    today = datetime.date.today()
    daily_cals = []
    daily_prot = []

    for i in range(7):
        day   = today - datetime.timedelta(days=i)
        meals = _get_meals_for_date(day)
        daily_cals.append(sum(m["calories"] for m in meals))
        daily_prot.append(sum(m["protein"]  for m in meals))

    avg_calories = round(sum(daily_cals) / 7)
    avg_protein  = round(sum(daily_prot) / 7)

    if avg_calories == 0:
        summary = "No meals logged yet. Start tracking to see your weekly report."
    elif avg_calories < 1500:
        summary = "Your average intake is below target. Consider adding more balanced meals."
    elif avg_calories > 2500:
        summary = "Your average intake is above target. Try trimming portion sizes."
    else:
        summary = "Good progress this week! Your intake is within a healthy range."

    return jsonify({"averageCalories": avg_calories,
                    "averageProtein": avg_protein,
                    "summary": summary})


def _get_meals_for_date(date: datetime.date) -> list:
    """Return meals for a given date from DB or in-memory store."""
    db = _get_session()
    if db:
        try:
            import uuid
            from db.models import MealLog
            rows = (db.query(MealLog)
                    .filter_by(user_id=uuid.UUID(_uid()), log_date=date)
                    .all())
            return [{"meal_type":r.meal_type,"food_name":r.food_name,
                     "calories":r.calories,"protein":r.protein,
                     "carbs":r.carbs,"fat":r.fat} for r in rows]
        finally:
            db.close()
    # Fallback: in-memory store
    return store.get_meals_for_date(date.isoformat())
