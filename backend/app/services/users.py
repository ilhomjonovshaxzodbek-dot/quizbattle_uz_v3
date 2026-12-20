from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..core import scoring
from ..models import User, utcnow
from ..schemas import SettingsPatch


def is_premium(user: User) -> bool:
    return bool(user.premium_until and user.premium_until > utcnow())


def _detect_tg_lang(tg_user: dict) -> str:
    code = str(tg_user.get("language_code") or "").lower()
    if code.startswith("ru"):
        return "ru"
    if code.startswith("en"):
        return "en"
    if code.startswith("ko"):
        return "ko"
    return "uz"


def get_or_create_from_telegram(db: Session, tg_user: dict) -> User:
    """Минимизация данных: храним только telegram_id и имя (first_name). username/фото не сохраняем."""
    telegram_id = int(tg_user["id"])
    user = db.execute(select(User).where(User.telegram_id == telegram_id)).scalar_one_or_none()
    if user:
        return user
    name = " ".join(str(tg_user.get("first_name") or "Player").split())[:24] or "Player"
    lang = _detect_tg_lang(tg_user)
    user = User(telegram_id=telegram_id, display_name=name, language=lang)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # гонка двух первых запросов
        db.rollback()
        user = db.execute(select(User).where(User.telegram_id == telegram_id)).scalar_one()
    return user


def update_settings(db: Session, user: User, patch: SettingsPatch) -> User:
    for field, value in patch.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(user, field, value)
    db.commit()
    return user


def me_view(user: User) -> dict:
    level = scoring.level_for_xp(user.xp)
    return {
        "public_id": user.public_id,
        "display_name": user.display_name,
        "language": user.language,
        "grade": user.grade,
        "avatar": user.avatar,
        "hidden_from_leaderboard": user.hidden_from_leaderboard,
        "xp": user.xp,
        "level": level,
        "level_xp_start": scoring.xp_for_level(level),
        "level_xp_next": scoring.xp_for_level(level + 1),
        "streak_days": user.streak_days,
        "onboarded": user.grade is not None,
        "is_premium": is_premium(user),
        "premium_until": user.premium_until.isoformat() if is_premium(user) else None,
        "role": user.role,
    }


def public_profile(db: Session, public_id: str) -> dict | None:
    user = db.execute(select(User).where(User.public_id == public_id)).scalar_one_or_none()
    if user is None or user.hidden_from_leaderboard:
        return None  # скрытый профиль неотличим от несуществующего
    return {
        "public_id": user.public_id,
        "display_name": user.display_name,
        "avatar": user.avatar,
        "level": scoring.level_for_xp(user.xp),
        "xp": user.xp,
    }