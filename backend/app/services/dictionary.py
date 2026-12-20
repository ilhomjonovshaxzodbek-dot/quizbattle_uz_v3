import json
from pathlib import Path
from typing import Any


DICTIONARY_PATH = Path(__file__).resolve().parents[2] / "dictionary.json"


def load_dictionary(path: Path = DICTIONARY_PATH) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    words = data.get("words")
    if not isinstance(words, list):
        raise ValueError("dictionary.json must contain a 'words' list")
    return words


def get_words(
    topic: str | None = None,
    level: str | None = None,
    query: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    items = load_dictionary()
    if topic:
        items = [w for w in items if str(w.get("topic", "")).lower() == topic.lower()]
    if level:
        items = [w for w in items if str(w.get("level", "")).upper() == level.upper()]
    if query:
        q = query.strip().lower()
        items = [
            w
            for w in items
            if any(
                q in str(w.get(field, "")).lower()
                for field in ("id", "topic", "en", "ru", "uz", "ko", "ko_rom")
            )
        ]
    total = len(items)
    sliced = items[offset : offset + limit]
    return {"total": total, "limit": limit, "offset": offset, "items": sliced}
