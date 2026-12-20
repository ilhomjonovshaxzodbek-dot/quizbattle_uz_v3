"""Сервис дуэлей 1 на 1: создание/приглашение по коду, быстрый поиск, ответы и итог."""
from __future__ import annotations

import random
import string

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import get_settings
from ..core import scoring
from ..core.errors import ApiError
from ..models import Duel, DuelParticipant, Question, Subject, User, XPTransaction, utcnow
from .catalog import servable_filter
from .quiz import _correct_display, _day_start_utc_naive, _normalize_lang, _pick, question_view, today_tashkent


def _generate_code(db: Session, length: int = 6) -> str:
    alphabet = string.ascii_uppercase + string.digits
    for _ in range(25):
        code = "".join(random.choices(alphabet, k=length))
        exists = db.execute(select(Duel.id).where(Duel.code == code)).scalar_one_or_none()
        if not exists:
            return code
    raise ApiError(500, "code_generation_failed", "Не удалось сгенерировать код дуэли")


def _pick_question_ids(
    db: Session,
    *,
    subject_code: str,
    grade: int,
    difficulty: str | None,
    count: int,
) -> list[int]:
    subject = db.execute(select(Subject).where(Subject.code == subject_code)).scalar_one_or_none()
    if subject is None:
        raise ApiError(404, "subject_not_found", "Предмет не найден")

    stmt = select(Question.id).where(
        Question.subject_id == subject.id,
        Question.grade == grade,
        *servable_filter(),
    )
    if difficulty:
        stmt = stmt.where(Question.difficulty == difficulty)

    ids = list(db.execute(stmt).scalars())
    if not ids:
        raise ApiError(404, "no_questions", "Для этого класса и предмета пока нет вопросов")

    return random.sample(ids, min(count, len(ids)))


def _user_brief(db: Session, user_id: int | None) -> dict | None:
    if user_id is None:
        return None
    u = db.get(User, user_id)
    if u is None:
        return None
    return {
        "id": u.id,
        "public_id": u.public_id,
        "display_name": u.display_name,
        "avatar": u.avatar,
        "grade": u.grade,
        "xp": u.xp,
    }


def _participant_view(p: DuelParticipant | None, total_questions: int) -> dict | None:
    if p is None:
        return None
    answered_count = len(p.answers or {})
    return {
        "user_id": p.user_id,
        "answered": answered_count,
        "total": total_questions,
        "correct": p.correct_count,
        "duration_seconds": p.duration_seconds,
        "xp_awarded": p.xp_awarded,
        "finished": p.finished_at is not None,
    }


def _evaluate_duel_if_ready(db: Session, duel: Duel, p1: DuelParticipant, p2: DuelParticipant | None) -> None:
    """Подводит итог дуэли и начисляет XP на сервере, когда оба участника завершили."""
    if p2 is None or p1.finished_at is None or p2.finished_at is None:
        return

    duel.status = "finished"
    duel.finished_at = duel.finished_at or utcnow()

    # Сначала сравниваем число верных ответов; при равенстве — меньшее время
    if p1.correct_count > p2.correct_count:
        winner_id, loser_id, is_draw = p1.user_id, p2.user_id, False
    elif p2.correct_count > p1.correct_count:
        winner_id, loser_id, is_draw = p2.user_id, p1.user_id, False
    else:
        if p1.duration_seconds < p2.duration_seconds:
            winner_id, loser_id, is_draw = p1.user_id, p2.user_id, False
        elif p2.duration_seconds < p1.duration_seconds:
            winner_id, loser_id, is_draw = p2.user_id, p1.user_id, False
        else:
            winner_id, loser_id, is_draw = None, None, True

    duel.winner_id = winner_id
    duel.is_draw = is_draw

    today = today_tashkent()
    daily_cap = get_settings().daily_xp_cap

    for p in (p1, p2):
        if p.xp_awarded > 0:
            continue
        base_xp = scoring.calc_attempt_xp(p.correct_count, duel.num_questions, len(p.answers or {}))
        if is_draw:
            extra_xp = 15
            reason = "duel_draw"
        elif p.user_id == winner_id:
            extra_xp = 30
            reason = "duel_win"
        else:
            extra_xp = 10
            reason = "duel_loss"

        raw_xp = base_xp + extra_xp
        u = db.get(User, p.user_id)
        if u is None:
            continue

        # Учитываем дневной лимит XP пользователя
        already = db.execute(
            select(func.coalesce(func.sum(XPTransaction.amount), 0)).where(
                XPTransaction.user_id == u.id,
                XPTransaction.created_at >= _day_start_utc_naive(today),
            )
        ).scalar_one()
        awarded = scoring.apply_daily_cap(raw_xp, int(already), daily_cap)
        p.xp_awarded = awarded
        if awarded > 0:
            db.add(
                XPTransaction(
                    user_id=u.id,
                    amount=awarded,
                    reason=reason,
                    ref_type="duel",
                    ref_id=f"{duel.id}:{u.id}",
                )
            )
            u.xp += awarded


def duel_view(db: Session, duel: Duel, viewer_user_id: int) -> dict:
    p_creator = db.execute(
        select(DuelParticipant).where(DuelParticipant.duel_id == duel.id, DuelParticipant.user_id == duel.creator_id)
    ).scalar_one_or_none()
    p_opponent = (
        db.execute(
            select(DuelParticipant).where(DuelParticipant.duel_id == duel.id, DuelParticipant.user_id == duel.opponent_id)
        ).scalar_one_or_none()
        if duel.opponent_id is not None
        else None
    )

    my_p = p_creator if viewer_user_id == duel.creator_id else p_opponent
    answered_ids = set((my_p.answers or {}).keys()) if my_p else set()

    q_map: dict[int, Question] = {}
    if duel.question_ids:
        for q in db.execute(select(Question).where(Question.id.in_(duel.question_ids))).scalars():
            q_map[q.id] = q

    duel_lang = _normalize_lang(duel.language)
    questions_payload = []
    for qid in duel.question_ids or []:
        q = q_map.get(qid)
        if q:
            item = question_view(q, duel_lang)
            item["answered"] = str(qid) in answered_ids
            questions_payload.append(item)

    return {
        "duel_id": duel.id,
        "code": duel.code,
        "mode": duel.mode,
        "status": duel.status,
        "subject": duel.subject_code,
        "grade": duel.grade,
        "difficulty": duel.difficulty,
        "language": duel_lang,
        "num_questions": duel.num_questions,
        "is_draw": duel.is_draw,
        "winner_id": duel.winner_id,
        "creator": _user_brief(db, duel.creator_id),
        "opponent": _user_brief(db, duel.opponent_id),
        "creator_progress": _participant_view(p_creator, duel.num_questions),
        "opponent_progress": _participant_view(p_opponent, duel.num_questions),
        "questions": questions_payload,
    }


def _load_duel_for_member(db: Session, duel_id: str, user_id: int) -> Duel:
    duel = db.get(Duel, duel_id)
    if duel is None:
        raise ApiError(404, "duel_not_found", "Дуэль не найдена")
    if user_id not in (duel.creator_id, duel.opponent_id):
        raise ApiError(403, "forbidden", "Вы не являетесь участником этой дуэли")
    return duel


def create_duel(
    db: Session,
    user: User,
    *,
    subject_code: str,
    grade: int | None,
    difficulty: str | None,
    count: int,
    language: str | None,
) -> dict:
    target_grade = grade or user.grade
    if target_grade is None:
        raise ApiError(409, "grade_required", "Сначала выберите класс")

    q_ids = _pick_question_ids(
        db,
        subject_code=subject_code,
        grade=target_grade,
        difficulty=difficulty,
        count=count,
    )
    duel_lang = _normalize_lang(language or user.language)
    duel = Duel(
        code=_generate_code(db),
        mode="invite",
        creator_id=user.id,
        subject_code=subject_code,
        grade=target_grade,
        difficulty=difficulty,
        language=duel_lang,
        num_questions=len(q_ids),
        question_ids=q_ids,
        status="waiting",
    )
    db.add(duel)
    db.flush()
    db.add(DuelParticipant(duel_id=duel.id, user_id=user.id))
    db.commit()
    db.refresh(duel)
    return duel_view(db, duel, user.id)


def join_duel_by_code(db: Session, user: User, *, code: str) -> dict:
    norm_code = code.strip().upper()
    duel = db.execute(select(Duel).where(Duel.code == norm_code)).scalar_one_or_none()
    if duel is None:
        raise ApiError(404, "duel_not_found", "Дуэль с таким кодом не найдена")
    if duel.creator_id == user.id:
        return duel_view(db, duel, user.id)
    if duel.opponent_id is not None and duel.opponent_id != user.id:
        raise ApiError(409, "duel_full", "В этой дуэли уже есть соперник")

    if duel.opponent_id is None:
        duel.opponent_id = user.id
        duel.status = "active"
        duel.started_at = duel.started_at or utcnow()
        db.add(DuelParticipant(duel_id=duel.id, user_id=user.id))
        db.commit()
        db.refresh(duel)
    return duel_view(db, duel, user.id)


def matchmaking_duel(
    db: Session,
    user: User,
    *,
    subject_code: str,
    grade: int | None,
    difficulty: str | None,
    count: int,
    language: str | None,
) -> dict:
    target_grade = grade or user.grade
    if target_grade is None:
        raise ApiError(409, "grade_required", "Сначала выберите класс")

    # Ищем открытую дуэль в ожидании соперника по тому же классу и предмету
    stmt = (
        select(Duel)
        .where(
            Duel.status == "waiting",
            Duel.opponent_id.is_(None),
            Duel.creator_id != user.id,
            Duel.grade == target_grade,
            Duel.subject_code == subject_code,
        )
        .order_by(Duel.created_at.asc())
        .limit(1)
    )
    candidate = db.execute(stmt).scalar_one_or_none()

    if candidate is not None:
        candidate.opponent_id = user.id
        candidate.status = "active"
        candidate.started_at = candidate.started_at or utcnow()
        db.add(DuelParticipant(duel_id=candidate.id, user_id=user.id))
        db.commit()
        db.refresh(candidate)
        return duel_view(db, candidate, user.id)

    # Если свободного соперника пока нет — создаём комнату ожидания для быстрого подбора
    q_ids = _pick_question_ids(
        db,
        subject_code=subject_code,
        grade=target_grade,
        difficulty=difficulty,
        count=count,
    )
    duel_lang = _normalize_lang(language or user.language)
    duel = Duel(
        code=_generate_code(db),
        mode="matchmaking",
        creator_id=user.id,
        subject_code=subject_code,
        grade=target_grade,
        difficulty=difficulty,
        language=duel_lang,
        num_questions=len(q_ids),
        question_ids=q_ids,
        status="waiting",
    )
    db.add(duel)
    db.flush()
    db.add(DuelParticipant(duel_id=duel.id, user_id=user.id))
    db.commit()
    db.refresh(duel)
    return duel_view(db, duel, user.id)


def get_duel(db: Session, user: User, duel_id: str) -> dict:
    duel = _load_duel_for_member(db, duel_id, user.id)
    return duel_view(db, duel, user.id)


def submit_duel_answer(
    db: Session,
    user: User,
    duel_id: str,
    *,
    question_id: int,
    answer: int | str,
) -> dict:
    duel = _load_duel_for_member(db, duel_id, user.id)
    if duel.status == "finished":
        raise ApiError(409, "duel_finished", "Дуэль уже завершена")
    if question_id not in (duel.question_ids or []):
        raise ApiError(404, "question_not_in_duel", "Вопрос не относится к этой дуэли")

    p = db.execute(
        select(DuelParticipant).where(DuelParticipant.duel_id == duel.id, DuelParticipant.user_id == user.id)
    ).scalar_one_or_none()
    if p is None:
        raise ApiError(404, "participant_not_found", "Участник не найден")
    if p.finished_at is not None:
        raise ApiError(409, "already_finished", "Вы уже завершили свой раунд")

    answers = dict(p.answers or {})
    q_key = str(question_id)
    if q_key in answers:
        raise ApiError(409, "already_answered", "На этот вопрос вы уже ответили")

    q = db.get(Question, question_id)
    if q is None:
        raise ApiError(404, "question_not_found", "Вопрос не найден")

    if q.question_type == "single":
        options = q.options_uz or q.options_ru or []
        if isinstance(answer, bool) or not isinstance(answer, int) or not 0 <= answer < len(options):
            raise ApiError(422, "invalid_answer", "Неверный вариант ответа")
        is_correct = answer == q.correct_option
    else:
        try:
            value = scoring.parse_number(answer)
        except ValueError:
            raise ApiError(422, "invalid_answer", "Введите число") from None
        is_correct = scoring.is_numeric_correct(value, q.correct_numeric, q.tolerance)

    answers[q_key] = {"answer": answer, "is_correct": is_correct}
    p.answers = answers
    p.correct_count = sum(1 for v in answers.values() if v.get("is_correct"))
    db.commit()

    lang = _normalize_lang(duel.language)
    return {
        "is_correct": is_correct,
        "correct_answer": _correct_display(q, lang),
        "correct_option": q.correct_option if q.question_type == "single" else None,
        "explanation": _pick(lang, q.explanation_uz, q.explanation_ru),
        "answered": len(answers),
        "total": duel.num_questions,
    }


def finish_duel_round(db: Session, user: User, duel_id: str, duration_seconds: int = 0) -> dict:
    duel = _load_duel_for_member(db, duel_id, user.id)

    p_creator = db.execute(
        select(DuelParticipant).where(DuelParticipant.duel_id == duel.id, DuelParticipant.user_id == duel.creator_id)
    ).scalar_one_or_none()
    p_opponent = (
        db.execute(
            select(DuelParticipant).where(DuelParticipant.duel_id == duel.id, DuelParticipant.user_id == duel.opponent_id)
        ).scalar_one_or_none()
        if duel.opponent_id is not None
        else None
    )

    my_p = p_creator if user.id == duel.creator_id else p_opponent
    if my_p is None:
        raise ApiError(404, "participant_not_found", "Участник не найден")

    if my_p.finished_at is None:
        my_p.finished_at = utcnow()
        my_p.duration_seconds = max(0, int(duration_seconds or 0))
        if p_creator and p_opponent:
            try:
                _evaluate_duel_if_ready(db, duel, p_creator, p_opponent)
                db.commit()
            except IntegrityError:
                db.rollback()
        else:
            db.commit()

    db.refresh(duel)
    return duel_view(db, duel, user.id)