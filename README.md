# Quiz Battle UZ — этап 1–3 (вертикальный срез, одиночная тренировка)

Telegram-бот + Mini App для школьников 5–11 классов Узбекистана. Подробности: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/API.md](docs/API.md).

## Честный статус

| Часть | Статус |
|---|---|
| Проверка Telegram initData, токены, XP, числовые ответы, rate limit | ✅ написано и **протестировано** (37 тестов pytest пройдено) |
| Backend API (FastAPI + SQLAlchemy), сервисы, модели, seed | ⚠️ написано, **синтаксис проверен, но не запускалось** — в среде разработки нет fastapi/sqlalchemy и нет сети |
| Интеграционные тесты `tests/test_api.py` | ⚠️ написаны, **не выполнялись** (автоматически пропускаются без зависимостей) |
| Frontend (React) | ⚠️ написан, **не собирался и не открывался** (нет npm install) |
| Telegram-бот | ⚠️ написан, **не запускался** |
| Docker Compose | ⚠️ написан, **не запускался** |
| Дуэли 1 на 1, WebSocket | ❌ не реализовано (кнопка в UI отключена и подписана) |
| Админ-панель, роли, audit log, импорт/экспорт, жалобы | ❌ не реализовано (поле `users.role` зарезервировано) |
| Достижения, ежедневные задания, рейтинг по предметам, недельный | ❌ не реализовано |
| Alembic-миграции | ❌ нет (используется `create_all`) |
| Формулы (KaTeX), изображения в вопросах | ❌ нет |
| Удаление аккаунта | ❌ нет |
| Образовательный контент | ⚠️ 13 **демо**-вопросов, не из учебников, не проверены редактором |
| Публикация/хостинг | ❌ ничего не развёрнуто |

**MVP по критериям ТЗ (п. 24) пока НЕ готов.** Это основа, которую нужно запустить и проверить на вашей машине.

## Запуск локально (без Docker)
Требуется Python 3.12+, Node 20+.
```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest                                  # должны пройти ВСЕ тесты, включая test_api.py
export APP_ENV=dev DEV_AUTH_ENABLED=true BOT_TOKEN=000:dev
python -m app.init_db --seed
uvicorn app.main:app --reload           # http://localhost:8000/docs

cd ../frontend
npm install && npm run dev              # http://localhost:5173 (в браузере входит как Dev-пользователь)
```
Если `pytest` или `npm run build` покажут ошибки — пришлите вывод, я исправлю: я этот код не мог выполнить.

## Запуск в Docker (PostgreSQL)
```bash
cp .env.example .env     # заполните BOT_TOKEN, APP_SECRET, POSTGRES_PASSWORD, WEBAPP_URL
docker compose up -d --build
docker compose run --rm backend python -m app.init_db       # таблицы
docker compose run --rm -e ALLOW_UNVERIFIED_CONTENT=true backend python -m app.init_db --seed   # ТОЛЬКО демо/стейджинг
curl http://127.0.0.1:8080/api/v1/health                    # {"status":"ok"}
```
В production с `ALLOW_UNVERIFIED_CONTENT=false` демо-вопросы **не выдаются**: сначала нужен проверенный контент.

## Бот через BotFather
1. В Telegram откройте @BotFather → `/newbot` → получите токен. **Не присылайте его в чат и не коммитьте.** Запишите в `.env` на сервере.
2. `/setcommands`: `start`, `help`, `language`.
3. После настройки HTTPS-домена: `/newapp` (или кнопка меню через `/setmenubutton`) → укажите `WEBAPP_URL`.

## Домен и HTTPS
Mini App требует HTTPS. Самый простой путь — Caddy на хосте:
```
quiz.example.uz {
    reverse_proxy 127.0.0.1:8080
}
```
Caddy сам получает сертификат (DNS A-запись домена должна указывать на сервер). Укажите этот адрес в `WEBAPP_URL`.

## Первый администратор
Админ-панели ещё нет. Когда она появится, первый админ будет назначаться командой на сервере (без паролей по умолчанию). Сейчас роли не используются.

## Резервное копирование, обновление, откат
```bash
docker compose exec db pg_dump -U quizbattle quizbattle | gzip > backup-$(date +%F).sql.gz   # бэкап
git pull && docker compose up -d --build                                                     # обновление
git checkout <прошлый-тег> && docker compose up -d --build                                   # откат кода
gunzip -c backup-ДАТА.sql.gz | docker compose exec -T db psql -U quizbattle quizbattle       # восстановление
```
Автоматический бэкап настройте через cron на хосте. Восстановление проверьте на тестовой копии.

## Типичные ошибки
- «Откройте приложение внутри Telegram» — страница открыта в обычном браузере; нужен запуск через бота.
- 401 `invalid_init_data` — токен бота в `.env` не тот, или initData старше `INIT_DATA_MAX_AGE` (по умолчанию 1 час).
- 404 `no_questions` — для выбранного класса/предмета нет **выдаваемых** вопросов (демо отключены в prod).
- Backend не стартует в prod — нет `BOT_TOKEN` или `APP_SECRET` < 32 символов (это намеренная проверка).

## Следующий шаг (этап 4)
Запустить и подтвердить текущий срез, затем: Alembic, достижения/ежедневные задания, рейтинг по предметам. После — дуэли (этап 5).

Перед публичным запуском отдельно проверьте требования законодательства Узбекистана к персональным данным и детям.

---

# Yangi tuzilma: Android ilova + bot (sayt yo'q)

Sayt yo'q. Foydalanuvchi **APK ilova** va **Telegram bot** bilan ishlaydi. Backend (API) serverda alohida turadi.

| Qism | Qanday |
|---|---|
| Ilova | `frontend/` (React) + Capacitor. Android papka repoda saqlanmaydi: GitHub Actions uni o'zi yaratib, APK yig'adi |
| Bot | `bot/` — ilovani yuklab olishga yo'naltiradi, ilovaga kirishni tasdiqlaydi, Stars to'lovini qabul qiladi |
| Backend | `backend/` — API, admin API, Premium, reklama sozlamalari |
| Admin panel | Ilova ichida: Profil -> «Admin panel» (faqat `ADMIN_TELEGRAM_IDS` dagi akkauntlar) |
| Ranglar | `frontend/src/theme.css` (Lavender + Tropical Aqua) |

## 1. Backend va botni serverga qo'yish (Railway yoki VPS)
`.env.example` ni to'ldiring: `BOT_TOKEN`, `BOT_USERNAME`, `APP_SECRET`, `BOT_INTERNAL_SECRET`, `ADMIN_TELEGRAM_IDS`, `APP_DOWNLOAD_URL`.
Backend HTTPS bilan `https://api.sizning-domen.uz` kabi manzilda ochiq bo'lishi kerak (ilova shu manzilga ulanadi).
```bash
docker compose up -d --build
docker compose run --rm backend python -m app.init_db      # jadvallar + standart tariflar
```

## 2. APK ni GitHub Actions bilan yig'ish
1. Repozitoriyga yuklang (`main` shoxi).
2. GitHub -> Settings -> Secrets and variables -> Actions -> **Variables**: `API_URL` = `https://api.sizning-domen.uz/api/v1`
3. (Tavsiya, Play Market/yangilanishlar uchun) **Secrets**: `ANDROID_KEYSTORE_B64` (keystore faylning base64 si), `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`. Bo'lmasa debug APK chiqadi.
4. `main` ga push qiling yoki Actions -> «Android APK» -> Run workflow.
5. Tayyor APK: Actions artefakti va **Releases -> latest** ichida. Doimiy havola:
   `https://github.com/<login>/<repo>/releases/download/latest/quizbattle.apk` — buni `APP_DOWNLOAD_URL` ga yozing (bot shu havolani beradi).

Keystore yaratish (bir marta, saqlab qo'ying — yo'qolsa ilovani yangilab bo'lmaydi):
```bash
keytool -genkey -v -keystore release.keystore -alias quiz -keyalg RSA -keysize 2048 -validity 10000
base64 -w0 release.keystore      # shuni ANDROID_KEYSTORE_B64 ga
```

## Premium, reklama
- Premium: Telegram Stars. Reklamasiz + kunlik mashq limiti yo'q. Admin panelda qo'lda ham beriladi.
- Reklama joylari: `home_banner`, `result_banner`, `board_banner`, `profile_banner` (Admin -> Reklama). Hozir Yandex bloki ilova WebView ichida ko'rsatiladi; ilova uchun Yandex ko'pincha **Mobile Ads SDK** (native) talab qiladi — bu keyingi bosqich.
- Foydalanuvchilar o'quvchilar (5–11 sinf): reklama tarmog'ining bolalar qoidalarini va qonunchilikni tekshiring.

## Lokal ishlab chiqish
```bash
cd backend && pip install -r requirements-dev.txt && pytest
export APP_ENV=dev DEV_AUTH_ENABLED=true BOT_TOKEN=000:dev ADMIN_TELEGRAM_IDS=1000001
python -m app.init_db --seed && uvicorn app.main:app --reload
cd ../frontend && npm install && VITE_API_URL=http://localhost:8000/api/v1 npm run dev
```
Mavjud bazaga yangi ustunlar (`users.premium_until`, `users.is_banned`) `create_all` bilan qo'shilmaydi — Alembic yoki qo'lda `ALTER TABLE`.

---
Shahzodbek Ilhomjonov
