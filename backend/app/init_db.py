"""Создаёт таблицы и (опционально) демо-данные.

    python -m app.init_db            # только таблицы
    python -m app.init_db --seed     # + демо-вопросы (помечены demo_unverified)

ВАЖНО: Alembic-миграции ещё не настроены (см. README, «Не готово»). Для production до их появления
используется create_all — он НЕ умеет изменять существующие таблицы.
"""
from __future__ import annotations

import sys

from .db import get_engine, session_factory
from .models import Base


def main() -> None:
    Base.metadata.create_all(get_engine())
    print("Таблицы созданы.")
    from .services import appconfig
    with session_factory()() as db:
        appconfig.ensure_defaults(db)
    if "--seed" in sys.argv:
        from .seed import seed
        with session_factory()() as db:
            created = seed(db)
        print(f"Демо-вопросов добавлено: {created}")


if __name__ == "__main__":
    main()
