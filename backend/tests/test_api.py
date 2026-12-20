"""Интеграционные тесты API. Пропускаются, если не установлены fastapi/sqlalchemy/httpx.

Запуск:  pip install -r requirements-dev.txt && pytest
"""
import json
import time

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from tests.test_core import BOT_TOKEN, make_init_data  # noqa: E402


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_ENV", "dev")
    monkeypatch.setenv("BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("ALLOW_UNVERIFIED_CONTENT", "true")
    monkeypatch.setenv("DAILY_XP_CAP", "300")
    from app import config, db
    config.get_settings.cache_clear()
    from app.core.ratelimit import limiter
    limiter.reset()
    engine = db.init_engine()
    from app.models import Base
    Base.metadata.create_all(engine)
    from app.seed import seed
    with db.session_factory()() as s:
        seed(s)
    from app.main import create_app
    return TestClient(create_app())


def login(client, tg_id=42, name="Ali"):
    init = make_init_data(user={"id": tg_id, "first_name": name, "language_code": "uz"})
    r = client.post("/api/v1/auth/telegram", json={"init_data": init})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def correct_answer_for(question_id: int):
    from app import db
    from app.models import Question
    with db.session_factory()() as s:
        q = s.get(Question, question_id)
        return q.correct_option if q.question_type == "single" else str(int(q.correct_numeric))


def wrong_answer_for(question_id: int):
    from app import db
    from app.models import Question
    with db.session_factory()() as s:
        q = s.get(Question, question_id)
        return (q.correct_option + 1) % 4 if q.question_type == "single" else "-999"


def start(client, h, subject="math", count=5):
    client.patch("/api/v1/me/settings", headers=h, json={"grade": 5, "language": "uz"})
    r = client.post("/api/v1/quiz/sessions", headers=h, json={"subject": subject, "count": count})
    assert r.status_code == 201, r.text
    return r.json()


def test_forged_init_data_rejected(env):
    r = env.post("/api/v1/auth/telegram", json={"init_data": make_init_data(token="1:FAKE")})
    assert r.status_code == 401


def test_expired_init_data_rejected(env):
    r = env.post("/api/v1/auth/telegram", json={"init_data": make_init_data(auth_date=int(time.time()) - 99999)})
    assert r.status_code == 401


def test_requires_auth(env):
    assert env.get("/api/v1/me").status_code == 401
    assert env.get("/api/v1/me", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_new_user_and_settings(env):
    h = login(env)
    me = env.get("/api/v1/me", headers=h).json()
    assert me["onboarded"] is False and me["xp"] == 0
    r = env.patch("/api/v1/me/settings", headers=h, json={"grade": 6, "language": "ru"})
    assert r.json()["grade"] == 6 and r.json()["language"] == "ru"
    assert env.patch("/api/v1/me/settings", headers=h, json={"grade": 99}).status_code == 422
    assert env.patch("/api/v1/me/settings", headers=h, json={"xp": 10**6}).status_code == 422  # лишние поля запрещены


def test_questions_have_no_answers_and_right_grade(env):
    h = login(env)
    s = start(env, h, count=5)
    raw = json.dumps(s)
    assert "correct" not in raw and "explanation" not in raw
    assert s["current_question"]["is_demo"] is True


def test_no_questions_for_empty_grade(env):
    h = login(env)
    env.patch("/api/v1/me/settings", headers=h, json={"grade": 11})
    r = env.post("/api/v1/quiz/sessions", headers=h, json={"subject": "math", "count": 5})
    assert r.status_code == 404 and r.json()["error"]["code"] == "no_questions"


def test_full_flow_xp_and_idempotency(env):
    h = login(env)
    s = start(env, h, count=5)  # в демо-наборе 3 вопроса по математике для 5 класса
    sid, total = s["session_id"], s["total"]
    assert total == 3
    q = s["current_question"]
    for _ in range(total):
        ans = correct_answer_for(q["id"])
        r = env.post(f"/api/v1/quiz/sessions/{sid}/answers", headers=h,
                     json={"question_id": q["id"], "answer": ans})
        assert r.status_code == 200 and r.json()["is_correct"] is True
        # повторная отправка того же ответа запрещена
        dup = env.post(f"/api/v1/quiz/sessions/{sid}/answers", headers=h,
                       json={"question_id": q["id"], "answer": ans})
        assert dup.status_code in (409,)
        q = env.get(f"/api/v1/quiz/sessions/{sid}", headers=h).json()["current_question"]
    assert q is None

    fin = env.post(f"/api/v1/quiz/sessions/{sid}/finish", headers=h).json()
    assert fin["correct"] == 3 and fin["percent"] == 100
    xp_after_first = env.get("/api/v1/me", headers=h).json()["xp"]
    assert xp_after_first == fin["xp_awarded"] > 0

    again = env.post(f"/api/v1/quiz/sessions/{sid}/finish", headers=h).json()
    assert again["xp_awarded"] == fin["xp_awarded"]
    assert env.get("/api/v1/me", headers=h).json()["xp"] == xp_after_first  # XP не начислен повторно


def test_wrong_answer_has_explanation_in_result(env):
    h = login(env)
    s = start(env, h)
    sid, q = s["session_id"], s["current_question"]
    r = env.post(f"/api/v1/quiz/sessions/{sid}/answers", headers=h,
                 json={"question_id": q["id"], "answer": wrong_answer_for(q["id"])})
    assert r.json()["is_correct"] is False and r.json()["explanation"]
    fin = env.post(f"/api/v1/quiz/sessions/{sid}/finish", headers=h).json()
    assert fin["wrong"] == fin["total"] and fin["review"] and fin["topics_to_review"]


def test_cannot_answer_out_of_order_or_invalid(env):
    h = login(env)
    s = start(env, h)
    sid, q = s["session_id"], s["current_question"]
    r = env.post(f"/api/v1/quiz/sessions/{sid}/answers", headers=h, json={"question_id": 999999, "answer": 0})
    assert r.status_code == 409
    bad = env.post(f"/api/v1/quiz/sessions/{sid}/answers", headers=h,
                   json={"question_id": q["id"], "answer": "abc" if q["type"] == "numeric" else 99})
    assert bad.status_code == 422


def test_other_user_cannot_access_session(env):
    owner, other = login(env, 1, "A"), login(env, 2, "B")
    sid = start(env, owner)["session_id"]
    assert env.get(f"/api/v1/quiz/sessions/{sid}", headers=other).status_code == 404
    assert env.post(f"/api/v1/quiz/sessions/{sid}/finish", headers=other).status_code == 404


def test_daily_cap(env, monkeypatch):
    monkeypatch.setenv("DAILY_XP_CAP", "10")
    from app import config
    config.get_settings.cache_clear()
    h = login(env)
    s = start(env, h)
    sid, q = s["session_id"], s["current_question"]
    while q:
        env.post(f"/api/v1/quiz/sessions/{sid}/answers", headers=h,
                 json={"question_id": q["id"], "answer": correct_answer_for(q["id"])})
        q = env.get(f"/api/v1/quiz/sessions/{sid}", headers=h).json()["current_question"]
    fin = env.post(f"/api/v1/quiz/sessions/{sid}/finish", headers=h).json()
    assert fin["xp_awarded"] == 10


def test_leaderboard_and_hidden_profile(env):
    h = login(env, 1, "A")
    s = start(env, h)
    sid, q = s["session_id"], s["current_question"]
    env.post(f"/api/v1/quiz/sessions/{sid}/answers", headers=h,
             json={"question_id": q["id"], "answer": correct_answer_for(q["id"])})
    env.post(f"/api/v1/quiz/sessions/{sid}/finish", headers=h)
    board = env.get("/api/v1/leaderboard", headers=h).json()
    assert len(board) == 1 and board[0]["rank"] == 1
    pid = board[0]["public_id"]
    assert env.get(f"/api/v1/profile/{pid}", headers=h).status_code == 200
    env.patch("/api/v1/me/settings", headers=h, json={"hidden_from_leaderboard": True})
    assert env.get("/api/v1/leaderboard", headers=h).json() == []
    assert env.get(f"/api/v1/profile/{pid}", headers=h).status_code == 404


def test_dev_auth_disabled_by_default(env):
    assert env.post("/api/v1/auth/dev", json={"telegram_id": 5}).status_code == 404
