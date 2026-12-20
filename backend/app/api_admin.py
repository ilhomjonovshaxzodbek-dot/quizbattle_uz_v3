"""Admin panel API. Faqat role=admin. Har bir o'zgarish audit logga yoziladi."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from .api import get_current_user
from .core.errors import ApiError
from .db import get_db
from .models import (AdSlot, Announcement, AuditLog, Payment, Plan, Question, QuizAttempt, Subject, Topic,
                     User, utcnow)
from .services import appconfig
from .services.quiz import _day_start_utc_naive, today_tashkent
from .services.users import is_premium


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise ApiError(404, "not_found", "Not found")  # admin mavjudligini yashiramiz
    return user


router = APIRouter(prefix="/api/v1/admin", tags=["admin"], dependencies=[Depends(require_admin)])


def row(obj: Any) -> dict:
    out = {}
    for c in obj.__table__.columns:
        v = getattr(obj, c.name)
        out[c.name] = v.isoformat() if hasattr(v, "isoformat") else v
    return out


def audit(db: Session, admin: User, action: str, target: str = "", detail: dict | None = None) -> None:
    db.add(AuditLog(admin_id=admin.id, action=action, target=target, detail=detail))
    db.commit()


def pick(data: dict, allowed: set[str]) -> dict:
    if not isinstance(data, dict):
        raise ApiError(422, "validation_error", "Noto'g'ri ma'lumot")
    return {k: v for k, v in data.items() if k in allowed}


def _apply(obj: Any, data: dict, allowed: set[str]) -> None:
    for k, v in pick(data, allowed).items():
        col = obj.__table__.columns[k]
        if v is None and not col.nullable:
            continue
        setattr(obj, k, v)


# ---------- statistika ----------
@router.get("/stats")
def stats(db: Session = Depends(get_db)) -> dict:
    now = utcnow()
    day0 = _day_start_utc_naive(today_tashkent())
    count = lambda stmt: db.execute(stmt).scalar_one()  # noqa: E731
    users_total = count(select(func.count()).select_from(User))
    premium_now = count(select(func.count()).select_from(User).where(User.premium_until > now))
    return {
        "users_total": users_total,
        "users_today": count(select(func.count()).select_from(User).where(User.created_at >= day0)),
        "active_today": count(select(func.count(func.distinct(QuizAttempt.user_id))).where(QuizAttempt.started_at >= day0)),
        "premium_users": premium_now,
        "attempts_today": count(select(func.count()).select_from(QuizAttempt).where(QuizAttempt.started_at >= day0)),
        "questions_total": count(select(func.count()).select_from(Question)),
        "questions_published": count(select(func.count()).select_from(Question).where(Question.status == "published")),
        "stars_total": count(select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.status == "paid")),
        "payments_paid": count(select(func.count()).select_from(Payment).where(Payment.status == "paid")),
    }


# ---------- foydalanuvchilar ----------
USER_EDIT = {"display_name", "grade", "xp", "hidden_from_leaderboard", "is_banned", "role", "language"}


def user_row(u: User) -> dict:
    d = row(u)
    d["is_premium"] = is_premium(u)
    return d


@router.get("/users")
def list_users(q: str = Query(default="", max_length=40), page: int = Query(default=1, ge=1),
               db: Session = Depends(get_db)) -> dict:
    stmt = select(User)
    if q:
        like = f"%{q}%"
        conds = [User.display_name.ilike(like), User.public_id.ilike(like)]
        if q.isdigit():
            conds.append(User.telegram_id == int(q))
        stmt = stmt.where(or_(*conds))
    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    items = db.execute(stmt.order_by(User.id.desc()).limit(30).offset((page - 1) * 30)).scalars()
    return {"total": total, "items": [user_row(u) for u in items]}


@router.patch("/users/{user_id}")
def edit_user(user_id: int, body: dict, admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    u = db.get(User, user_id)
    if u is None:
        raise ApiError(404, "not_found", "Foydalanuvchi topilmadi")
    data = pick(body, USER_EDIT | {"premium_days"})
    if u.id == admin.id and (data.get("is_banned") or data.get("role") == "user"):
        raise ApiError(409, "self_lockout", "O'zingizni bloklab yoki adminlikdan olib bo'lmaydi")
    if "role" in data and data["role"] not in ("user", "admin"):
        raise ApiError(422, "validation_error", "Rol noto'g'ri")
    days = data.pop("premium_days", None)
    if days is not None:
        days = int(days)
        if days == 0:
            u.premium_until = None
        elif days > 0:
            appconfig.activate_premium(db, u, min(days, 3650))
            db.add(Payment(user_id=u.id, provider="admin", amount=0, currency="-", status="paid", paid_at=utcnow()))
    for k in ("xp",):
        if k in data:
            data[k] = max(0, int(data[k]))
    _apply(u, data, USER_EDIT)
    db.commit()
    audit(db, admin, "user.edit", str(u.id), {**data, "premium_days": days})
    return user_row(u)


# ---------- umumiy CRUD (fan, mavzu, tarif, reklama, e'lon) ----------
def crud(path: str, model, allowed: set[str], required: set[str], order=None):
    @router.get(f"/{path}", name=f"list_{path}")
    def _list(db: Session = Depends(get_db)) -> list[dict]:
        stmt = select(model).order_by(order if order is not None else model.id)
        return [row(o) for o in db.execute(stmt).scalars()]

    @router.post(f"/{path}", status_code=201, name=f"create_{path}")
    def _create(body: dict, admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
        data = pick(body, allowed)
        if not required <= {k for k, v in data.items() if v not in (None, "")}:
            raise ApiError(422, "validation_error", f"Majburiy maydonlar: {', '.join(sorted(required))}")
        obj = model(**data)
        db.add(obj)
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise ApiError(409, "conflict", "Bunday yozuv allaqachon mavjud yoki ma'lumot noto'g'ri") from None
        audit(db, admin, f"{path}.create", str(obj.id), data)
        return row(obj)

    @router.patch(f"/{path}/{{item_id}}", name=f"edit_{path}")
    def _edit(item_id: int, body: dict, admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
        obj = db.get(model, item_id)
        if obj is None:
            raise ApiError(404, "not_found", "Topilmadi")
        _apply(obj, body, allowed)
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise ApiError(409, "conflict", "Saqlab bo'lmadi (takroriy qiymat?)") from None
        audit(db, admin, f"{path}.edit", str(item_id), pick(body, allowed))
        return row(obj)

    @router.delete(f"/{path}/{{item_id}}", name=f"delete_{path}")
    def _delete(item_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
        obj = db.get(model, item_id)
        if obj is None:
            raise ApiError(404, "not_found", "Topilmadi")
        db.delete(obj)
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise ApiError(409, "in_use", "Bu yozuv ishlatilmoqda — avval bog'liq ma'lumotlarni o'chiring yoki o'chirib qo'ying") from None
        audit(db, admin, f"{path}.delete", str(item_id))
        return {"ok": True}


crud("subjects", Subject, {"code", "name_uz", "name_ru", "icon", "sort_order"}, {"code", "name_uz", "name_ru"}, Subject.sort_order)
crud("topics", Topic, {"subject_id", "code", "name_uz", "name_ru"}, {"subject_id", "code", "name_uz", "name_ru"})
crud("plans", Plan, {"code", "name_uz", "name_ru", "days", "price_stars", "price_uzs", "features", "active", "sort_order"},
     {"code", "name_uz", "days"}, Plan.sort_order)
crud("ads", AdSlot, {"placement", "provider", "block_id", "image_url", "link_url", "enabled", "hide_for_premium"},
     {"placement"})
crud("announcements", Announcement, {"kind", "title_uz", "title_ru", "body_uz", "body_ru", "active"}, {"title_uz"})


# ---------- savollar ----------
Q_FIELDS = {"subject_id", "topic_id", "grade", "difficulty", "question_type", "statement_uz", "statement_ru",
            "options_uz", "options_ru", "correct_option", "correct_numeric", "tolerance", "unit",
            "explanation_uz", "explanation_ru", "source_title", "source_url", "source_page",
            "verification_status", "status"}


def _defaults(d: dict) -> None:
    d.setdefault("status", "draft")
    d.setdefault("difficulty", "easy")
    for k in ("statement_ru", "explanation_uz", "explanation_ru"):
        d.setdefault(k, "")


def validate_question(d: dict) -> None:
    if d.get("question_type") == "single":
        opts = d.get("options_uz") or []
        if not isinstance(opts, list) or len(opts) < 2:
            raise ApiError(422, "validation_error", "Kamida 2 ta variant kerak")
        co = d.get("correct_option")
        if not isinstance(co, int) or not 0 <= co < len(opts):
            raise ApiError(422, "validation_error", "To'g'ri javob indeksi noto'g'ri")
    elif d.get("question_type") == "numeric":
        if d.get("correct_numeric") is None:
            raise ApiError(422, "validation_error", "To'g'ri son kerak")
    else:
        raise ApiError(422, "validation_error", "Savol turi: single yoki numeric")
    if d.get("difficulty", "easy") not in ("easy", "medium", "hard"):
        raise ApiError(422, "validation_error", "Qiyinlik noto'g'ri")
    if not (5 <= int(d.get("grade", 0)) <= 11):
        raise ApiError(422, "validation_error", "Sinf 5–11 oralig'ida bo'lishi kerak")
    if not str(d.get("statement_uz", "")).strip():
        raise ApiError(422, "validation_error", "Savol matni bo'sh")


@router.get("/questions")
def list_questions(subject_id: int | None = None, grade: int | None = None, status: str | None = None,
                   q: str = Query(default="", max_length=60), page: int = Query(default=1, ge=1),
                   db: Session = Depends(get_db)) -> dict:
    stmt = select(Question)
    if subject_id:
        stmt = stmt.where(Question.subject_id == subject_id)
    if grade:
        stmt = stmt.where(Question.grade == grade)
    if status:
        stmt = stmt.where(Question.status == status)
    if q:
        stmt = stmt.where(Question.statement_uz.ilike(f"%{q}%"))
    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    items = db.execute(stmt.order_by(Question.id.desc()).limit(30).offset((page - 1) * 30)).scalars()
    return {"total": total, "items": [row(o) for o in items]}


@router.post("/questions", status_code=201)
def create_question(body: dict, admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    data = pick(body, Q_FIELDS)
    _defaults(data)
    validate_question(data)
    obj = Question(**data)
    db.add(obj)
    db.commit()
    audit(db, admin, "question.create", str(obj.id))
    return row(obj)


@router.patch("/questions/{qid}")
def edit_question(qid: int, body: dict, admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    obj = db.get(Question, qid)
    if obj is None:
        raise ApiError(404, "not_found", "Savol topilmadi")
    merged = {**row(obj), **pick(body, Q_FIELDS)}
    validate_question(merged)
    _apply(obj, body, Q_FIELDS)
    db.commit()
    audit(db, admin, "question.edit", str(qid), pick(body, {"status", "verification_status"}))
    return row(obj)


@router.delete("/questions/{qid}")
def archive_question(qid: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    obj = db.get(Question, qid)
    if obj is None:
        raise ApiError(404, "not_found", "Savol topilmadi")
    obj.status = "archived"  # javoblar tarixi saqlanishi uchun o'chirilmaydi
    db.commit()
    audit(db, admin, "question.archive", str(qid))
    return {"ok": True}


@router.post("/questions/import")
def import_questions(body: dict, admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    """Ommaviy import: {"items": [savol, ...]} — har biri tekshiriladi, noto'g'rilari qaytariladi."""
    items = body.get("items")
    if not isinstance(items, list) or len(items) > 500:
        raise ApiError(422, "validation_error", "items — ro'yxat (maks. 500)")
    added, errors = 0, []
    for i, raw in enumerate(items):
        try:
            d = pick(raw, Q_FIELDS)
            _defaults(d)
            validate_question(d)
            db.add(Question(**d))
            added += 1
        except ApiError as e:
            errors.append({"index": i, "error": e.message})
        except Exception:
            errors.append({"index": i, "error": "noto'g'ri format"})
    db.commit()
    audit(db, admin, "question.import", "", {"added": added, "errors": len(errors)})
    return {"added": added, "errors": errors[:50]}


# ---------- sozlamalar, to'lovlar, jurnal ----------
@router.get("/settings")
def get_settings_(db: Session = Depends(get_db)) -> dict:
    return appconfig.get_all(db)


@router.put("/settings")
def put_settings(body: dict, admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    out = appconfig.set_many(db, body)
    audit(db, admin, "settings.update", "", pick(body, set(appconfig.DEFAULTS)))
    return out


@router.get("/payments")
def payments(page: int = Query(default=1, ge=1), db: Session = Depends(get_db)) -> dict:
    total = db.execute(select(func.count()).select_from(Payment)).scalar_one()
    items = db.execute(select(Payment).order_by(Payment.id.desc()).limit(30).offset((page - 1) * 30)).scalars()
    return {"total": total, "items": [row(p) for p in items]}


@router.get("/audit")
def audit_log(db: Session = Depends(get_db)) -> list[dict]:
    return [row(a) for a in db.execute(select(AuditLog).order_by(AuditLog.id.desc()).limit(100)).scalars()]
