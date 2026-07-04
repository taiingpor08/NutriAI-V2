# ============================================================
# app.py — NutriAI Flask Application Entry Point
# ============================================================

from flask import Flask
from config import SECRET_KEY
from routes.pages import pages_bp
from routes.api   import api_bp
from routes.auth  import auth_bp


def create_app() -> Flask:
    app = Flask(__name__)
    app.secret_key = SECRET_KEY

    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(auth_bp)   # /auth/signup, /auth/login, etc.

    # Create DB tables if DATABASE_URL is configured
    with app.app_context():
        try:
            from db.database import init_db
            init_db()
        except Exception as e:
            print(f"[db] Skipping DB init: {e}")

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, host="0.0.0.0", port=5000)
