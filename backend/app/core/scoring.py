"""Чистая логика очков и проверки ответов. Без БД и без фреймворка — легко тестируется.

XP — игровые очки, не деньги. Клиент никогда не передаёт сумму награды.
"""
from __future__ import annotations

import math
import re

XP_PER_CORRECT = 5
XP_COMPLETION_BONUS = 5     # если отвечены все вопросы
XP_PERFECT_BONUS = 10       # если все ответы верны
MIN_QUESTIONS_FOR_BONUS = 5  # бонусы не дают на очень коротких сессиях (защита от фарма)
STREAK_BONUS_PER_DAY = 2
STREAK_BONUS_MAX_DAYS = 7

_NUMBER_RE = re.compile(r"^[+-]?\d+(\.\d+)?$")


def level_for_xp(xp: int) -> int:
    return math.isqrt(max(xp, 0) // 100) + 1


def xp_for_level(level: int) -> int:
    return 100 * (max(level, 1) - 1) ** 2


def calc_attempt_xp(correct: int, total: int, answered: int) -> int:
    xp = correct * XP_PER_CORRECT
    if total >= MIN_QUESTIONS_FOR_BONUS:
        if answered == total:
            xp += XP_COMPLETION_BONUS
        if correct == total:
            xp += XP_PERFECT_BONUS
    return xp


def streak_bonus(streak_days: int) -> int:
    return min(max(streak_days, 0), STREAK_BONUS_MAX_DAYS) * STREAK_BONUS_PER_DAY


def apply_daily_cap(earned: int, already_today: int, cap: int) -> int:
    return max(0, min(earned, cap - already_today))


def parse_number(raw: object) -> float:
    """Разбирает числовой ответ ('3,5' и '3.5' равнозначны). ValueError при некорректном вводе."""
    if isinstance(raw, bool):
        raise ValueError("bool не число")
    if isinstance(raw, (int, float)):
        value = float(raw)
    elif isinstance(raw, str):
        text = raw.strip().replace(" ", "").replace(" ", "").replace(",", ".")
        if not text or len(text) > 32 or not _NUMBER_RE.match(text):
            raise ValueError("не число")
        value = float(text)
    else:
        raise ValueError("неверный тип")
    if not math.isfinite(value):
        raise ValueError("не конечное число")
    return value


def is_numeric_correct(given: float, correct: float, tolerance: float = 0.0) -> bool:
    return abs(given - correct) <= max(tolerance, 1e-9)
