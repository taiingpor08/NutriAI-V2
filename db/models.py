# ============================================================
# db/models.py — SQLAlchemy ORM Models
# ============================================================
# Each model maps to a Supabase PostgreSQL table.
# user_id (UUID) references auth.users and is used for RLS.
# ============================================================

import datetime
from sqlalchemy import (
    Column, String, Integer, Float, Date, DateTime, Text, ForeignKey
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from db.database import Base


class UserProfile(Base):
    """Stores the user's body metrics and nutrition goal.
    One row per Supabase auth user."""
    __tablename__ = "user_profiles"

    # uuid matches auth.users.id — no separate auto-increment PK
    user_id  = Column(UUID(as_uuid=True), primary_key=True, nullable=False)
    name     = Column(String(120), default="")
    age      = Column(Integer, default=0)
    gender   = Column(String(20), default="")
    height   = Column(Float, default=0)
    weight   = Column(Float, default=0)
    activity = Column(String(40), default="")
    goal     = Column(String(60), default="")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class MealLog(Base):
    """One row per logged meal entry."""
    __tablename__ = "meal_logs"

    id        = Column(Integer, primary_key=True, autoincrement=True)
    user_id   = Column(UUID(as_uuid=True), nullable=False, index=True)
    log_date  = Column(Date, nullable=False, default=datetime.date.today, index=True)
    meal_type = Column(String(20), default="")
    food_name = Column(String(200), default="")
    calories  = Column(Integer, default=0)
    protein   = Column(Integer, default=0)
    carbs     = Column(Integer, default=0)
    fat       = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ChatMessage(Base):
    """Stores AI chat history per user."""
    __tablename__ = "chat_messages"

    id         = Column(Integer, primary_key=True, autoincrement=True)
    user_id    = Column(UUID(as_uuid=True), nullable=False, index=True)
    message    = Column(Text, nullable=False)
    reply      = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
