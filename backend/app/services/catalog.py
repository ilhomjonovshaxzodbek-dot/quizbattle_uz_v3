"""Справочники: предметы, классы, темы. Считаем только вопросы, которые реально можно выдать."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import Question, Subject, Topic

GRADES = (5, 6, 7, 8, 9, 10, 11)


def servable_filter():
    """Вопрос выдаётся только если published (+verified, когда демо-контент выключен)."""
    conds = [Question.status == "published"]
    if not get_settings().allow_unverified_content:
        conds.append(Question.verification_status == "verified")
    return conds


def list_subjects(db: Session, grade: int | None) -> list[dict]:
    counts_stmt = select(Question.subject_id, func.count()).where(*servable_filter())
    if grade:
        counts_stmt = counts_stmt.where(Question.grade == grade)
    counts = dict(db.execute(counts_stmt.group_by(Question.subject_id)).all())
    subjects = db.execute(select(Subject).order_by(Subject.sort_order)).scalars().all()
    return [
        {"code": s.code, "name_uz": s.name_uz, "name_ru": s.name_ru, "icon": s.icon,
         "question_count": counts.get(s.id, 0)}
        for s in subjects
    ]


def list_grades(db: Session) -> list[dict]:
    counts = dict(db.execute(
        select(Question.grade, func.count()).where(*servable_filter()).group_by(Question.grade)
    ).all())
    return [{"grade": g, "question_count": counts.get(g, 0)} for g in GRADES]


def list_topics(db: Session, subject_code: str, grade: int) -> list[dict]:
    rows = db.execute(
        select(Topic, func.count(Question.id))
        .join(Question, Question.topic_id == Topic.id)
        .join(Subject, Subject.id == Topic.subject_id)
        .where(Subject.code == subject_code, Question.grade == grade, *servable_filter())
        .group_by(Topic.id)
        .order_by(Topic.id)
    ).all()
    return [{"id": t.id, "name_uz": t.name_uz, "name_ru": t.name_ru, "question_count": n} for t, n in rows]
