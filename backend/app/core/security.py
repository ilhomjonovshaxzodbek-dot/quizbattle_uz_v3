"""Короткоживущие подписанные токены API (HMAC-SHA256). Выдаются только после проверки initData."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time


class TokenError(Exception):
    pass


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(body: str, secret: str) -> str:
    return _b64(hmac.new(secret.encode(), body.encode(), hashlib.sha256).digest())


def issue_token(user_id: int, secret: str, ttl: int, now: float | None = None) -> str:
    current = time.time() if now is None else now
    payload = {"uid": user_id, "exp": int(current + ttl)}
    body = _b64(json.dumps(payload, separators=(",", ":")).encode())
    return f"{body}.{_sign(body, secret)}"


def verify_token(token: str, secret: str, now: float | None = None) -> int:
    try:
        body, sig = token.split(".", 1)
    except ValueError:
        raise TokenError("malformed") from None
    if not hmac.compare_digest(sig, _sign(body, secret)):
        raise TokenError("bad signature")
    try:
        payload = json.loads(_unb64(body))
        uid, exp = int(payload["uid"]), int(payload["exp"])
    except (ValueError, KeyError, TypeError):
        raise TokenError("bad payload") from None
    current = time.time() if now is None else now
    if exp < current:
        raise TokenError("expired")
    return uid
