"""Настройки приложения. Все секреты берутся только из переменных окружения."""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

_DEV_SECRET = "dev-only-secret-do-not-use-in-production-0123456789"


@dataclass(frozen=True)
class Settings:
    app_env: str
    database_url: str
    bot_token: str
    app_secret: str
    init_data_max_age: int          # сек: максимальный возраст Telegram initData
    session_token_ttl: int          # сек: срок жизни токена API
    allow_unverified_content: bool  # отдавать ли демо/непроверенные вопросы
    dev_auth_enabled: bool          # вход без Telegram (ТОЛЬКО dev)
    cors_origins: tuple[str, ...]
    daily_xp_cap: int
    attempt_ttl_seconds: int
    admin_telegram_ids: tuple[int, ...]
    bot_internal_secret: str
    bot_username: str


def _bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@lru_cache
def get_settings() -> Settings:
    env = os.environ.get("APP_ENV", "dev").strip().lower()
    is_prod = env == "prod"
    bot_token = os.environ.get("BOT_TOKEN", "")
    app_secret = os.environ.get("APP_SECRET", "" if is_prod else _DEV_SECRET)

    if is_prod:
        if not bot_token:
            raise RuntimeError("BOT_TOKEN обязателен в production")
        if len(app_secret) < 32:
            raise RuntimeError("APP_SECRET должен быть не короче 32 символов в production")
        if len(os.environ.get("BOT_INTERNAL_SECRET", "")) < 16:
            raise RuntimeError("BOT_INTERNAL_SECRET (kamida 16 belgi) production uchun majburiy")
        if _bool("DEV_AUTH_ENABLED", False):
            raise RuntimeError("DEV_AUTH_ENABLED запрещён в production")

    cors = tuple(o.strip() for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip())
    return Settings(
        app_env=env,
        database_url=os.environ.get("DATABASE_URL", "sqlite:///./dev.db").replace("postgres://", "postgresql+psycopg://", 1).replace("postgresql://", "postgresql+psycopg://", 1),
        bot_token=bot_token,
        app_secret=app_secret,
        init_data_max_age=int(os.environ.get("INIT_DATA_MAX_AGE", "3600")),
        session_token_ttl=int(os.environ.get("SESSION_TOKEN_TTL", str(12 * 3600))),
        allow_unverified_content=_bool("ALLOW_UNVERIFIED_CONTENT", not is_prod),
        dev_auth_enabled=_bool("DEV_AUTH_ENABLED", False) and not is_prod,
        cors_origins=cors,
        daily_xp_cap=int(os.environ.get("DAILY_XP_CAP", "300")),
        attempt_ttl_seconds=int(os.environ.get("ATTEMPT_TTL_SECONDS", str(30 * 60))),
        admin_telegram_ids=tuple(int(x) for x in os.environ.get("ADMIN_TELEGRAM_IDS", "").replace(" ", "").split(",") if x.isdigit()),
        bot_internal_secret=os.environ.get("BOT_INTERNAL_SECRET", "" if is_prod else "dev-bot-secret"),
        bot_username=os.environ.get("BOT_USERNAME", "").lstrip("@"),
    )
