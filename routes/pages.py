# ============================================================
# routes/pages.py — Page-Serving Routes (GET)
# ============================================================
# Every GET route renders an HTML template.
# Templates are supplied by the frontend team and extend base.html.
# ============================================================

from flask import Blueprint, render_template, jsonify
import store

pages_bp = Blueprint("pages", __name__)


@pages_bp.route("/")
def index():
    """Landing page."""
    return render_template("index.html")


@pages_bp.route("/onboarding")
def onboarding():
    """Onboarding form — collects user profile data."""
    return render_template("onboarding.html")


@pages_bp.route("/dashboard")
def dashboard():
    """Main dashboard overview."""
    return render_template("dashboard.html", user=store.user_profile)


@pages_bp.route("/chat")
def chat():
    """AI Nutrition Chat page."""
    return render_template("chat.html", history=store.chat_history)


@pages_bp.route("/tracker")
def tracker():
    """Daily Meal Tracker page."""
    return render_template("tracker.html", meals=store.get_today_meals())


@pages_bp.route("/calculator")
def calculator():
    """Macro & Calorie Calculator page."""
    return render_template("calculator.html", user=store.user_profile)


@pages_bp.route("/reports")
def reports():
    """Nutrition Summary / Reports page."""
    return render_template("reports.html")


@pages_bp.route("/profile")
def profile():
    """User Profile page."""
    return render_template("profile.html", user=store.user_profile)


@pages_bp.route("/login")
def login_page():
    return render_template("login.html")


@pages_bp.route("/signup")
def signup_page():
    return render_template("signup.html")
