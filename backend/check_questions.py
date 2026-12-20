"""Проверка JSON с вопросами БЕЗ записи в базу.

    python check_questions.py                         # backend/questions_full_735.json
    python check_questions.py "C:\\путь\\к\\файлу.json"  # любой другой путь
"""
import sys
from collections import Counter
from pathlib import Path

from app.seed import DEFAULT_JSON, TOPICS_BY_SUBJECT
from app.seed_loader import load_questions


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_JSON
    if not path.exists():
        print(f"Файл не найден: {path}")
        return 2
    items, errors = load_questions(path, TOPICS_BY_SUBJECT)
    print(f"Корректных вопросов: {len(items)}; с ошибками (будут пропущены): {len(errors)}")
    by_subject = Counter(q["subject"] for q in items)
    by_grade = Counter(q["grade"] for q in items)
    print("По предметам:", dict(sorted(by_subject.items())))
    print("По классам:  ", dict(sorted(by_grade.items())))
    no_expl = sum(1 for q in items if not q["exp_uz"] or not q["exp_ru"])
    if no_expl:
        print(f"Без объяснения (uz или ru): {no_expl}")
    for message in errors[:50]:
        print("  !", message)
    if len(errors) > 50:
        print(f"  … и ещё {len(errors) - 50}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
