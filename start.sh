#!/bin/sh
# 1) jadvallar va standart tariflar (takrorlansa ham xavfsiz); SEED_ON_START=true bo'lsa savollar ham
if [ "$SEED_ON_START" = "true" ]; then python -m app.init_db --seed; else python -m app.init_db; fi || exit 1

# 2) bot shu serverning ichida ishlaydi (RUN_BOT=true bo'lsa)
if [ "$RUN_BOT" = "true" ]; then
  BACKEND_URL="http://127.0.0.1:${PORT:-8000}" python bot.py &
fi

# 3) API
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers --forwarded-allow-ips='*'
