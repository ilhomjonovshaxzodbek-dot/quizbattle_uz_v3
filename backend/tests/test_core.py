"""Тесты чистой логики (без FastAPI/SQLAlchemy): подпись initData, токены, XP, числовые ответы."""
import hashlib
import hmac
import json
import time
from urllib.parse import urlencode

import pytest

from app.core import scoring, security, telegram_auth
from app.core.ratelimit import RateLimiter
from app.core.errors import ApiError

BOT_TOKEN = "123456:TEST-TOKEN-NOT-REAL"


def make_init_data(user: dict | None = None, auth_date: int | None = None,
                   token: str = BOT_TOKEN, extra: dict | None = None) -> str:
    fields = {
        "auth_date": str(int(time.time()) if auth_date is None else auth_date),
        "query_id": "AAH-test",
        "user": json.dumps(user or {"id": 42, "first_name": "Ali", "language_code": "uz"},
                           separators=(",", ":")),
    }
    fields.update(extra or {})
    dcs = "\n".join(f"{k}={fields[k]}" for k in sorted(fields))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    fields["hash"] = hmac.new(secret, dcs.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)


# ---------- Telegram initData ----------
def test_valid_init_data():
    result = telegram_auth.validate_init_data(make_init_data(), BOT_TOKEN)
    assert result["user"]["id"] == 42


def test_forged_hash_rejected():
    data = make_init_data()
    forged = data.replace("hash=", "hash=0")
    with pytest.raises(telegram_auth.InitDataError):
        telegram_auth.validate_init_data(forged, BOT_TOKEN)


def test_tampered_user_rejected():
    data = make_init_data()
    tampered = data.replace("%22id%22%3A42", "%22id%22%3A43")
    assert tampered != data
    with pytest.raises(telegram_auth.InitDataError):
        telegram_auth.validate_init_data(tampered, BOT_TOKEN)


def test_wrong_bot_token_rejected():
    data = make_init_data(token="999:OTHER")
    with pytest.raises(telegram_auth.InitDataError):
        telegram_auth.validate_init_data(data, BOT_TOKEN)


def test_expired_rejected():
    data = make_init_data(auth_date=int(time.time()) - 7200)
    with pytest.raises(telegram_auth.InitDataError, match="устарела"):
        telegram_auth.validate_init_data(data, BOT_TOKEN, max_age_seconds=3600)


def test_future_auth_date_rejected():
    data = make_init_data(auth_date=int(time.time()) + 3600)
    with pytest.raises(telegram_auth.InitDataError):
        telegram_auth.validate_init_data(data, BOT_TOKEN)


def test_missing_hash_and_empty():
    with pytest.raises(telegram_auth.InitDataError):
        telegram_auth.validate_init_data("auth_date=1&user=%7B%7D", BOT_TOKEN)
    with pytest.raises(telegram_auth.InitDataError):
        telegram_auth.validate_init_data("", BOT_TOKEN)
    with pytest.raises(telegram_auth.InitDataError):
        telegram_auth.validate_init_data("x" * 5000, BOT_TOKEN)


def test_missing_token_config_rejected():
    with pytest.raises(telegram_auth.InitDataError):
        telegram_auth.validate_init_data(make_init_data(), "")


def test_non_positive_user_id_rejected():
    data = make_init_data(user={"id": 0, "first_name": "X"})
    with pytest.raises(telegram_auth.InitDataError):
        telegram_auth.validate_init_data(data, BOT_TOKEN)


# ---------- токены ----------
def test_token_roundtrip_and_tamper():
    token = security.issue_token(7, "s" * 40, 60)
    assert security.verify_token(token, "s" * 40) == 7
    with pytest.raises(security.TokenError):
        security.verify_token(token, "x" * 40)
    body, sig = token.split(".")
    with pytest.raises(security.TokenError):
        security.verify_token(security.issue_token(8, "s" * 40, 60).split(".")[0] + "." + sig, "s" * 40)


def test_token_expired_and_garbage():
    token = security.issue_token(7, "s" * 40, 60, now=1000)
    with pytest.raises(security.TokenError):
        security.verify_token(token, "s" * 40, now=2000)
    for bad in ["", "abc", "a.b", "...."]:
        with pytest.raises(security.TokenError):
            security.verify_token(bad, "s" * 40)


# ---------- XP ----------
def test_levels():
    assert scoring.level_for_xp(0) == 1
    assert scoring.level_for_xp(99) == 1
    assert scoring.level_for_xp(100) == 2
    assert scoring.level_for_xp(399) == 2
    assert scoring.level_for_xp(400) == 3
    for level in range(1, 30):
        assert scoring.level_for_xp(scoring.xp_for_level(level)) == level


def test_attempt_xp():
    assert scoring.calc_attempt_xp(correct=10, total=10, answered=10) == 50 + 5 + 10
    assert scoring.calc_attempt_xp(correct=7, total=10, answered=10) == 35 + 5
    assert scoring.calc_attempt_xp(correct=7, total=10, answered=8) == 35
    assert scoring.calc_attempt_xp(correct=0, total=10, answered=10) == 5
    # короткие сессии не дают бонусов
    assert scoring.calc_attempt_xp(correct=3, total=3, answered=3) == 15


def test_daily_cap():
    assert scoring.apply_daily_cap(65, 0, 300) == 65
    assert scoring.apply_daily_cap(65, 280, 300) == 20
    assert scoring.apply_daily_cap(65, 300, 300) == 0
    assert scoring.apply_daily_cap(65, 999, 300) == 0


def test_streak_bonus():
    assert scoring.streak_bonus(1) == 2
    assert scoring.streak_bonus(7) == 14
    assert scoring.streak_bonus(30) == 14
    assert scoring.streak_bonus(0) == 0


# ---------- числовые ответы ----------
@pytest.mark.parametrize("raw,expected", [("36", 36.0), (" 3,5 ", 3.5), ("3.5", 3.5), (7, 7.0),
                                           ("-2", -2.0), ("1 000", 1000.0)])
def test_parse_number_ok(raw, expected):
    assert scoring.parse_number(raw) == expected


@pytest.mark.parametrize("raw", ["", "abc", "1e5", "nan", "inf", "1_000", "1.", ".5", "3,5,1",
                                 True, None, [1], "9" * 40, float("inf")])
def test_parse_number_bad(raw):
    with pytest.raises(ValueError):
        scoring.parse_number(raw)


def test_numeric_tolerance():
    assert scoring.is_numeric_correct(36.0, 36.0)
    assert not scoring.is_numeric_correct(36.1, 36.0)
    assert scoring.is_numeric_correct(3.14, 3.1416, tolerance=0.01)
    assert not scoring.is_numeric_correct(3.2, 3.1416, tolerance=0.01)


# ---------- rate limit ----------
def test_rate_limiter():
    rl = RateLimiter()
    for i in range(3):
        rl.check("k", 3, window=60, now=100 + i)
    with pytest.raises(ApiError) as exc:
        rl.check("k", 3, window=60, now=103)
    assert exc.value.status == 429
    rl.check("k", 3, window=60, now=170)  # окно прошло
    rl.check("other", 3, window=60, now=103)  # другой ключ независим
