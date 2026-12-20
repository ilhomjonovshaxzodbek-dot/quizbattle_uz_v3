"""Ilova uchun qo'shimcha API: ochiq konfiguratsiya, premium, bot orqali kirish, bot ichki endpointlari."""
from __future__ import annotations

import hmac
import secrets
from datetime import timedelta

import httpx
from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import get_settings
from .core import security
from .core.errors import ApiError
from .core.ratelimit import limiter
from .db import get_db
from .models import AdSlot, Announcement, LoginToken, Payment, Plan, User, utcnow
from .services import appconfig, users

router = APIRouter(prefix="/api/v1")
LOGIN_TTL = timedelta(minutes=5)


def _optional_user(request: Request, db: Session) -> User | None:
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        return None
    try:
        uid = security.verify_token(header[7:].strip(), get_settings().app_secret)
    except security.TokenError:
        return None
    return db.get(User, uid)


def _get_user(request: Request, db: Session) -> User:
    user = _optional_user(request, db)
    if user is None:
        raise ApiError(401, "unauthorized", "Avtorizatsiya talab qilinadi")
    return user


def sync_role(db: Session, user: User) -> None:
    """ADMIN_TELEGRAM_IDS ro'yxatidagi foydalanuvchi avtomatik admin bo'ladi (parol yo'q)."""
    if user.telegram_id in get_settings().admin_telegram_ids and user.role != "admin":
        user.role = "admin"
        db.commit()


def issue_auth(db: Session, user: User) -> dict:
    s = get_settings()
    sync_role(db, user)
    token = security.issue_token(user.id, s.app_secret, s.session_token_ttl)
    return {"token": token, "token_type": "bearer", "user": users.me_view(user)}


# ---------- ochiq konfiguratsiya ----------
@router.get("/config", tags=["app"])
def public_config(request: Request, db: Session = Depends(get_db)) -> dict:
    user = _optional_user(request, db)
    cfg = appconfig.get_all(db)
    premium = bool(user and users.is_premium(user))
    ads = []
    if cfg["ads_enabled"] and not premium:
        for a in db.execute(select(AdSlot).where(AdSlot.enabled.is_(True))).scalars():
            ads.append({"placement": a.placement, "provider": a.provider, "block_id": a.block_id,
                        "image_url": a.image_url, "link_url": a.link_url})
    ann = db.execute(select(Announcement).where(Announcement.active.is_(True))
                     .order_by(Announcement.id.desc()).limit(5)).scalars()
    plans = []
    if cfg["premium_enabled"]:
        for p in db.execute(select(Plan).where(Plan.active.is_(True)).order_by(Plan.sort_order)).scalars():
            plans.append({"code": p.code, "name_uz": p.name_uz, "name_ru": p.name_ru, "days": p.days,
                          "price_stars": p.price_stars, "price_uzs": p.price_uzs, "features": p.features})
    return {
        "settings": {k: cfg[k] for k in appconfig.PUBLIC_KEYS},
        "ads": ads,
        "plans": plans,
        "announcements": [{"id": a.id, "kind": a.kind, "title_uz": a.title_uz, "title_ru": a.title_ru,
                           "body_uz": a.body_uz, "body_ru": a.body_ru} for a in ann],
        "bot_username": get_settings().bot_username,
    }


# ---------- premium ----------
class CheckoutIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    plan_code: str = Field(min_length=1, max_length=32)


@router.post("/premium/checkout", tags=["premium"])
def premium_checkout(body: CheckoutIn, request: Request, db: Session = Depends(get_db)) -> dict:
    """Telegram Stars (XTR) hisob-faktura havolasini yaratadi. To'lovni bot tasdiqlaydi."""
    user = _get_user(request, db)
    limiter.check(f"checkout:{user.id}", 10)
    if not appconfig.get(db, "premium_enabled"):
        raise ApiError(404, "premium_disabled", "Premium hozircha o'chirilgan")
    plan = db.execute(select(Plan).where(Plan.code == body.plan_code, Plan.active.is_(True))).scalar_one_or_none()
    if plan is None or plan.price_stars <= 0:
        raise ApiError(404, "plan_not_found", "Tarif topilmadi")
    s = get_settings()
    if not s.bot_token:
        raise ApiError(503, "payments_unavailable", "To'lov sozlanmagan")
    pay = Payment(user_id=user.id, plan_id=plan.id, provider="stars", amount=plan.price_stars, currency="XTR")
    db.add(pay)
    db.commit()
    try:
        r = httpx.post(f"https://api.telegram.org/bot{s.bot_token}/createInvoiceLink", timeout=10, json={
            "title": plan.name_uz[:32], "description": f"{plan.days} kun Premium"[:255],
            "payload": f"pay:{pay.id}", "currency": "XTR", "provider_token": "",
            "prices": [{"label": plan.name_uz[:32], "amount": plan.price_stars}],
        })
        link = r.json().get("result")
    except Exception:  # tarmoq xatosi
        link = None
    if not link:
        raise ApiError(502, "invoice_failed", "Hisob-faktura yaratilmadi, keyinroq urinib ko'ring")
    return {"payment_id": pay.id, "invoice_link": link}


# ---------- ilova uchun bot orqali kirish ----------
@router.post("/auth/bot-login/start", tags=["auth"])
def bot_login_start(request: Request, db: Session = Depends(get_db)) -> dict:
    limiter.check(f"botlogin:{request.client.host if request.client else 'x'}", 20)
    code = secrets.token_urlsafe(18)
    db.add(LoginToken(code=code))
    db.commit()
    bot = get_settings().bot_username
    return {"code": code, "bot_link": f"https://t.me/{bot}?start=login_{code}" if bot else None}


@router.get("/auth/bot-login/{code}", tags=["auth"])
def bot_login_poll(code: str, request: Request, db: Session = Depends(get_db)) -> dict:
    limiter.check(f"botpoll:{request.client.host if request.client else 'x'}", 120)
    row = db.get(LoginToken, code[:48])
    if row is None or utcnow() - row.created_at > LOGIN_TTL or row.status == "used":
        raise ApiError(404, "login_expired", "Kod eskirgan, qaytadan urinib ko'ring")
    if row.status != "confirmed" or row.user_id is None:
        return {"status": "pending"}
    user = db.get(User, row.user_id)
    row.status = "used"  # bir martalik
    db.commit()
    if user is None or user.is_banned:
        raise ApiError(403, "banned", "Kirish taqiqlangan")
    return {"status": "ok", **issue_auth(db, user)}


# ---------- bot ichki endpointlari ----------
def _bot_only(x_bot_secret: str = Header(default="")) -> None:
    secret = get_settings().bot_internal_secret
    if not secret or not hmac.compare_digest(x_bot_secret, secret):
        raise ApiError(403, "forbidden", "Ruxsat yo'q")


class LoginConfirmIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=8, max_length=48)
    telegram_id: int = Field(gt=0)
    first_name: str = Field(default="Player", max_length=64)
    language_code: str | None = None


@router.post("/internal/bot/login-confirm", tags=["internal"], include_in_schema=False)
def bot_login_confirm(body: LoginConfirmIn, _: None = Depends(_bot_only), db: Session = Depends(get_db)) -> dict:
    row = db.get(LoginToken, body.code)
    if row is None or row.status != "pending" or utcnow() - row.created_at > LOGIN_TTL:
        raise ApiError(404, "login_expired", "Kod eskirgan")
    user = users.get_or_create_from_telegram(db, {"id": body.telegram_id, "first_name": body.first_name,
                                                  "language_code": body.language_code})
    if user.is_banned:
        raise ApiError(403, "banned", "Kirish taqiqlangan")
    row.user_id, row.status = user.id, "confirmed"
    db.commit()
    return {"ok": True}


class PaymentDoneIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    payload: str = Field(max_length=64)
    telegram_id: int = Field(gt=0)
    charge_id: str = Field(min_length=1, max_length=128)
    amount: int = Field(ge=0)


@router.post("/internal/bot/payment-check", tags=["internal"], include_in_schema=False)
def bot_payment_check(body: PaymentDoneIn, _: None = Depends(_bot_only), db: Session = Depends(get_db)) -> dict:
    """pre_checkout: to'lov mavjud, kutilmoqda va summa to'g'ri ekanini tekshiradi."""
    pay = _payment_from_payload(db, body)
    return {"ok": pay is not None and pay.status == "pending" and pay.amount == body.amount}


@router.post("/internal/bot/payment-done", tags=["internal"], include_in_schema=False)
def bot_payment_done(body: PaymentDoneIn, _: None = Depends(_bot_only), db: Session = Depends(get_db)) -> dict:
    pay = _payment_from_payload(db, body)
    if pay is None or pay.amount != body.amount:
        raise ApiError(404, "payment_not_found", "To'lov topilmadi")
    granted = appconfig.grant_payment_paid(db, pay, body.charge_id)
    return {"ok": True, "granted": granted}


def _payment_from_payload(db: Session, body: PaymentDoneIn) -> Payment | None:
    if not body.payload.startswith("pay:") or not body.payload[4:].isdigit():
        return None
    pay = db.get(Payment, int(body.payload[4:]))
    user = db.get(User, pay.user_id) if pay else None
    if pay is None or user is None or user.telegram_id != body.telegram_id:
        return None
    return pay
