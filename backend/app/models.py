"""Модели БД (SQLAlchemy 2.0).

Все даты хранятся как naive UTC (одинаково для SQLite и PostgreSQL).
Часовой пояс Asia/Tashkent (UTC+5, без перехода на летнее время) применяется только для «дня» серии/лимитов.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import (JSON, BigInteger, Boolean, Date, DateTime, Float, ForeignKey, Index,
                        Integer, String, Text, UniqueConstraint)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def new_id() -> str:
    return uuid.uuid4().hex


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    public_id: Mapped[str] = mapped_column(String(32), unique=True, default=new_id)
    display_name: Mapped[str] = mapped_column(String(32))
    language: Mapped[str] = mapped_column(String(2), default="uz")
    grade: Mapped[int | None] = mapped_column(Integer, nullable=True)
    avatar: Mapped[str] = mapped_column(String(16), default="owl")
    xp: Mapped[int] = mapped_column(Integer, default=0)
    streak_days: Mapped[int] = mapped_column(Integer, default=0)
    last_active_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    hidden_from_leaderboard: Mapped[bool] = mapped_column(Boolean, default=False)
    role: Mapped[str] = mapped_column(String(16), default="user")  # user|admin
    premium_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_banned: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Subject(Base):
    __tablename__ = "subjects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True)
    name_uz: Mapped[str] = mapped_column(String(64))
    name_ru: Mapped[str] = mapped_column(String(64))
    icon: Mapped[str] = mapped_column(String(16), default="book")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class Topic(Base):
    __tablename__ = "topics"
    __table_args__ = (UniqueConstraint("subject_id", "code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"), index=True)
    code: Mapped[str] = mapped_column(String(48))
    name_uz: Mapped[str] = mapped_column(String(96))
    name_ru: Mapped[str] = mapped_column(String(96))


class Question(Base):
    """Вопрос хранится независимо от интерфейса; correct_* никогда не отдаются клиенту до ответа."""

    __tablename__ = "questions"
    __table_args__ = (Index("ix_questions_pool", "subject_id", "grade", "status"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    seed_key: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id"), nullable=True)
    grade: Mapped[int] = mapped_column(Integer)
    curriculum_version: Mapped[str | None] = mapped_column(String(48), nullable=True)
    subtopic: Mapped[str | None] = mapped_column(String(96), nullable=True)
    difficulty: Mapped[str] = mapped_column(String(8), default="easy")  # easy|medium|hard
    question_type: Mapped[str] = mapped_column(String(8))                # single|numeric
    statement_uz: Mapped[str] = mapped_column(Text)
    statement_ru: Mapped[str] = mapped_column(Text)
    options_uz: Mapped[list | None] = mapped_column(JSON, nullable=True)
    options_ru: Mapped[list | None] = mapped_column(JSON, nullable=True)
    correct_option: Mapped[int | None] = mapped_column(Integer, nullable=True)   # для single
    correct_numeric: Mapped[float | None] = mapped_column(Float, nullable=True)  # для numeric
    tolerance: Mapped[float] = mapped_column(Float, default=0.0)
    unit: Mapped[str | None] = mapped_column(String(16), nullable=True)
    explanation_uz: Mapped[str] = mapped_column(Text, default="")
    explanation_ru: Mapped[str] = mapped_column(Text, default="")
    source_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(300), nullable=True)
    source_page: Mapped[str | None] = mapped_column(String(32), nullable=True)
    # demo_unverified | needs_review | verified
    verification_status: Mapped[str] = mapped_column(String(20), default="needs_review")
    reviewed_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # draft | review | approved | published | archived
    status: Mapped[str] = mapped_column(String(12), default="draft")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"
    __table_args__ = (Index("ix_attempts_user_status", "user_id", "status"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id"), nullable=True)
    grade: Mapped[int] = mapped_column(Integer)
    difficulty: Mapped[str | None] = mapped_column(String(8), nullable=True)
    language: Mapped[str] = mapped_column(String(2))
    num_questions: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(10), default="active")  # active|finished|abandoned
    correct_count: Mapped[int] = mapped_column(Integer, default=0)
    xp_awarded: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class AttemptItem(Base):
    """Вопрос в попытке + ответ пользователя (объединяет AttemptAnswer из ER-плана)."""

    __tablename__ = "attempt_items"
    __table_args__ = (
        UniqueConstraint("attempt_id", "position"),
        UniqueConstraint("attempt_id", "question_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    attempt_id: Mapped[str] = mapped_column(ForeignKey("quiz_attempts.id"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"))
    served_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    answered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    given_answer: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_correct: Mapped[bool | None] = mapped_column(Boolean, nullable=True)


class XPTransaction(Base):
    """Журнал начислений. Уникальность (reason, ref_type, ref_id) = защита от повторного начисления."""

    __tablename__ = "xp_transactions"
    __table_args__ = (UniqueConstraint("reason", "ref_type", "ref_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    amount: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str] = mapped_column(String(32))
    ref_type: Mapped[str] = mapped_column(String(16))
    ref_id: Mapped[str] = mapped_column(String(48))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)
class Duel(Base):
    """Дуэль 1 на 1 (по коду/приглашению или через быстрый подбор)."""

    __tablename__ = "duels"
    __table_args__ = (
        Index("ix_duels_matchmaking", "status", "grade", "subject_code"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    code: Mapped[str] = mapped_column(String(8), unique=True, index=True)
    mode: Mapped[str] = mapped_column(String(16), default="invite")  # invite | matchmaking
    creator_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    opponent_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    subject_code: Mapped[str] = mapped_column(String(32), index=True)
    grade: Mapped[int] = mapped_column(Integer, index=True)
    difficulty: Mapped[str | None] = mapped_column(String(8), nullable=True)
    language: Mapped[str] = mapped_column(String(2), default="uz")
    num_questions: Mapped[int] = mapped_column(Integer, default=5)
    question_ids: Mapped[list[int]] = mapped_column(JSON, default=list)
    # waiting -> active -> finished
    status: Mapped[str] = mapped_column(String(12), default="waiting", index=True)
    winner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    is_draw: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class DuelParticipant(Base):
    """Результаты и ответы конкретного участника в дуэли."""

    __tablename__ = "duel_participants"
    __table_args__ = (UniqueConstraint("duel_id", "user_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    duel_id: Mapped[str] = mapped_column(ForeignKey("duels.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    # {str(question_id): {"answer": ..., "is_correct": bool}}
    answers: Mapped[dict] = mapped_column(JSON, default=dict)
    correct_count: Mapped[int] = mapped_column(Integer, default=0)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    xp_awarded: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)



class AppSetting(Base):
    """Sozlamalar (kalit -> qiymat). Admin paneldan o'zgartiriladi."""

    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(48), primary_key=True)
    value: Mapped[dict | list | str | int | float | bool | None] = mapped_column(JSON, nullable=True)


class Plan(Base):
    """Premium tarif."""

    __tablename__ = "plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True)
    name_uz: Mapped[str] = mapped_column(String(64))
    name_ru: Mapped[str] = mapped_column(String(64), default="")
    days: Mapped[int] = mapped_column(Integer, default=30)
    price_stars: Mapped[int] = mapped_column(Integer, default=0)   # Telegram Stars (XTR)
    price_uzs: Mapped[int] = mapped_column(Integer, default=0)     # ma'lumot uchun
    features: Mapped[list] = mapped_column(JSON, default=list)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    plan_id: Mapped[int | None] = mapped_column(ForeignKey("plans.id"), nullable=True)
    provider: Mapped[str] = mapped_column(String(16), default="stars")  # stars | admin
    amount: Mapped[int] = mapped_column(Integer, default=0)
    currency: Mapped[str] = mapped_column(String(8), default="XTR")
    status: Mapped[str] = mapped_column(String(10), default="pending")  # pending | paid | refunded
    external_id: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class AdSlot(Base):
    """Reklama joyi. provider=yandex bo'lsa block_id (R-A-XXXXXX-N) ishlatiladi."""

    __tablename__ = "ad_slots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    placement: Mapped[str] = mapped_column(String(32), unique=True)  # home_banner | result_banner | board_banner ...
    provider: Mapped[str] = mapped_column(String(12), default="yandex")  # yandex | custom
    block_id: Mapped[str] = mapped_column(String(48), default="")
    image_url: Mapped[str] = mapped_column(String(300), default="")
    link_url: Mapped[str] = mapped_column(String(300), default="")
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    hide_for_premium: Mapped[bool] = mapped_column(Boolean, default=True)


class Announcement(Base):
    __tablename__ = "announcements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String(10), default="info")  # info | update | promo
    title_uz: Mapped[str] = mapped_column(String(120))
    title_ru: Mapped[str] = mapped_column(String(120), default="")
    body_uz: Mapped[str] = mapped_column(Text, default="")
    body_ru: Mapped[str] = mapped_column(Text, default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class LoginToken(Base):
    """Ilova (brauzer/PWA) uchun bot orqali kirish kodi."""

    __tablename__ = "login_tokens"

    code: Mapped[str] = mapped_column(String(48), primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(10), default="pending")  # pending | confirmed | used
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    admin_id: Mapped[int] = mapped_column(Integer, index=True)
    action: Mapped[str] = mapped_column(String(48))
    target: Mapped[str] = mapped_column(String(64), default="")
    detail: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)
