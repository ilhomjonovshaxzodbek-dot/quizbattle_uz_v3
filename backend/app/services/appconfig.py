"""Admin paneldan boshqariladigan sozlamalar va premium mantig'i."""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import AppSetting, Payment, Plan, User, utcnow

DEFAULTS: dict = {
    "free_daily_sessions": 5,        # bepul foydalanuvchi uchun kuniga mashq soni (premium: cheksiz)
    "ads_enabled": True,             # reklamalarni umumiy yoqish/o'chirish
    "premium_enabled": True,
    "duels_enabled": True,
    "dictionary_enabled": True,
    "maintenance": False,
    "maintenance_text": "",
    "app_download_url": "",          # APK yoki do'kon havolasi
    "app_install_prompt": True,      # botda va ilovada "ilovani yuklab oling" tavsiyasi
    "app_version": "1.0.0",
    "min_app_version": "1.0.0",
    "support_link": "",
    "yandex_partner_note": "",
    "season_mode": "auto",           # auto | winter | spring | summer | autumn | none
}

SEASONS = ("auto", "winter", "spring", "summer", "autumn", "none")

PUBLIC_KEYS = ("ads_enabled", "premium_enabled", "duels_enabled", "dictionary_enabled", "maintenance",
               "maintenance_text", "app_download_url", "app_install_prompt", "app_version",
               "min_app_version", "support_link", "free_daily_sessions", "season_mode")

DEFAULT_PLANS = [
    dict(code="month", name_uz="Premium 1 oy", name_ru="Premium 1 месяц", days=30, price_stars=150,
         price_uzs=0, sort_order=1,
         features=["Reklamasiz", "Cheksiz mashqlar", "Premium nishon"]),
    dict(code="year", name_uz="Premium 1 yil", name_ru="Premium 1 год", days=365, price_stars=1200,
         price_uzs=0, sort_order=2,
         features=["Reklamasiz", "Cheksiz mashqlar", "Premium nishon", "Yangi funksiyalarga birinchi kirish"]),
]


def get_all(db: Session) -> dict:
    out = dict(DEFAULTS)
    for row in db.execute(select(AppSetting)).scalars():
        if row.key in DEFAULTS:
            out[row.key] = row.value
    return out


def get(db: Session, key: str):
    return get_all(db)[key]


def set_many(db: Session, values: dict) -> dict:
    for key, value in values.items():
        if key not in DEFAULTS:
            continue
        default = DEFAULTS[key]
        if isinstance(default, bool):
            value = bool(value)
        elif isinstance(default, int):
            value = max(0, int(value))
        else:
            value = str(value)[:300]
        if key == "season_mode" and value not in SEASONS:
            value = "auto"
        row = db.get(AppSetting, key)
        if row is None:
            db.add(AppSetting(key=key, value=value))
        else:
            row.value = value
    db.commit()
    return get_all(db)


def ensure_defaults(db: Session) -> None:
    if db.execute(select(Plan.id).limit(1)).first() is None:
        for p in DEFAULT_PLANS:
            db.add(Plan(**p))
        db.commit()


def activate_premium(db: Session, user: User, days: int) -> User:
    start = user.premium_until if user.premium_until and user.premium_until > utcnow() else utcnow()
    user.premium_until = start + timedelta(days=days)
    db.commit()
    return user


def grant_payment_paid(db: Session, payment: Payment, external_id: str | None) -> bool:
    """Idempotent: bir xil to'lov ikki marta premium bermaydi."""
    if payment.status == "paid":
        return False
    plan = db.get(Plan, payment.plan_id) if payment.plan_id else None
    user = db.get(User, payment.user_id)
    if plan is None or user is None:
        return False
    payment.status = "paid"
    payment.paid_at = utcnow()
    if external_id:
        payment.external_id = external_id
    activate_premium(db, user, plan.days)
    return True
