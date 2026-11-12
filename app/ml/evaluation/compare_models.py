
# app/ml/evaluation/compare_models.py

from app.ml.registry.model_registry import ModelRegistry
from app.ml.evaluation.evaluate_model import evaluate_model
# from app.ml.datasets.dataset_builder import build_raw_dataset, build_raw_dataset_smina
from app.ml.datasets.dataset_builder import build_raw_dataset_evaluation, build_raw_dataset_smina_evaluation
# from app.ml.datasets.dataset_cache import get_dataset_for_model
from app.core.task_cache import update_task, fail_task
from app.db.database import SessionLocal
from sqlalchemy.orm import Session
import traceback



def compare_models(model_1: str, model_2: str, task_id: str):
    registry = ModelRegistry()
    db: Session = SessionLocal()

    try:
        results = {}
        configs = {}

        for i, model_name in enumerate([model_1, model_2], start=1):

            update_task(
                task_id,
                message=f"⚙️ Cargando modelo {model_name}",
                progress=10 + (i - 1) * 40
            )

            model, scaler, feature_config = registry.get(model_name)

            update_task(
                task_id,
                message=f"📥 Construyendo dataset para {model_name}",
                progress=20 + (i - 1) * 40
            )

            if model_name.startswith("xgb"):
                df = build_raw_dataset_evaluation(
                    db, 
                    feature_config["dataset_versions_used"],
                    n_data=feature_config["n_data"],
                    selected_pair_ids=feature_config["selected_pair_ids"]
                )
                # print(df)
            elif model_name.startswith("lgbm"):
                df = build_raw_dataset_smina_evaluation(
                    db, 
                    feature_config["dataset_versions_used"],
                    n_data=feature_config["n_data"],
                    selected_pair_ids=feature_config["selected_pair_ids"]
                )
                # print(df)
            else:
                raise ValueError(f"Modelo no soportado: {model_name}")

            update_task(
                task_id,
                message=f"Evaluando {model_name}",
                progress=40 + (i - 1) * 40
            )

            metrics = evaluate_model(model, scaler, feature_config, df, model_name)

            # metrics["y_true"] = np.asarray(
            #     metrics["y_true"],
            #     dtype=float
            # ).tolist()
            #
            # metrics["y_pred"] = np.asarray(
            #     metrics["y_pred"],
            #     dtype=float
            # ).tolist()

            # print("metrics:", metrics["r2"])
            results[model_name] = metrics
            configs[model_name] = feature_config


        update_task(
            task_id,
            status="done",
            progress=100,
            message="✅ Comparación finalizada ✅",
            result={
                "results": results,
                "configs": configs,
                "model_1": model_1,
                "model_2": model_2,
            }
        )
        

    except Exception as e:
        fail_task(task_id, e)
        traceback.print_exc()

    finally:
        db.close()


def run_compare_models_task(task_id, model_1, model_2):
    compare_models(model_1, model_2, task_id=task_id)



