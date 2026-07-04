-- ============================================================
-- migrations/001_init.sql
-- NutriAI — Initial Schema
-- Run this in your Supabase SQL Editor (Dashboard → SQL Editor)
-- Safe to run multiple times (uses IF NOT EXISTS).
-- ============================================================

-- ── 1. user_profiles ─────────────────────────────────────────
-- One row per authenticated user. user_id matches auth.users.id.
CREATE TABLE IF NOT EXISTS public.user_profiles (
    user_id     UUID        PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    name        TEXT        NOT NULL DEFAULT '',
    age         INTEGER     NOT NULL DEFAULT 0,
    gender      TEXT        NOT NULL DEFAULT '',
    height      FLOAT       NOT NULL DEFAULT 0,
    weight      FLOAT       NOT NULL DEFAULT 0,
    activity    TEXT        NOT NULL DEFAULT '',
    goal        TEXT        NOT NULL DEFAULT '',
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Auto-update updated_at on every change
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_user_profiles_updated_at ON public.user_profiles;
CREATE TRIGGER trg_user_profiles_updated_at
    BEFORE UPDATE ON public.user_profiles
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();


-- ── 2. meal_logs ─────────────────────────────────────────────
-- One row per logged meal.
CREATE TABLE IF NOT EXISTS public.meal_logs (
    id          BIGSERIAL   PRIMARY KEY,
    user_id     UUID        NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    log_date    DATE        NOT NULL DEFAULT CURRENT_DATE,
    meal_type   TEXT        NOT NULL DEFAULT '',
    food_name   TEXT        NOT NULL DEFAULT '',
    calories    INTEGER     NOT NULL DEFAULT 0,
    protein     INTEGER     NOT NULL DEFAULT 0,
    carbs       INTEGER     NOT NULL DEFAULT 0,
    fat         INTEGER     NOT NULL DEFAULT 0,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_meal_logs_user_date
    ON public.meal_logs (user_id, log_date);


-- ── 3. chat_messages ─────────────────────────────────────────
-- AI chat history per user.
CREATE TABLE IF NOT EXISTS public.chat_messages (
    id          BIGSERIAL   PRIMARY KEY,
    user_id     UUID        NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    message     TEXT        NOT NULL,
    reply       TEXT        NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_chat_messages_user
    ON public.chat_messages (user_id, created_at);


-- ============================================================
-- Row Level Security (RLS)
-- Users can only read and write their own rows.
-- ============================================================

-- user_profiles RLS
ALTER TABLE public.user_profiles ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users manage own profile" ON public.user_profiles;
CREATE POLICY "Users manage own profile"
    ON public.user_profiles
    FOR ALL
    USING      (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- meal_logs RLS
ALTER TABLE public.meal_logs ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users manage own meals" ON public.meal_logs;
CREATE POLICY "Users manage own meals"
    ON public.meal_logs
    FOR ALL
    USING      (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- chat_messages RLS
ALTER TABLE public.chat_messages ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users manage own chat" ON public.chat_messages;
CREATE POLICY "Users manage own chat"
    ON public.chat_messages
    FOR ALL
    USING      (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- ============================================================
-- Done. Tables, indexes, and RLS policies are all created.
-- ============================================================
