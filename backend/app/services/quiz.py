"""Сервис тренировок: порядок вопросов, проверка ответов, XP — всё на сервере."""
from __future__ import annotations

import random
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import get_settings
from ..core import scoring
from ..core.errors import ApiError
from ..models import (AttemptItem, Question, QuizAttempt, Subject, Topic, User, XPTransaction,
                      utcnow)
from .catalog import servable_filter

TASHKENT = timezone(timedelta(hours=5))  # Узбекистан: UTC+5, без летнего времени
SUPPORTED_LANGS = ("uz", "ru", "en", "ko")


def _normalize_lang(lang: str | None) -> str:
    if lang in SUPPORTED_LANGS:
        return lang
    return "uz"


def today_tashkent() -> date:
    return datetime.now(TASHKENT).date()


def _day_start_utc_naive(day: date) -> datetime:
    local = datetime.combine(day, time.min, tzinfo=TASHKENT)
    return local.astimezone(timezone.utc).replace(tzinfo=None)


# ---------- представления ----------
def _pick(lang: str, uz, ru):
    """Выбирает локализованное значение с безопасным fallback для en/ko и пустых полей."""
    normalized = _normalize_lang(lang)
    if normalized == "ru" and ru:
        return ru
    if uz:
        return uz
    return ru


def question_view(q: Question, lang: str) -> dict:
    """Публичный вид вопроса. Правильные ответы и объяснения НЕ включаются."""
    return {
        "id": q.id,
        "type": q.question_type,
        "statement": _pick(lang, q.statement_uz, q.statement_ru),
        "options": _pick(lang, q.options_uz, q.options_ru) if q.question_type == "single" else None,
        "unit": q.unit,
        "difficulty": q.difficulty,
        "is_demo": q.verification_status != "verified",
    }


def _correct_display(q: Question, lang: str) -> str:
    if q.question_type == "single":
        options = _pick(lang, q.options_uz, q.options_ru) or q.options_uz or q.options_ru or []
        return str(options[q.correct_option])
    text = f"{q.correct_numeric:g}"
    return f"{text} {q.unit}" if q.unit else text


# ---------- загрузка ----------
def _load_attempt(db: Session, user: User, attempt_id: str, lock: bool = False) -> QuizAttempt:
    stmt = select(QuizAttempt).where(QuizAttempt.id == attempt_id, QuizAttempt.user_id == user.id)
    if lock:
        stmt = stmt.with_for_update()
    attempt = db.execute(stmt).scalar_one_or_none()
    if attempt is None:  # чужая и несуществующая сессии неотличимы
        raise ApiError(404, "session_not_found", "Сессия не найдена")
    return attempt


def _is_expired(attempt: QuizAttempt) -> bool:
    ttl = timedelta(seconds=get_settings().attempt_ttl_seconds)
    return utcnow() - attempt.started_at > ttl


def _current_item(db: Session, attempt_id: str) -> AttemptItem | None:
    return db.execute(
        select(AttemptItem)
        .where(AttemptItem.attempt_id == attempt_id, AttemptItem.answered_at.is_(None))
        .order_by(AttemptItem.position).limit(1)
    ).scalar_one_or_none()


def _enforce_free_limit(db: Session, user: User) -> None:
    """Bepul foydalanuvchi uchun kunlik mashq limiti (admin paneldan o'zgaradi). Premium — cheksiz."""
    from . import appconfig
    from .users import is_premium
    if is_premium(user) or user.role == "admin":
        return
    cfg = appconfig.get_all(db)
    limit = int(cfg["free_daily_sessions"])
    if limit <= 0 or not cfg["premium_enabled"]:
        return
    start = _day_start_utc_naive(today_tashkent())
    used = db.execute(select(func.count()).select_from(QuizAttempt)
                      .where(QuizAttempt.user_id == user.id, QuizAttempt.started_at >= start)).scalar_one()
    if used >= limit:
        raise ApiError(402, "free_limit", "Bugungi bepul mashqlar tugadi. Premium bilan cheksiz davom eting.")


# ---------- создание ----------
def create_session(db: Session, user: User, *, subject_code: str, topic_id: int | None,
                   difficulty: str | None, count: int, language: str | None) -> dict:
    if user.grade is None:
        raise ApiError(409, "grade_required", "Сначала выберите класс")
    subject = db.execute(select(Subject).where(Subject.code == subject_code)).scalar_one_or_none()
    if subject is None:
        raise ApiError(404, "subject_not_found", "Предмет не найден")
    if topic_id is not None:
        topic = db.get(Topic, topic_id)
        if topic is None or topic.subject_id != subject.id:
            raise ApiError(404, "topic_not_found", "Тема не найдена")

    _enforce_free_limit(db, user)

    stmt = select(Question.id).where(Question.subject_id == subject.id,
                                     Question.grade == user.grade, *servable_filter())
    if topic_id is not None:
        stmt = stmt.where(Question.topic_id == topic_id)
    if difficulty:
        stmt = stmt.where(Question.difficulty == difficulty)
    ids = list(db.execute(stmt).scalars())
    if not ids:
        raise ApiError(404, "no_questions", "Для этого класса и предмета пока нет вопросов")
    chosen = random.sample(ids, min(count, len(ids)))

    session_lang = _normalize_lang(language or user.language)

    # Одна активная попытка на пользователя: прежние помечаются abandoned (без XP).
    db.execute(update(QuizAttempt)
               .where(QuizAttempt.user_id == user.id, QuizAttempt.status == "active")
               .values(status="abandoned"))
    attempt = QuizAttempt(user_id=user.id, subject_id=subject.id, topic_id=topic_id,
                          grade=user.grade, difficulty=difficulty,
                          language=session_lang, num_questions=len(chosen))
    db.add(attempt)
    db.flush()
    for pos, qid in enumerate(chosen):
        db.add(AttemptItem(attempt_id=attempt.id, position=pos, question_id=qid))
    db.commit()
    return session_view(db, user, attempt.id)


def session_view(db: Session, user: User, attempt_id: str) -> dict:
    attempt = _load_attempt(db, user, attempt_id)
    answered = db.execute(
        select(func.count()).select_from(AttemptItem)
        .where(AttemptItem.attempt_id == attempt.id, AttemptItem.answered_at.is_not(None))
    ).scalar_one()
    current = None
    if attempt.status == "active" and not _is_expired(attempt):
        item = _current_item(db, attempt.id)
        if item is not None:
            if item.served_at is None:
                item.served_at = utcnow()
                db.commit()
            current = question_view(db.get(Question, item.question_id), attempt.language)
    return {
        "session_id": attempt.id,
        "status": attempt.status,
        "expired": attempt.status == "active" and _is_expired(attempt),
        "language": _normalize_lang(attempt.language),
        "total": attempt.num_questions,
        "answered": answered,
        "current_question": current,
    }


# ---------- ответ ----------
def submit_answer(db: Session, user: User, attempt_id: str, question_id: int, answer: int | str) -> dict:
    attempt = _load_attempt(db, user, attempt_id, lock=True)
    if attempt.status != "active":
        raise ApiError(409, "session_finished", "Сессия уже завершена")
    if _is_expired(attempt):
        raise ApiError(410, "session_expired", "Время сессии истекло — завершите её, чтобы увидеть результат")

    item = _current_item(db, attempt.id)
    if item is None:
        raise ApiError(409, "all_answered", "На все вопросы уже отвечено — завершите сессию")
    if item.question_id != question_id:
        # повторная отправка на уже отвеченный вопрос или попытка ответить не по порядку
        raise ApiError(409, "wrong_question", "Этот вопрос сейчас не ожидает ответа")

    q = db.get(Question, item.question_id)
    if q.question_type == "single":
        options = q.options_uz or q.options_ru or []
        if isinstance(answer, bool) or not isinstance(answer, int) or not 0 <= answer < len(options):
            raise ApiError(422, "invalid_answer", "Неверный вариант ответа")
        is_correct = answer == q.correct_option
        stored = str(answer)
    else:
        try:
            value = scoring.parse_number(answer)
        except ValueError:
            raise ApiError(422, "invalid_answer", "Введите число") from None
        is_correct = scoring.is_numeric_correct(value, q.correct_numeric, q.tolerance)
        stored = f"{value:g}"

    now = utcnow()
    item.served_at = item.served_at or now
    item.answered_at = now
    item.given_answer = stored
    item.is_correct = is_correct
    db.commit()

    lang = _normalize_lang(attempt.language)
    nxt = _current_item(db, attempt.id)
    return {
        "is_correct": is_correct,
        "correct_answer": _correct_display(q, lang),
        "correct_option": q.correct_option if q.question_type == "single" else None,
        "explanation": _pick(lang, q.explanation_uz, q.explanation_ru),
        "has_next": nxt is not None,
    }


# ---------- завершение ----------
def finish_attempt(db: Session, user: User, attempt_id: str) -> dict:
    attempt = _load_attempt(db, user, attempt_id, lock=True)
    if attempt.status == "finished":
        return build_result(db, attempt)  # идемпотентно: XP повторно не начисляется
    if attempt.status != "active":
        raise ApiError(409, "session_abandoned", "Сессия была заменена новой")

    items = db.execute(select(AttemptItem).where(AttemptItem.attempt_id == attempt.id)).scalars().all()
    answered = sum(1 for i in items if i.answered_at is not None)
    correct = sum(1 for i in items if i.is_correct)
    total = attempt.num_questions

    # серия занятий и бонус за регулярность (раз в день)
    today = today_tashkent()
    bonus = 0
    if user.last_active_date != today:
        user.streak_days = user.streak_days + 1 if user.last_active_date == today - timedelta(days=1) else 1
        user.last_active_date = today
        bonus = scoring.streak_bonus(user.streak_days)

    earned = scoring.calc_attempt_xp(correct, total, answered)
    if earned > 0:
        earned += bonus
    already = db.execute(
        select(func.coalesce(func.sum(XPTransaction.amount), 0))
        .where(XPTransaction.user_id == user.id,
               XPTransaction.created_at >= _day_start_utc_naive(today))
    ).scalar_one()
    awarded = scoring.apply_daily_cap(earned, int(already), get_settings().daily_xp_cap)

    attempt.status = "finished"
    attempt.finished_at = utcnow()
    attempt.correct_count = correct
    attempt.xp_awarded = awarded
    if awarded > 0:
        db.add(XPTransaction(user_id=user.id, amount=awarded, reason="quiz_attempt",
                             ref_type="attempt", ref_id=attempt.id))
        user.xp += awarded
    try:
        db.commit()
    except IntegrityError:  # параллельное завершение: награда уже записана
        db.rollback()
        attempt = _load_attempt(db, user, attempt_id)
    return build_result(db, attempt)


def build_result(db: Session, attempt: QuizAttempt) -> dict:
    lang = _normalize_lang(attempt.language)
    rows = db.execute(
        select(AttemptItem, Question)
        .join(Question, Question.id == AttemptItem.question_id)
        .where(AttemptItem.attempt_id == attempt.id)
        .order_by(AttemptItem.position)
    ).all()
    total = attempt.num_questions
    correct = attempt.correct_count
    review, topic_ids = [], set()
    for item, q in rows:
        if item.is_correct:
            continue
        if q.topic_id:
            topic_ids.add(q.topic_id)
        review.append({
            "statement": _pick(lang, q.statement_uz, q.statement_ru),
            "your_answer": item.given_answer,
            "answered": item.answered_at is not None,
            "correct_answer": _correct_display(q, lang),
            "explanation": _pick(lang, q.explanation_uz, q.explanation_ru),
        })
    topics = []
    if topic_ids:
        for t in db.execute(select(Topic).where(Topic.id.in_(topic_ids))).scalars():
            topics.append(_pick(lang, t.name_uz, t.name_ru))
    duration = int((attempt.finished_at - attempt.started_at).total_seconds()) if attempt.finished_at else 0
    return {
        "session_id": attempt.id,
        "total": total,
        "correct": correct,
        "wrong": total - correct,
        "percent": round(100 * correct / total) if total else 0,
        "xp_awarded": attempt.xp_awarded,
        "duration_seconds": duration,
        "topics_to_review": sorted(topics),
        "review": review,
    }