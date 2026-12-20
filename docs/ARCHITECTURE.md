# Quiz Battle UZ — архитектура и план (этап 1)

## Допущения
- MVP-вертикаль: одиночная тренировка. Дуэли, админ-панель, импорт/экспорт, достижения — следующие этапы.
- Языки: uz (латиница) и ru. Часовой пояс дня/серии: Asia/Tashkent (UTC+5, без перехода на летнее время).
- Один origin: nginx отдаёт frontend и проксирует `/api` в backend → CORS не нужен.
- Telegram-токен и `APP_SECRET` — только в окружении сервера.
- Вопросы хранятся в БД; опции (`options_uz/ru`) — JSON-поле в `questions` (не отдельная таблица `QuestionOption`), `AttemptAnswer` слит в `attempt_items`. Это упрощение MVP, при росте можно нормализовать.

## Стек (как в ТЗ)
React + TypeScript + Vite · FastAPI + Pydantic + SQLAlchemy 2 · PostgreSQL (prod) / SQLite (только локально) · Docker Compose · aiogram (бот).
Redis сейчас не нужен: rate limit в памяти процесса (ограничение — один воркер).

## Структура репозитория
```
backend/app/
  core/      telegram_auth.py (HMAC initData) · security.py (токены) · scoring.py (XP, числа) · ratelimit.py · errors.py
  services/  users · catalog · quiz · leaderboard      ← бизнес-логика, без HTTP
  api.py     тонкие обработчики /api/v1/*
  models.py  schemas.py  config.py  db.py  seed.py  init_db.py  main.py
backend/tests/   test_core.py (чистая логика) · test_api.py (интеграция)
frontend/src/    App.tsx · api.ts · i18n.ts · styles.css
bot/bot.py       docker-compose.yml  .env.example  docs/
```
Зарезервированные модули без кода: matchmaking, matches, achievements, admin, moderation, analytics, notifications.

## ER-диаграмма (реализованные таблицы)
```mermaid
erDiagram
  USERS ||--o{ QUIZ_ATTEMPTS : starts
  USERS ||--o{ XP_TRANSACTIONS : earns
  SUBJECTS ||--o{ TOPICS : has
  SUBJECTS ||--o{ QUESTIONS : has
  TOPICS ||--o{ QUESTIONS : groups
  QUIZ_ATTEMPTS ||--o{ ATTEMPT_ITEMS : contains
  QUESTIONS ||--o{ ATTEMPT_ITEMS : served_as
  QUIZ_ATTEMPTS }o--|| SUBJECTS : about
```
Ключевые ограничения: `users.telegram_id` UNIQUE; `attempt_items` UNIQUE(attempt_id, position) и (attempt_id, question_id); `xp_transactions` UNIQUE(reason, ref_type, ref_id) — база не даст начислить XP за одну попытку дважды.
Планируются: Match, MatchParticipant, MatchAnswer, Achievement, UserAchievement, Report, AdminRole, AuditLog, QuestionRevision.

## Как защищена тренировка
1. Порядок и набор вопросов выбирает сервер при создании сессии; клиент получает **только текущий вопрос без ответа**.
2. Ответ принимается только на текущий вопрос по порядку; повтор → 409. Время выдачи/ответа пишется сервером.
3. Правильный ответ и объяснение возвращаются только после фиксации ответа.
4. XP считает сервер при `finish`; повторный `finish` возвращает тот же результат без нового начисления; дневной лимит XP (по умолчанию 300).
5. Чужая сессия неотличима от несуществующей (404). Скрытый профиль неотличим от несуществующего.
6. Одна активная попытка на пользователя (старые → `abandoned`, XP не дают). TTL попытки 30 мин.

## Риски
| Риск | Мера |
|---|---|
| Образовательный контент не сверен с учебниками | Весь seed помечен `demo_unverified`; в prod не выдаётся (`ALLOW_UNVERIFIED_CONTENT=false`); нужен редактор-предметник |
| Нет Alembic-миграций | Сейчас `create_all` (не меняет существующие таблицы) — добавить Alembic до первого релиза с данными |
| Rate limit в памяти | Один воркер; для нескольких — Redis |
| Несовершеннолетние | Храним только telegram_id + имя; скрытие из рейтинга; нужна юридическая проверка (ПДн, дети) до запуска; удаление аккаунта пока не реализовано |
| Накрутка рейтинга | Дневной лимит XP; эвристики/модерация — этап 5–6 |
| Заявленные в ТЗ функции ещё не сделаны | См. таблицу статуса в README |

## Расходы (категории, без обещаний)
Цены я не проверял — уточняйте у провайдеров.
- **Инфраструктура:** небольшой VPS (Docker, 1–2 ГБ RAM достаточно для MVP), домен, бэкапы. HTTPS через Caddy/Let's Encrypt — бесплатно.
- **Разработка:** основная статья; бюджет 1–5 млн сум её, вероятно, не покрывает при найме — это моя оценка, не расчёт.
- **Контент:** главная скрытая статья — написание и сверка вопросов с официальными учебниками (работа учителей-предметников по 4 предметам × 7 классам × 2 языка).
- **Поддержка:** модерация, обновление программы, ответы на обращения.
