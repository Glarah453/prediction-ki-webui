

import os
import pandas as pd
from sqlalchemy.orm import Session

from app.ml.datasets.dataset_builder import (
    build_raw_dataset,
    build_raw_dataset_smina
)

CACHE_DIR = "cache"
os.makedirs(CACHE_DIR, exist_ok=True)


def get_dataset_for_model(
    db: Session,
    model_name: str,
    feature_set: str
) -> pd.DataFrame:
    """
    Devuelve dataset desde cache o lo construye si no existe.
    """

    cache_file = f"{model_name}_{feature_set}.parquet"
    cache_path = os.path.join(CACHE_DIR, cache_file)

    # 🟢 Si existe → carga instantánea
    if os.path.exists(cache_path):
        print(f"[CACHE HIT] {cache_file}")
        return pd.read_parquet(cache_path)

    print(f"[CACHE MISS] Construyendo {cache_file}")

    # 🔵 Construcción según modelo
    if model_name.startswith("xgb"):
        df = build_raw_dataset(db)
    elif model_name.startswith("lgbm"):
        df = build_raw_dataset_smina()
    else:
        raise ValueError(f"Modelo no soportado: {model_name}")

    # Guardar cache
    df.to_parquet(cache_path)
    return df
