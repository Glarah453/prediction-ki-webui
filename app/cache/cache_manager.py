
import json
import uuid
from pathlib import Path
from datetime import datetime, timedelta

CACHE_DIR = Path("app/cache/files")
CACHE_DIR.mkdir(parents=True, exist_ok=True)

TTL_DAYS = 7

def _is_expired(created_at: str) -> bool:
    return datetime.utcnow() > datetime.fromisoformat(created_at) + timedelta(days=TTL_DAYS)


def save_cache(data: dict) -> str:
    cache_id = uuid.uuid4().hex
    payload = {
        "created_at": datetime.utcnow().isoformat(),
        "data": data
    }

    path = CACHE_DIR / f"{cache_id}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f)

    return cache_id


def load_cache(cache_id: str) -> dict | None:
    path = CACHE_DIR / f"{cache_id}.json"
    if not path.exists():
        return None

    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    if _is_expired(payload["created_at"]):
        path.unlink(missing_ok=True)
        return None

    return payload["data"]


def cleanup_cache():
    for file in CACHE_DIR.glob("*.json"):
        with open(file) as f:
            payload = json.load(f)
        if _is_expired(payload["created_at"]):
            file.unlink()
