"""Общий рейтинг по XP. Не реализовано: рейтинг по предметам, недельный рейтинг, антинакрутка PvP."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core import scoring
from ..models import User


def top(db: Session, grade: int | None = None, limit: int = 50) -> list[dict]:
    stmt = select(User).where(User.hidden_from_leaderboard.is_(False), User.xp > 0)
    if grade:
        stmt = stmt.where(User.grade == grade)
    users = db.execute(stmt.order_by(User.xp.desc(), User.id).limit(limit)).scalars().all()
    return [
        {"rank": i, "public_id": u.public_id, "display_name": u.display_name, "avatar": u.avatar,
         "level": scoring.level_for_xp(u.xp), "xp": u.xp}
        for i, u in enumerate(users, start=1)
    ]


def rank_of(db: Session, user: User) -> int | None:
    """Позиция в общем рейтинге; None, если профиль скрыт или XP = 0."""
    if user.hidden_from_leaderboard or user.xp <= 0:
        return None
    ahead = db.execute(
        select(User.id).where(User.hidden_from_leaderboard.is_(False), User.xp > user.xp)
    ).all()
    return len(ahead) + 1
