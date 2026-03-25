import uuid
import time


# -----------------------------
# Configuración
# -----------------------------
# CACHE_TTL = 7 * 24 * 60 * 60  # 1 semana en segundos
# CACHE_TTL = 30 * 60        # 30 minutos  → sesión de trabajo normal
CACHE_TTL = 60 * 60        # 30 minutos  → sesión de trabajo normal

# -----------------------------
# Cache en memoria
# -----------------------------
RANKING_CACHE = {}


# def save_ranking(df, title: str, meta: dict | None = None) -> str:
#     """
#     Guarda un ranking en cache y retorna su ID
#     """
#     key = str(uuid.uuid4())
#     RANKING_CACHE[key] = {
#         "df": df,
#         "title": title,
#         "meta": meta or {},
#         "created_at": time.time()
#     }
#     return key

# ══════════════════════════════════════════════════════════════════
#  4. SAVE_RANKING — sobrescribir si ya existe uno del mismo tipo
#     Así no acumulas rankings viejos en RAM indefinidamente
# ══════════════════════════════════════════════════════════════════
 
def save_ranking(df, title: str, meta: dict | None = None) -> str:
    """
    Guarda un ranking en cache.
    Si ya existe uno con el mismo 'type' + identificadores clave,
    lo sobrescribe en lugar de acumular entradas.
    Retorna el ranking_id.
    """
    meta = meta or {}
 
    # Buscar si ya existe un ranking del mismo tipo para el mismo objeto
    # para no acumular en RAM (ej: mismo modelo + misma proteína)
    existing_key = _find_existing_key(meta)
    key = existing_key or str(uuid.uuid4())
 
    RANKING_CACHE[key] = {
        "df":         df,
        "title":      title,
        "meta":       meta,
        "created_at": time.time(),
        "downloads":  0,    # contador opcional, útil para debug
    }
    return key
 
 
def _find_existing_key(meta: dict) -> str | None:
    """
    Busca si ya hay un ranking en cache con los mismos metadatos clave.
    Si lo encuentra, retorna su key para sobrescribirlo.
    """
    if not meta:
        return None
 
    for key, item in RANKING_CACHE.items():
        m = item.get("meta", {})
        if (
            m.get("type")       == meta.get("type")
            and m.get("model")  == meta.get("model")
            # Agrega más campos según tus tipos de ranking:
            # and m.get("protein_id") == meta.get("protein_id")
            # and m.get("top_k")      == meta.get("top_k")
        ):
            return key
    return None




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
