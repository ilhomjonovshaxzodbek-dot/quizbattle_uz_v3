"""Наполнение БД: предметы, темы и вопросы.

Вопросы берутся из JSON-файла (по умолчанию backend/questions_full_735.json, либо путь из
переменной окружения QUESTIONS_JSON). Каждый вопрос проверяется (app/seed_loader.py):
некорректные пропускаются и попадают в отчёт, остальные загружаются. Если файла нет —
загружается встроенный набор из 13 ДЕМО-вопросов.

Вопросы из JSON получают verification_status = "needs_review", демо — "demo_unverified".
Ни те, ни другие не проверены редактором по учебнику, поэтому в production
(ALLOW_UNVERIFIED_CONTENT=false) они не выдаются, пока редактор не переведёт их в "verified".
"""
from __future__ import annotations

import os
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Question, Subject, Topic
from .seed_loader import load_questions, validate_item

DEFAULT_JSON = Path(__file__).resolve().parent.parent / "questions_full_735.json"
DEMO_SOURCE = "DEMO — не из официального учебника, требует проверки"
MAX_ERRORS_SHOWN = 20

SUBJECTS = [
    ("math", "Matematika", "Математика", "math", 1),
    ("physics", "Fizika", "Физика", "physics", 2),
    ("geography", "Geografiya", "География", "globe", 3),
    ("history", "Tarix", "История", "history", 4),
    ("chemistry", "Kimyo", "Химия", "chemistry", 5),
    ("english", "Ingliz tili", "Английский язык", "english", 6),
    ("russian", "Rus tili", "Русский язык", "russian", 7),
]

TOPICS = [
    ("math", "arithmetic", "Arifmetika", "Арифметика"),
    ("math", "geometry", "Geometriya", "Геометрия"),
    ("physics", "mechanics", "Mexanika", "Механика"),
    ("physics", "thermal", "Issiqlik hodisalari", "Тепловые явления"),
    ("geography", "world", "Dunyo geografiyasi", "География мира"),
    ("geography", "uzbekistan", "Oʻzbekiston geografiyasi", "География Узбекистана"),
    ("history", "uzbekistan", "Oʻzbekiston tarixi", "История Узбекистана"),
    ("chemistry", "organic", "Organik kimyo", "Органическая химия"),
    ("chemistry", "inorganic", "Noorganik kimyo", "Неорганическая химия"),
    ("english", "grammar", "Grammatika", "Грамматика"),
    ("english", "vocabulary", "Leksika", "Лексика"),
    ("russian", "grammar", "Grammatika", "Грамматика"),
    ("russian", "vocabulary", "Leksika", "Лексика"),
]

TOPICS_BY_SUBJECT: dict[str, set[str]] = {}
for _subj, _code, _uz, _ru in TOPICS:
    TOPICS_BY_SUBJECT.setdefault(_subj, set()).add(_code)

# Встроенный демо-набор:
# (key, subject, topic, grade, difficulty, type, uz, ru, options_uz, options_ru, correct, tol, unit, expl_uz, expl_ru)
DEMO = [
    ("m5-mul", "math", "arithmetic", 5, "easy", "single",
     "12 × 8 nechaga teng?", "Чему равно 12 × 8?",
     ["96", "86", "108", "98"], ["96", "86", "108", "98"], 0, 0, None,
     "12 × 8 = 96.", "12 × 8 = 96."),
    ("m5-prime", "math", "arithmetic", 5, "medium", "single",
     "Quyidagi sonlardan qaysi biri tub son?", "Какое из чисел является простым?",
     ["9", "15", "17", "21"], ["9", "15", "17", "21"], 2, 0, None,
     "17 faqat 1 ga va oʻziga boʻlinadi. Qolganlari 3 ga boʻlinadi.",
     "17 делится только на 1 и на себя. Остальные числа делятся на 3."),
    ("m5-area", "math", "geometry", 5, "easy", "numeric",
     "Toʻgʻri toʻrtburchakning uzunligi 9 sm, eni 4 sm. Uning yuzini toping (sm²).",
     "Длина прямоугольника 9 см, ширина 4 см. Найдите его площадь (см²).",
     None, None, 36, 0, "sm²",
     "Yuza = uzunlik × en = 9 × 4 = 36.", "Площадь = длина × ширина = 9 × 4 = 36."),
    ("m6-angle", "math", "geometry", 6, "easy", "numeric",
     "Uchburchakning ikki burchagi 50° va 60°. Uchinchi burchagini toping (gradus).",
     "Два угла треугольника равны 50° и 60°. Найдите третий угол (в градусах).",
     None, None, 70, 0, "°",
     "Uchburchak burchaklari yigʻindisi 180°: 180 − 50 − 60 = 70.",
     "Сумма углов треугольника 180°: 180 − 50 − 60 = 70."),
    ("p7-speed", "physics", "mechanics", 7, "easy", "numeric",
     "Jism 10 s da 50 m yoʻl bosdi. Oʻrtacha tezligi necha m/s?",
     "Тело за 10 с прошло 50 м. Чему равна средняя скорость (м/с)?",
     None, None, 5, 0, "m/s",
     "v = s / t = 50 / 10 = 5 m/s.", "v = s / t = 50 / 10 = 5 м/с."),
    ("p7-force", "physics", "mechanics", 7, "easy", "single",
     "Kuchning SI tizimidagi oʻlchov birligi qaysi?", "Какая единица силы в системе СИ?",
     ["Joul", "Nyuton", "Vatt", "Paskal"], ["Джоуль", "Ньютон", "Ватт", "Паскаль"], 1, 0, None,
     "Kuch nyutonda (N) oʻlchanadi.", "Сила измеряется в ньютонах (Н)."),
    ("p8-boil", "physics", "thermal", 8, "easy", "single",
     "Suv normal atmosfera bosimida necha °C da qaynaydi?",
     "При какой температуре (°C) кипит вода при нормальном атмосферном давлении?",
     ["50", "90", "100", "120"], ["50", "90", "100", "120"], 2, 0, None,
     "Normal bosimda suv 100 °C da qaynaydi.", "При нормальном давлении вода кипит при 100 °C."),
    ("g5-capital", "geography", "uzbekistan", 5, "easy", "single",
     "Oʻzbekistonning poytaxti qaysi shahar?", "Какой город является столицей Узбекистана?",
     ["Samarqand", "Buxoro", "Toshkent", "Xiva"], ["Самарканд", "Бухара", "Ташкент", "Хива"], 2, 0, None,
     "Poytaxt — Toshkent.", "Столица — Ташкент."),
    ("g5-ocean", "geography", "world", 5, "easy", "single",
     "Eng katta okean qaysi?", "Какой океан самый большой?",
     ["Atlantika", "Tinch okeani", "Hind", "Shimoliy Muz"],
     ["Атлантический", "Тихий", "Индийский", "Северный Ледовитый"], 1, 0, None,
     "Tinch okeani maydoni boʻyicha eng katta.", "Тихий океан — самый большой по площади."),
    ("g6-peak", "geography", "world", 6, "medium", "single",
     "Dunyodagi eng baland togʻ choʻqqisi qaysi?", "Какая гора является высочайшей в мире?",
     ["Everest (Jomolungma)", "K2", "Elbrus", "Monblan"],
     ["Эверест (Джомолунгма)", "К2", "Эльбрус", "Монблан"], 0, 0, None,
     "Everest (Jomolungma) dengiz sathidan eng baland.", "Эверест (Джомолунгма) — высочайшая вершина мира."),
    ("h6-timur", "history", "uzbekistan", 6, "medium", "single",
     "Amir Temur qaysi yilda tugʻilgan?", "В каком году родился Амир Темур?",
     ["1336", "1370", "1405", "1220"], ["1336", "1370", "1405", "1220"], 0, 0, None,
     "Amir Temur 1336-yilda Kesh (Shahrisabz) yaqinida tugʻilgan.",
     "Амир Темур родился в 1336 году близ Кеша (Шахрисабз)."),
    ("h6-ulugbek", "history", "uzbekistan", 6, "medium", "single",
     "Mirzo Ulugʻbek rasadxonasi qaysi shaharda qurilgan?", "В каком городе построена обсерватория Улугбека?",
     ["Buxoro", "Samarqand", "Xiva", "Qoʻqon"], ["Бухара", "Самарканд", "Хива", "Коканд"], 1, 0, None,
     "Ulugʻbek rasadxonasi Samarqandda qurilgan.", "Обсерватория Улугбека построена в Самарканде."),
    ("h6-indep", "history", "uzbekistan", 6, "easy", "single",
     "Oʻzbekiston mustaqilligi qaysi yilda eʼlon qilingan?", "В каком году провозглашена независимость Узбекистана?",
     ["1989", "1990", "1991", "1992"], ["1989", "1990", "1991", "1992"], 2, 0, None,
     "Mustaqillik 1991-yil 31-avgustda eʼlon qilingan.", "Независимость провозглашена 31 августа 1991 года."),
]


def _demo_items() -> list[dict]:
    """Демо-кортежи -> тот же формат и та же проверка, что у вопросов из JSON."""
    items = []
    for (key, subj, topic, grade, diff, qtype, s_uz, s_ru, o_uz, o_ru, correct, tol, unit, e_uz, e_ru) in DEMO:
        raw = {"key": key, "subject": subj, "topic": topic, "grade": grade, "difficulty": diff,
               "type": qtype, "uz": s_uz, "ru": s_ru, "options_uz": o_uz, "options_ru": o_ru,
               "correct_idx": correct if qtype == "single" else None,
               "numeric_val": correct if qtype == "numeric" else None,
               "tolerance": tol, "unit": unit, "exp_uz": e_uz, "exp_ru": e_ru}
        items.append(validate_item(raw, TOPICS_BY_SUBJECT))
    return items


def _ensure_subjects_and_topics(db: Session) -> dict[tuple[str, str], Topic]:
    subjects: dict[str, Subject] = {}
    for code, uz, ru, icon, order in SUBJECTS:
        s = db.execute(select(Subject).where(Subject.code == code)).scalar_one_or_none()
        if s is None:
            s = Subject(code=code, name_uz=uz, name_ru=ru, icon=icon, sort_order=order)
            db.add(s)
            db.flush()
        subjects[code] = s
    topics: dict[tuple[str, str], Topic] = {}
    for subj, code, uz, ru in TOPICS:
        t = db.execute(select(Topic).where(Topic.subject_id == subjects[subj].id, Topic.code == code)
                       ).scalar_one_or_none()
        if t is None:
            t = Topic(subject_id=subjects[subj].id, code=code, name_uz=uz, name_ru=ru)
            db.add(t)
            db.flush()
        topics[(subj, code)] = t
    return topics


def _select_source(json_path: Path) -> tuple[list[dict], str, str]:
    """(вопросы, verification_status, source_title). Печатает отчёт об ошибках."""
    if json_path.exists():
        items, errors = load_questions(json_path, TOPICS_BY_SUBJECT)
        print(f"{json_path.name}: корректных вопросов {len(items)}, пропущено {len(errors)}")
        for message in errors[:MAX_ERRORS_SHOWN]:
            print(f"  ! {message}")
        if len(errors) > MAX_ERRORS_SHOWN:
            print(f"  … и ещё {len(errors) - MAX_ERRORS_SHOWN} ошибок")
        return items, "needs_review", f"{json_path.name} — требует редакторской проверки"
    print(f"Файл {json_path} не найден — загружаю встроенный набор из {len(DEMO)} демо-вопросов.")
    return _demo_items(), "demo_unverified", DEMO_SOURCE


def seed(db: Session, json_path: Path | None = None) -> int:
    path = Path(json_path or os.environ.get("QUESTIONS_JSON") or DEFAULT_JSON)
    topics = _ensure_subjects_and_topics(db)
    items, verification, source = _select_source(path)

    existing = set(db.execute(
        select(Question.seed_key).where(Question.seed_key.is_not(None))).scalars())
    subject_ids = {s.code: s.id for s in db.execute(select(Subject)).scalars()}

    created = 0
    for q in items:
        if q["key"] in existing:
            continue
        db.add(Question(
            seed_key=q["key"], subject_id=subject_ids[q["subject"]],
            topic_id=topics[(q["subject"], q["topic"])].id, grade=q["grade"],
            difficulty=q["difficulty"], question_type=q["type"],
            statement_uz=q["uz"], statement_ru=q["ru"],
            options_uz=q["options_uz"], options_ru=q["options_ru"],
            correct_option=q["correct_option"], correct_numeric=q["correct_numeric"],
            tolerance=q["tolerance"], unit=q["unit"],
            explanation_uz=q["exp_uz"], explanation_ru=q["exp_ru"],
            source_title=source, verification_status=verification, status="published",
        ))
        existing.add(q["key"])
        created += 1
    db.commit()
    return created
