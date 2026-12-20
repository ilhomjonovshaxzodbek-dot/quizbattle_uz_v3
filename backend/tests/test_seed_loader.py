"""Тесты загрузчика вопросов из JSON (чистая логика, без БД)."""
import json

import pytest

from app.seed_loader import load_questions, validate_item

TOPICS = {"math": {"arithmetic", "geometry"}, "physics": {"mechanics"}}


def single(**over):
    item = {"key": "q1", "subject": "math", "topic": "arithmetic", "grade": 5, "difficulty": "easy",
            "type": "single", "uz": "2+2?", "ru": "2+2?", "options_uz": ["3", "4", "5", "6"],
            "options_ru": ["3", "4", "5", "6"], "correct_idx": 1, "numeric_val": None, "unit": None,
            "exp_uz": "4", "exp_ru": "4"}
    item.update(over)
    return item


def numeric(**over):
    item = {"key": "n1", "subject": "physics", "topic": "mechanics", "grade": 7, "difficulty": "medium",
            "type": "numeric", "uz": "v?", "ru": "v?", "options_uz": None, "options_ru": None,
            "correct_idx": None, "numeric_val": 5, "unit": "m/s", "exp_uz": "x", "exp_ru": "x"}
    item.update(over)
    return item


def test_valid_single_and_numeric():
    q = validate_item(single(), TOPICS)
    assert q["correct_option"] == 1 and q["options_uz"][1] == "4" and q["correct_numeric"] is None
    n = validate_item(numeric(numeric_val="3,5"), TOPICS)
    assert n["correct_numeric"] == 3.5 and n["unit"] == "m/s" and n["correct_option"] is None


@pytest.mark.parametrize("bad", [
    "строка", None, 5,
    single(key=""), single(key="k" * 65), single(subject="art"), single(topic="algebra"),
    single(grade=4), single(grade=12), single(grade="5"), single(grade=True),
    single(difficulty="extreme"), single(type="multi"), single(uz=""), single(ru=None),
    single(options_uz=["1"], options_ru=["1"]), single(options_uz=["1", "1"], options_ru=["1", "2"]),
    single(options_ru=["3", "4", "5"]), single(options_uz="abc"),
    single(correct_idx=4), single(correct_idx=-1), single(correct_idx=None), single(correct_idx=True),
    numeric(numeric_val=None), numeric(numeric_val="abc"), numeric(numeric_val=float("nan")),
    numeric(numeric_val=float("inf")), numeric(numeric_val=True), numeric(tolerance=-1),
    numeric(options_uz=["a", "b"]), numeric(unit="x" * 17),
])
def test_invalid_items_rejected(bad):
    with pytest.raises(ValueError):
        validate_item(bad, TOPICS)


def write(tmp_path, content):
    p = tmp_path / "q.json"
    p.write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8")
    return p


def test_load_skips_bad_and_reports(tmp_path):
    data = {"questions": [single(), single(key="bad", correct_idx=9), numeric(), single(), "junk"]}
    items, errors = load_questions(write(tmp_path, data), TOPICS)
    assert [q["key"] for q in items] == ["q1", "n1"]
    assert len(errors) == 3
    assert any("bad" in e and "correct_idx" in e for e in errors)
    assert any("повторяющийся key" in e for e in errors)


def test_plain_list_accepted(tmp_path):
    items, errors = load_questions(write(tmp_path, [single()]), TOPICS)
    assert len(items) == 1 and errors == []


@pytest.mark.parametrize("content", ["{not json", "", '{"questions": 5}', '"text"', '{"other": []}'])
def test_broken_file_never_raises(tmp_path, content):
    items, errors = load_questions(write(tmp_path, content), TOPICS)
    assert items == [] and errors


def test_missing_and_binary_file(tmp_path):
    assert load_questions(tmp_path / "nope.json", TOPICS)[0] == []
    p = tmp_path / "bin.json"
    p.write_bytes(b"\xff\xfe\x00bad")
    items, errors = load_questions(p, TOPICS)
    assert items == [] and errors
