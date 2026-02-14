
# app/ml/evaluation/compare_models.py

from app.ml.registry.model_registry import ModelRegistry
from app.ml.evaluation.evaluate_model import evaluate_model
from app.ml.datasets.dataset_builder import build_raw_dataset, build_raw_dataset_smina
# from app.ml.datasets.dataset_cache import get_dataset_for_model
from app.core.task_cache import update_task, fail_task
from app.db.database import SessionLocal
from sqlalchemy.orm import Session


def compare_models(model_1: str, model_2: str, task_id: str):
    registry = ModelRegistry()
    db: Session = SessionLocal()

    try:
        results = {}
        configs = {}

        for i, model_name in enumerate([model_1, model_2], start=1):

            update_task(
                task_id,
                message=f"Cargando modelo {model_name}",
                progress=10 + (i - 1) * 40
            )

            model, scaler, feature_config = registry.get(model_name)

            update_task(
                task_id,
                message=f"Construyendo dataset para {model_name}",
                progress=20 + (i - 1) * 40
            )

            if model_name.startswith("xgb"):
                df = build_raw_dataset(db, n_data=feature_config["n_data"])
            elif model_name.startswith("lgbm"):
                df = build_raw_dataset_smina(db, n_data=feature_config["n_data"])
            else:
                raise ValueError(f"Modelo no soportado: {model_name}")

            update_task(
                task_id,
                message=f"Evaluando {model_name}",
                progress=40 + (i - 1) * 40
            )

            metrics = evaluate_model(model, scaler, feature_config, df)
            print("metrics:", metrics["r2"])
            results[model_name] = metrics
            configs[model_name] = feature_config

        update_task(
            task_id,
            status="done",
            progress=100,
            message="Comparación finalizada",
            result={
                "results": results,
                "configs": configs,
                "model_1": model_1,
                "model_2": model_2,
            }
        )

    except Exception as e:
        fail_task(task_id, e)

    finally:
        db.close()


def run_compare_models_task(task_id, model_1, model_2):
    compare_models(model_1, model_2, task_id=task_id)


# def compare_models(model_1: str, model_2: str):
#     registry = ModelRegistry()
#     db: Session = SessionLocal()
#
#     try:
#         results = {}
#         configs = {}
#
#         for model_name in [model_1, model_2]:
#
#             update_task(task_id, message=f"Cargando modelo {model_name}...", progress=10)
#             model, scaler, feature_config = registry.get(model_name)
#
#             update_task(task_id, message=f"Construyendo datasets de {model_name}...", progress=30)
#             if model_name.startswith("xgb"):
#                 df = build_raw_dataset(db)
#
#             elif model_name.startswith("lgbm"):
#                 df = build_raw_dataset_smina()
#             else:
#                 raise ValueError(f"Modelo no soportado: {model_name}")
#
#             update_task(task_id, message=f"Evaluando modelo {model_name}..", progress=60)
#             metrics = evaluate_model(model, scaler, feature_config, df)
#             results[model_name] = metrics
#             configs[model_name] = feature_config
#
#         #return results, configs
#         update_task(
#             task_id,
#             status="done",
#             progress=100,
#             message="Comparación finalizada",
#             result=[results, configs]
#         )
#
#     except Exception as e:
#         fail_task(task_id, str(e))
#
#     finally:
#         db.close()



