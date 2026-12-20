"""Проверка подлинности Telegram Mini App initData (HMAC-SHA256, алгоритм из документации Telegram).

Только стандартная библиотека. Никогда не доверяем initDataUnsafe с клиента:
сервер получает исходную строку initData и сам проверяет подпись.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl

MAX_INIT_DATA_LEN = 4096
FUTURE_SKEW_SECONDS = 60


class InitDataError(Exception):
    """initData не прошла проверку."""


def validate_init_data(
    init_data: str,
    bot_token: str,
    max_age_seconds: int = 3600,
    now: float | None = None,
) -> dict:
    """Возвращает словарь Telegram-пользователя (`user`) и `auth_date`, либо бросает InitDataError."""
    if not bot_token:
        raise InitDataError("bot token не настроен")
    if not init_data or len(init_data) > MAX_INIT_DATA_LEN:
        raise InitDataError("initData пуста или слишком длинна")

    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        raise InitDataError("нет hash")

    # Из строки проверки исключается только hash; остальные поля — по алфавиту.
    data_check_string = "\n".join(f"{k}={pairs[k]}" for k in sorted(pairs))
    secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    computed = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(computed, received_hash):
        raise InitDataError("неверная подпись")

    try:
        auth_date = int(pairs["auth_date"])
    except (KeyError, ValueError):
        raise InitDataError("нет или неверный auth_date") from None
    current = time.time() if now is None else now
    if auth_date > current + FUTURE_SKEW_SECONDS:
        raise InitDataError("auth_date в будущем")
    if current - auth_date > max_age_seconds:
        raise InitDataError("initData устарела")

    try:
        user = json.loads(pairs["user"])
        telegram_id = int(user["id"])
    except (KeyError, ValueError, TypeError):
        raise InitDataError("нет данных пользователя") from None
    if telegram_id <= 0:
        raise InitDataError("неверный id пользователя")

    user["id"] = telegram_id
    return {"user": user, "auth_date": auth_date}
