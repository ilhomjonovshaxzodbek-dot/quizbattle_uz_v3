"""Схемы входных данных (Pydantic). Лишние поля запрещены, типы строгие."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, field_validator

AVATARS = ("owl", "fox", "rocket", "star", "book", "bolt")
LangCode = Literal["uz", "ru", "en", "ko"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TelegramAuthIn(_Strict):
    init_data: str = Field(min_length=1, max_length=4096)


class DevAuthIn(_Strict):
    telegram_id: int = Field(gt=0, lt=10**12)
    first_name: str = Field(default="Dev", min_length=1, max_length=32)


class SettingsPatch(_Strict):
    language: LangCode | None = None
    grade: int | None = Field(default=None, ge=5, le=11)
    avatar: Literal["owl", "fox", "rocket", "star", "book", "bolt"] | None = None
    display_name: str | None = Field(default=None, max_length=24)
    hidden_from_leaderboard: bool | None = None

    @field_validator("display_name")
    @classmethod
    def _clean_name(cls, v: str | None) -> str | None:
        if v is None:
            return v
        v = " ".join(v.split())
        if not v or not v.isprintable():
            raise ValueError("invalid display_name")
        return v


class SessionCreate(_Strict):
    subject: str = Field(min_length=1, max_length=32)
    topic_id: int | None = Field(default=None, ge=1)
    difficulty: Literal["easy", "medium", "hard"] | None = None
    count: int = Field(default=10, ge=5, le=20)
    language: LangCode | None = None


class AnswerIn(_Strict):
    question_id: StrictInt
    # single → индекс варианта (int); numeric → число строкой/числом
    answer: StrictInt | StrictStr = Field(...)

    @field_validator("answer")
    @classmethod
    def _limit_len(cls, v):
        if isinstance(v, str) and len(v) > 32:
            raise ValueError("answer too long")
        return v


class DuelCreateIn(_Strict):
    subject: str = Field(min_length=1, max_length=32)
    grade: int | None = Field(default=None, ge=5, le=11)
    difficulty: Literal["easy", "medium", "hard"] | None = None
    count: int = Field(default=5, ge=3, le=15)
    language: LangCode | None = None


class DuelJoinIn(_Strict):
    code: str = Field(min_length=4, max_length=12)

    @field_validator("code")
    @classmethod
    def _norm_code(cls, v: str) -> str:
        cleaned = "".join(ch for ch in v.strip().upper() if ch.isalnum())
        if len(cleaned) < 4:
            raise ValueError("invalid duel code")
        return cleaned


class DuelAnswerIn(_Strict):
    question_id: StrictInt
    answer: StrictInt | StrictStr = Field(...)

    @field_validator("answer")
    @classmethod
    def _limit_len(cls, v):
        if isinstance(v, str) and len(v) > 32:
            raise ValueError("answer too long")
        return v


class DuelFinishIn(_Strict):
    duration_seconds: int = Field(default=0, ge=0, le=3600)