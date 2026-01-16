import uuid

RANKING_CACHE = {}

def save_ranking(df, title: str):
    key = str(uuid.uuid4())
    RANKING_CACHE[key] = {
        "df": df,
        "title": title
    }
    return key

def get_ranking(key: str):
    return RANKING_CACHE.get(key)

def delete_ranking(key: str):
    if key in RANKING_CACHE:
        del RANKING_CACHE[key]

