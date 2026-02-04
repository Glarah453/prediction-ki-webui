import uuid
import time


# -----------------------------
# Configuración
# -----------------------------
CACHE_TTL = 7 * 24 * 60 * 60  # 1 semana en segundos

# -----------------------------
# Cache en memoria
# -----------------------------
RANKING_CACHE = {}


def save_ranking(df, title: str, meta: dict | None = None) -> str:
    """
    Guarda un ranking en cache y retorna su ID
    """
    key = str(uuid.uuid4())
    RANKING_CACHE[key] = {
        "df": df,
        "title": title,
        "meta": meta or {},
        "created_at": time.time()
    }
    return key


def get_ranking(key: str):
    """
    Obtiene un ranking si existe y no ha expirado
    """
    item = RANKING_CACHE.get(key)

    if not item:
        return None

    # Expiración
    if time.time() - item["created_at"] > CACHE_TTL:
        delete_ranking(key)
        return None

    return item


def delete_ranking(key: str):
    """
    Elimina un ranking del cache
    """
    if key in RANKING_CACHE:
        del RANKING_CACHE[key]


def cleanup_expired_rankings():
    """
    Limpia rankings expirados (opcional, manual o cron)
    """
    now = time.time()
    keys_to_delete = [
        k for k, v in RANKING_CACHE.items()
        if now - v["created_at"] > CACHE_TTL
    ]

    for k in keys_to_delete:
        delete_ranking(k)
