# NutriAI

AI-powered nutrition tracker with Supabase Auth, PostgreSQL, and Google Gemini.

---

## Prerequisites

- Python 3.11+
- A [Supabase](https://supabase.com) project
- A [Google AI Studio](https://aistudio.google.com/app/apikey) Gemini API key

---

## Installation

```bash
cd nutriai
pip install -r requirements.txt
```

---

## Environment Variables

Copy `.env` and fill in your real credentials:

```bash
cp .env .env.local   # optional — or just edit .env directly
```

| Variable | Description |
|---|---|
| `SUPABASE_URL` | Your Supabase project URL (e.g. `https://xyz.supabase.co`) |
| `SUPABASE_ANON_KEY` | Public anon key — safe for browser use |
| `SUPABASE_SERVICE_ROLE_KEY` | Secret key — server-side only, never expose to browser |
| `DATABASE_URL` | Direct PostgreSQL connection string from Supabase dashboard |
| `FLASK_SECRET_KEY` | Random string for Flask sessions |
| `GEMINI_API_KEY` | Google Gemini API key for AI nutrition chat |

> **Never commit `.env` to git.** It is already in `.gitignore`.

---

## Initialize Supabase Database

1. Open your Supabase project dashboard
2. Go to **SQL Editor**
3. Paste and run the contents of `migrations/001_init.sql`

This creates:
- `user_profiles` — body metrics and goals per user
- `meal_logs` — daily meal entries
- `chat_messages` — AI chat history

Row Level Security (RLS) is enabled — each user can only access their own data.

---

## Running Locally

```bash
python app.py
```

Visit `http://localhost:5000`

---

## How Authentication Works

1. User signs up at `/signup` → Supabase creates an account and sends a confirmation email
2. User logs in at `/login` → Flask proxies the request to Supabase Auth and returns JWT tokens
3. Tokens are stored in `localStorage`
4. Every API call from the frontend automatically includes `Authorization: Bearer <token>` (handled in `static/js/main.js`)
5. Flask verifies the JWT on every protected route using Supabase's public JWKS endpoint
6. The verified `user_id` (UUID) is used to scope all database queries

---

## How to Connect to Supabase

Get your credentials from the Supabase dashboard:
- **Project URL** and **API keys**: Settings → API
- **Database URL**: Settings → Database → Connection string (URI mode)

---

## Project Structure

```
nutriai/
├── app.py              ← Flask app factory
├── config.py           ← Loads all config from .env
├── ai_service.py       ← Gemini AI integration
├── store.py            ← In-memory fallback (used when DB not configured)
├── auth/
│   ├── jwt_helpers.py  ← JWT verification & @require_auth decorator
│   └── supabase_client.py ← Supabase client instances
├── db/
│   ├── database.py     ← SQLAlchemy engine & session
│   └── models.py       ← ORM models (UserProfile, MealLog, ChatMessage)
├── routes/
│   ├── auth.py         ← /auth/signup, /auth/login, /auth/logout, /auth/me
│   ├── api.py          ← All data API routes (JWT-protected)
│   └── pages.py        ← HTML page routes
├── migrations/
│   └── 001_init.sql    ← Run this in Supabase SQL Editor
├── templates/          ← Jinja2 HTML templates
├── static/             ← CSS and JS
├── uploads/            ← Food image uploads
├── .env                ← Your credentials (never commit this)
└── requirements.txt
```
