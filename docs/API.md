# API v1

Базовый путь `/api/v1`. Авторизация: `Authorization: Bearer <token>` (токен выдаёт `POST /auth/telegram`).
Ошибки: `{"error": {"code": "...", "message": "..."}}`. Коды: 401 unauthorized/invalid_init_data · 404 not_found-типы · 409 конфликт состояния · 410 session_expired · 413 слишком большой запрос · 422 validation · 429 rate_limited.

| Метод и путь | Статус | Описание |
|---|---|---|
| POST /auth/telegram `{init_data}` | ✅ | Проверка подписи и `auth_date` на сервере → `{token, user}`. 401 при подделке/просрочке |
| POST /auth/dev | ✅ только dev | Скрыт; 404 если `DEV_AUTH_ENABLED` не включён; запрещён в prod |
| GET /health | ✅ | `{"status":"ok"}` + проверка БД |
| GET /me | ✅ | Профиль, XP, уровень, серия, `rank` |
| PATCH /me/settings | ✅ | language uz/ru, grade 5–11, avatar, display_name ≤24, hidden_from_leaderboard. Лишние поля → 422 |
| GET /subjects?grade= | ✅ | Предметы + число доступных вопросов |
| GET /grades | ✅ | Классы 5–11 + число вопросов |
| GET /topics?subject=&grade= | ✅ | Темы, где есть вопросы |
| POST /quiz/sessions `{subject, topic_id?, difficulty?, count 5–20, language?}` | ✅ | 201; 404 no_questions; 409 grade_required |
| GET /quiz/sessions/{id} | ✅ | Прогресс + текущий вопрос (без ответа) |
| POST /quiz/sessions/{id}/answers `{question_id, answer}` | ✅ | single → индекс; numeric → число/строка. 409 повтор/не по порядку; 422 неверный формат; 410 просрочено |
| POST /quiz/sessions/{id}/finish | ✅ | Итог, XP, разбор ошибок. Идемпотентно |
| GET /leaderboard?grade= | ✅ частично | Только общий рейтинг по XP. Нет рейтинга по предметам и недельного |
| GET /profile/{public_id} | ✅ | Публичный профиль; скрытый → 404 |
| POST/DELETE /matches/queue, POST /matches/invite, GET /matches/{id}, POST /matches/{id}/answers | ❌ не реализовано | Этап 5 |
| POST /reports | ❌ не реализовано | Этап 6 |
