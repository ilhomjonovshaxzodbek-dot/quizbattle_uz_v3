"""HTTP-слой: только разбор запроса, авторизация и вызов сервисов."""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from . import schemas
from .config import get_settings
from .core import security, telegram_auth
from .core.errors import ApiError
from .core.ratelimit import limiter
from .db import get_db
from .models import User
from .services import catalog, duels, leaderboard, quiz, users

router = APIRouter(prefix="/api/v1")


# ---------- зависимости ----------
def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        raise ApiError(401, "unauthorized", "Требуется авторизация")
    try:
        uid = security.verify_token(header[7:].strip(), get_settings().app_secret)
    except security.TokenError:
        raise ApiError(401, "unauthorized", "Недействительный или просроченный токен") from None
    user = db.get(User, uid)
    if user is None:
        raise ApiError(401, "unauthorized", "Пользователь не найден")
    if user.is_banned:
        raise ApiError(403, "banned", "Akkaunt bloklangan")
    return user


def limit(name: str, per_minute: int):
    def dep(user: User = Depends(get_current_user)) -> None:
        limiter.check(f"{name}:{user.id}", per_minute)
    return dep


def _ip_limit(request: Request, name: str, per_minute: int) -> None:
    # За reverse proxy нужен корректный client IP (uvicorn --proxy-headers + доверенный прокси).
    ip = request.client.host if request.client else "unknown"
    limiter.check(f"{name}:{ip}", per_minute)


def _auth_response(db: Session, user: User) -> dict:
    from .api_app import issue_auth  # rol ADMIN_TELEGRAM_IDS bo'yicha sinxronlanadi
    if user.is_banned:
        raise ApiError(403, "banned", "Akkaunt bloklangan")
    return issue_auth(db, user)


# ---------- служебное ----------
@router.get("/health", tags=["system"])
def health(db: Session = Depends(get_db)) -> dict:
    from sqlalchemy import text
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


# ---------- авторизация ----------
@router.post("/auth/telegram", tags=["auth"])
def auth_telegram(body: schemas.TelegramAuthIn, request: Request, db: Session = Depends(get_db)) -> dict:
    _ip_limit(request, "auth", 30)
    s = get_settings()
    try:
        data = telegram_auth.validate_init_data(body.init_data, s.bot_token, s.init_data_max_age)
    except telegram_auth.InitDataError:
        raise ApiError(401, "invalid_init_data", "Не удалось подтвердить Telegram-авторизацию") from None
    return _auth_response(db, users.get_or_create_from_telegram(db, data["user"]))


@router.post("/auth/dev", tags=["auth"], include_in_schema=False)
def auth_dev(body: schemas.DevAuthIn, db: Session = Depends(get_db)) -> dict:
    """Только для локальной разработки (DEV_AUTH_ENABLED=true и APP_ENV!=prod)."""
    if not get_settings().dev_auth_enabled:
        raise ApiError(404, "not_found", "Not found")
    user = users.get_or_create_from_telegram(db, {"id": body.telegram_id, "first_name": body.first_name})
    return _auth_response(db, user)


# ---------- профиль ----------
@router.get("/me", tags=["profile"])
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    view = users.me_view(user)
    view["rank"] = leaderboard.rank_of(db, user)
    return view


@router.patch("/me/settings", tags=["profile"])
def patch_settings(body: schemas.SettingsPatch, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)) -> dict:
    return users.me_view(users.update_settings(db, user, body))


@router.get("/profile/{public_id}", tags=["profile"])
def get_profile(public_id: str, _: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    profile = users.public_profile(db, public_id[:32])
    if profile is None:
        raise ApiError(404, "profile_not_found", "Профиль не найден")
    return profile


# ---------- справочники ----------
@router.get("/subjects", tags=["catalog"])
def get_subjects(grade: int | None = Query(default=None, ge=5, le=11),
                 _: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict]:
    return catalog.list_subjects(db, grade)


@router.get("/grades", tags=["catalog"])
def get_grades(_: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict]:
    return catalog.list_grades(db)


@router.get("/topics", tags=["catalog"])
def get_topics(subject: str = Query(min_length=1, max_length=32), grade: int = Query(ge=5, le=11),
               _: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict]:
    return catalog.list_topics(db, subject, grade)


# ---------- тренировка ----------
@router.post("/quiz/sessions", status_code=201, tags=["quiz"])
def create_session(body: schemas.SessionCreate, user: User = Depends(get_current_user),
                   _rl: None = Depends(limit("session", 20)), db: Session = Depends(get_db)) -> dict:
    return quiz.create_session(db, user, subject_code=body.subject, topic_id=body.topic_id,
                               difficulty=body.difficulty, count=body.count, language=body.language)


@router.get("/quiz/sessions/{session_id}", tags=["quiz"])
def get_session(session_id: str, user: User = Depends(get_current_user),
                db: Session = Depends(get_db)) -> dict:
    return quiz.session_view(db, user, session_id[:32])


@router.post("/quiz/sessions/{session_id}/answers", tags=["quiz"])
def post_answer(session_id: str, body: schemas.AnswerIn, user: User = Depends(get_current_user),
                _rl: None = Depends(limit("answer", 60)), db: Session = Depends(get_db)) -> dict:
    return quiz.submit_answer(db, user, session_id[:32], body.question_id, body.answer)


@router.post("/quiz/sessions/{session_id}/finish", tags=["quiz"])
def post_finish(session_id: str, user: User = Depends(get_current_user),
                _rl: None = Depends(limit("finish", 20)), db: Session = Depends(get_db)) -> dict:
    return quiz.finish_attempt(db, user, session_id[:32])


# ---------- дуэли 1 на 1 ----------
@router.post("/duels", status_code=201, tags=["duels"])
def create_duel(body: schemas.DuelCreateIn, user: User = Depends(get_current_user),
                _rl: None = Depends(limit("duel_create", 20)), db: Session = Depends(get_db)) -> dict:
    return duels.create_duel(
        db,
        user,
        subject_code=body.subject,
        grade=body.grade,
        difficulty=body.difficulty,
        count=body.count,
        language=body.language,
    )


@router.post("/duels/matchmaking", tags=["duels"])
def matchmaking_duel(body: schemas.DuelCreateIn, user: User = Depends(get_current_user),
                     _rl: None = Depends(limit("duel_match", 30)), db: Session = Depends(get_db)) -> dict:
    return duels.matchmaking_duel(
        db,
        user,
        subject_code=body.subject,
        grade=body.grade,
        difficulty=body.difficulty,
        count=body.count,
        language=body.language,
    )


@router.post("/duels/join", tags=["duels"])
def join_duel(body: schemas.DuelJoinIn, user: User = Depends(get_current_user),
              _rl: None = Depends(limit("duel_join", 30)), db: Session = Depends(get_db)) -> dict:
    return duels.join_duel_by_code(db, user, code=body.code)


@router.get("/duels/{duel_id}", tags=["duels"])
def get_duel(duel_id: str, user: User = Depends(get_current_user),
             db: Session = Depends(get_db)) -> dict:
    return duels.get_duel(db, user, duel_id[:32])


@router.post("/duels/{duel_id}/answer", tags=["duels"])
def post_duel_answer(duel_id: str, body: schemas.DuelAnswerIn, user: User = Depends(get_current_user),
                     _rl: None = Depends(limit("duel_answer", 90)), db: Session = Depends(get_db)) -> dict:
    return duels.submit_duel_answer(
        db,
        user,
        duel_id[:32],
        question_id=body.question_id,
        answer=body.answer,
    )


@router.post("/duels/{duel_id}/finish", tags=["duels"])
def post_duel_finish(duel_id: str, body: schemas.DuelFinishIn, user: User = Depends(get_current_user),
                     _rl: None = Depends(limit("duel_finish", 20)), db: Session = Depends(get_db)) -> dict:
    return duels.finish_duel_round(
        db,
        user,
        duel_id[:32],
        duration_seconds=body.duration_seconds,
    )


# ---------- рейтинг ----------
@router.get("/leaderboard", tags=["leaderboard"])
def get_leaderboard(scope: Literal["global"] = "global", grade: int | None = Query(default=None, ge=5, le=11),
                    _: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict]:
    return leaderboard.top(db, grade)

# НЕ РЕАЛИЗОВАНО (этапы 5–6): /reports, админ-маршруты, рейтинг по предметам и недельный.

from fastapi import Query
from app.services.dictionary import get_words


@router.get("/dictionary/words", tags=["dictionary"])
def api_dictionary_words(
    topic: str | None = Query(default=None),
    level: str | None = Query(default=None),
    query: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    return get_words(topic=topic, level=level, query=query, limit=limit, offset=offset)
