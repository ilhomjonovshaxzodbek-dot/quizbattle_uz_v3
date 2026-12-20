"""Загрузка и проверка вопросов из JSON. Без зависимостей от БД — легко тестируется.

Формат файла: {"questions": [ {...}, ... ]} (допустим и просто список).
Поля вопроса:
  key, subject, topic, grade (5–11), difficulty (easy|medium|hard), type (single|numeric),
  uz, ru, exp_uz, exp_ru,
  single : options_uz, options_ru (2–6 вариантов, одинаковое число), correct_idx
  numeric: numeric_val, unit (необязательно), tolerance (необязательно, >= 0)

Некорректный вопрос пропускается и попадает в отчёт об ошибках; остальные загружаются.
Скрипт никогда не падает из-за содержимого файла.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

DIFFICULTIES = {"easy", "medium", "hard"}
TYPES = {"single", "numeric"}
MIN_OPTIONS, MAX_OPTIONS = 2, 6


def _text(item: dict, name: str, *, required: bool = True, maxlen: int = 5000) -> str:
    value = item.get(name)
    if value is None or value == "":
        if required:
            raise ValueError(f"нет поля {name}")
        return ""
    if not isinstance(value, str):
        raise ValueError(f"поле {name} должно быть строкой")
    value = value.strip()
    if required and not value:
        raise ValueError(f"поле {name} пустое")
    if len(value) > maxlen:
        raise ValueError(f"поле {name} длиннее {maxlen} символов")
    return value


def _number(value: object, name: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name} не число")
    if isinstance(value, (int, float)):
        number = float(value)
    elif isinstance(value, str):
        try:
            number = float(value.strip().replace(",", "."))
        except ValueError:
            raise ValueError(f"{name} не число") from None
    else:
        raise ValueError(f"{name} не число")
    if not math.isfinite(number):
        raise ValueError(f"{name} не конечное число")
    return number


def _options(item: dict, name: str) -> list[str]:
    raw = item.get(name)
    if not isinstance(raw, list):
        raise ValueError(f"{name} должен быть списком")
    if not MIN_OPTIONS <= len(raw) <= MAX_OPTIONS:
        raise ValueError(f"{name}: нужно от {MIN_OPTIONS} до {MAX_OPTIONS} вариантов")
    result = []
    for opt in raw:
        if isinstance(opt, bool) or not isinstance(opt, (str, int, float)):
            raise ValueError(f"{name}: вариант ответа должен быть строкой")
        text = str(opt).strip()
        if not text or len(text) > 200:
            raise ValueError(f"{name}: пустой или слишком длинный вариант")
        result.append(text)
    if len({o.casefold() for o in result}) != len(result):
        raise ValueError(f"{name}: повторяющиеся варианты (неоднозначность)")
    return result


def validate_item(item: object, topics_by_subject: dict[str, set[str]]) -> dict:
    """Возвращает нормализованный вопрос или бросает ValueError с понятной причиной."""
    if not isinstance(item, dict):
        raise ValueError("элемент не является объектом")

    key = _text(item, "key", maxlen=64)
    subject = _text(item, "subject", maxlen=32)
    if subject not in topics_by_subject:
        raise ValueError(f"неизвестный предмет {subject!r}")
    topic = _text(item, "topic", maxlen=48)
    if topic not in topics_by_subject[subject]:
        raise ValueError(f"неизвестная тема {topic!r} для предмета {subject!r}")

    grade = item.get("grade")
    if isinstance(grade, bool) or not isinstance(grade, int) or not 5 <= grade <= 11:
        raise ValueError("grade должен быть целым числом 5–11")
    difficulty = item.get("difficulty")
    if difficulty not in DIFFICULTIES:
        raise ValueError("difficulty должен быть easy, medium или hard")
    qtype = item.get("type")
    if qtype not in TYPES:
        raise ValueError("type должен быть single или numeric")

    out = {
        "key": key, "subject": subject, "topic": topic, "grade": grade,
        "difficulty": difficulty, "type": qtype,
        "uz": _text(item, "uz"), "ru": _text(item, "ru"),
        "exp_uz": _text(item, "exp_uz", required=False),
        "exp_ru": _text(item, "exp_ru", required=False),
        "options_uz": None, "options_ru": None,
        "correct_option": None, "correct_numeric": None, "tolerance": 0.0, "unit": None,
    }

    if qtype == "single":
        options_uz, options_ru = _options(item, "options_uz"), _options(item, "options_ru")
        if len(options_uz) != len(options_ru):
            raise ValueError("options_uz и options_ru должны быть одной длины")
        idx = item.get("correct_idx")
        if isinstance(idx, bool) or not isinstance(idx, int) or not 0 <= idx < len(options_uz):
            raise ValueError("correct_idx вне диапазона вариантов")
        out.update(options_uz=options_uz, options_ru=options_ru, correct_option=idx)
    else:
        if item.get("options_uz") or item.get("options_ru"):
            raise ValueError("у numeric-вопроса не должно быть вариантов ответа")
        out["correct_numeric"] = _number(item.get("numeric_val"), "numeric_val")
        tolerance = item.get("tolerance")
        if tolerance not in (None, ""):
            tolerance = _number(tolerance, "tolerance")
            if tolerance < 0:
                raise ValueError("tolerance не может быть отрицательным")
            out["tolerance"] = tolerance
        unit = item.get("unit")
        if unit not in (None, ""):
            if not isinstance(unit, str) or len(unit.strip()) > 16:
                raise ValueError("unit должен быть строкой до 16 символов")
            out["unit"] = unit.strip()
    return out


def load_questions(path: Path, topics_by_subject: dict[str, set[str]]) -> tuple[list[dict], list[str]]:
    """(корректные вопросы, список ошибок). Не бросает исключений из-за содержимого файла."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError as exc:
        return [], [f"не удалось прочитать файл: {exc.strerror or exc}"]
    except UnicodeDecodeError:
        return [], ["файл не в кодировке UTF-8"]
    except json.JSONDecodeError as exc:
        return [], [f"некорректный JSON (строка {exc.lineno}, столбец {exc.colno}): {exc.msg}"]

    raw = data.get("questions") if isinstance(data, dict) else data
    if not isinstance(raw, list):
        return [], ['ожидается {"questions": [...]} или список вопросов']

    items: list[dict] = []
    errors: list[str] = []
    seen: set[str] = set()
    for index, item in enumerate(raw, start=1):
        label = f"#{index}" + (f" ({item['key']})" if isinstance(item, dict) and isinstance(item.get("key"), str) else "")
        try:
            question = validate_item(item, topics_by_subject)
        except ValueError as exc:
            errors.append(f"{label}: {exc}")
            continue
        if question["key"] in seen:
            errors.append(f"{label}: повторяющийся key")
            continue
        seen.add(question["key"])
        items.append(question)
    return items, errors
