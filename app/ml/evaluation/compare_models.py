
# app/ml/evaluation/compare_models.py

from app.ml.registry.model_registry import ModelRegistry
from app.ml.evaluation.evaluate_model import evaluate_model
from app.ml.datasets.dataset_builder import build_raw_dataset, build_raw_dataset_smina
from app.ml.datasets.dataset_cache import get_dataset_for_model
from app.db.database import SessionLocal
from sqlalchemy.orm import Session

def compare_models(model_1: str, model_2: str):
    registry = ModelRegistry()
    db: Session = SessionLocal()

    try:
        results = {}
        configs = {}

        for model_name in [model_1, model_2]:
            model, scaler, feature_config = registry.get(model_name)

            if model_name.startswith("xgb"):
                df = build_raw_dataset(db)
            elif model_name.startswith("lgbm"):
                df = build_raw_dataset_smina()
            else:
                raise ValueError(f"Modelo no soportado: {model_name}")

            metrics = evaluate_model(model, scaler, feature_config, df)
            results[model_name] = metrics
            configs[model_name] = feature_config

        return results, configs

    finally:
        db.close()



