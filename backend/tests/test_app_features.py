"""Admin panel, premium, reklama, bot orqali kirish testlari."""
import pytest

pytest.importorskip("fastapi")
from tests.test_api import env, login  # noqa: E402,F401

BOT = {"X-Bot-Secret": "dev-bot-secret"}


def hdr(h):
    return h  # login() allaqachon Authorization sarlavhasini qaytaradi


def make_admin(env_client, tg_id=777):
    from app import db
    from app.models import User
    tok = login(env_client, tg_id, "Boss")
    with db.session_factory()() as s:
        u = s.query(User).filter_by(telegram_id=tg_id).one()
        u.role = "admin"
        s.commit()
    return tok


def test_admin_hidden_from_regular_user(env):
    tok = login(env, 1, "Ali")
    assert env.get("/api/v1/admin/stats", headers=hdr(tok)).status_code == 404
    assert env.get("/api/v1/admin/stats").status_code == 401


def test_admin_env_ids_get_role(env, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", "555")
    from app import config
    config.get_settings.cache_clear()
    tok = login(env, 555, "Owner")
    assert env.get("/api/v1/admin/stats", headers=hdr(tok)).status_code == 200


def test_admin_settings_and_public_config(env):
    tok = make_admin(env)
    r = env.put("/api/v1/admin/settings", headers=hdr(tok), json={"free_daily_sessions": 2, "ads_enabled": True})
    assert r.json()["free_daily_sessions"] == 2
    cfg = env.get("/api/v1/config").json()
    assert cfg["settings"]["free_daily_sessions"] == 2


def test_ads_hidden_for_premium_and_visible_for_free(env):
    admin = make_admin(env)
    env.post("/api/v1/admin/ads", headers=hdr(admin),
             json={"placement": "home_banner", "provider": "yandex", "block_id": "R-A-1-1", "enabled": True})
    free_tok = login(env, 10, "Free")
    assert len(env.get("/api/v1/config", headers=hdr(free_tok)).json()["ads"]) == 1
    uid = [u for u in env.get("/api/v1/admin/users?q=Free", headers=hdr(admin)).json()["items"]][0]["id"]
    env.patch(f"/api/v1/admin/users/{uid}", headers=hdr(admin), json={"premium_days": 30})
    assert env.get("/api/v1/config", headers=hdr(free_tok)).json()["ads"] == []
    assert env.get("/api/v1/me", headers=hdr(free_tok)).json()["is_premium"] is True


def test_free_daily_limit_and_premium_bypass(env):
    admin = make_admin(env)
    env.put("/api/v1/admin/settings", headers=hdr(admin), json={"free_daily_sessions": 1})
    tok = login(env, 20, "Kid")
    env.patch("/api/v1/me/settings", headers=hdr(tok), json={"grade": 5})
    subj = env.get("/api/v1/subjects?grade=5", headers=hdr(tok)).json()[0]["code"]
    body = {"subject": subj, "count": 5}
    assert env.post("/api/v1/quiz/sessions", headers=hdr(tok), json=body).status_code == 201
    r = env.post("/api/v1/quiz/sessions", headers=hdr(tok), json=body)
    assert r.status_code == 402 and r.json()["error"]["code"] == "free_limit"
    uid = env.get("/api/v1/admin/users?q=Kid", headers=hdr(admin)).json()["items"][0]["id"]
    env.patch(f"/api/v1/admin/users/{uid}", headers=hdr(admin), json={"premium_days": 7})
    assert env.post("/api/v1/quiz/sessions", headers=hdr(tok), json=body).status_code == 201


def test_ban_blocks_user_and_admin_cannot_self_ban(env):
    admin = make_admin(env)
    tok = login(env, 30, "Bad")
    uid = env.get("/api/v1/admin/users?q=Bad", headers=hdr(admin)).json()["items"][0]["id"]
    env.patch(f"/api/v1/admin/users/{uid}", headers=hdr(admin), json={"is_banned": True})
    assert env.get("/api/v1/me", headers=hdr(tok)).status_code == 403
    me_id = env.get("/api/v1/admin/users?q=Boss", headers=hdr(admin)).json()["items"][0]["id"]
    assert env.patch(f"/api/v1/admin/users/{me_id}", headers=hdr(admin), json={"is_banned": True}).status_code == 409


def test_question_crud_validation_and_audit(env):
    admin = make_admin(env)
    sid = env.get("/api/v1/admin/subjects", headers=hdr(admin)).json()[0]["id"]
    bad = {"subject_id": sid, "grade": 5, "question_type": "single", "statement_uz": "?", "options_uz": ["a"], "correct_option": 0}
    assert env.post("/api/v1/admin/questions", headers=hdr(admin), json=bad).status_code == 422
    good = {**bad, "options_uz": ["a", "b"], "correct_option": 1}
    r = env.post("/api/v1/admin/questions", headers=hdr(admin), json=good)
    assert r.status_code == 201
    qid = r.json()["id"]
    assert env.patch(f"/api/v1/admin/questions/{qid}", headers=hdr(admin), json={"status": "published"}).json()["status"] == "published"
    assert env.delete(f"/api/v1/admin/questions/{qid}", headers=hdr(admin)).status_code == 200
    actions = [a["action"] for a in env.get("/api/v1/admin/audit", headers=hdr(admin)).json()]
    assert "question.create" in actions and "question.archive" in actions


def test_bot_login_flow_one_time(env):
    code = env.post("/api/v1/auth/bot-login/start").json()["code"]
    assert env.get(f"/api/v1/auth/bot-login/{code}").json() == {"status": "pending"}
    assert env.post("/api/v1/internal/bot/login-confirm",
                    json={"code": code, "telegram_id": 99, "first_name": "Vali"}).status_code == 403
    ok = env.post("/api/v1/internal/bot/login-confirm", headers=BOT,
                  json={"code": code, "telegram_id": 99, "first_name": "Vali"})
    assert ok.status_code == 200
    res = env.get(f"/api/v1/auth/bot-login/{code}").json()
    assert res["status"] == "ok" and res["user"]["display_name"] == "Vali"
    assert env.get(f"/api/v1/auth/bot-login/{code}").status_code == 404  # bir martalik


def test_payment_idempotent_and_amount_checked(env):
    from app import db
    from app.models import Payment, Plan, User
    from app.services import appconfig
    tok = login(env, 40, "Payer")
    with db.session_factory()() as s:
        appconfig.ensure_defaults(s)
        plan, user = s.query(Plan).first(), s.query(User).filter_by(telegram_id=40).one()
        pay = Payment(user_id=user.id, plan_id=plan.id, amount=plan.price_stars)
        s.add(pay); s.commit()
        pid, amt = pay.id, pay.amount
    body = {"payload": f"pay:{pid}", "telegram_id": 40, "charge_id": "ch_1", "amount": amt}
    assert env.post("/api/v1/internal/bot/payment-done", headers=BOT, json={**body, "amount": amt + 1}).status_code == 404
    assert env.post("/api/v1/internal/bot/payment-done", headers=BOT, json=body).json()["granted"] is True
    assert env.post("/api/v1/internal/bot/payment-done", headers=BOT, json=body).json()["granted"] is False
    assert env.get("/api/v1/me", headers=hdr(tok)).json()["is_premium"] is True


def test_season_mode_setting_validated(env):
    tok = make_admin(env)
    assert env.get("/api/v1/config").json()["settings"]["season_mode"] == "auto"
    r = env.put("/api/v1/admin/settings", headers=hdr(tok), json={"season_mode": "summer"})
    assert r.json()["season_mode"] == "summer"
    assert env.get("/api/v1/config").json()["settings"]["season_mode"] == "summer"
    r = env.put("/api/v1/admin/settings", headers=hdr(tok), json={"season_mode": "<script>"})
    assert r.json()["season_mode"] == "auto"  # noto'g'ri qiymat avtomatik rejimga qaytadi
