import time
import pandas as pd
from pathlib import Path
from datetime import datetime
from app.core.task_cache import (
    create_task_list,
    append_task_message,
    update_task,
    is_task_cancelled,
    fail_task,
    # TASK_LOGS,
    TASK_CANCEL_FLAGS
)
from app.db.database import SessionLocal
from sqlalchemy.orm import Session
# from app.ml.datasets.dataset_builder import build_raw_dataset, build_raw_dataset_smina
from app.ml.datasets.dataset_builder import build_raw_dataset_train, build_raw_dataset_smina_train
from app.ml.models.xgb_model import XGBModel
from app.ml.models.lgbm_model import LGBMModel
from app.ml.optimization.bayes_types_opt import (
    OptunaNoCV,
    OptunaCV
)
# from app.ml.optimization.lgbm_bayes_opt import (
#     LGBMOptunaNoCV,
#     LGBMOptunaCV
# )
from app.ml.optimization.metrics import regression_metrics
from app.ml.preprocessing.preprocess import preprocess_dataset_train
from app.ml.registry.model_registry import ModelRegistry



def run_training_opt_with_task(
    model_type: str,
    cv_folds: int,
    n_trials: int,
    scoring: str,
    test_size: float,
    random_state: int,
    task_id: str,
    selected_pairs: list[int],
    # xgb_cant_data: int,
    # lgbm_cant_data: int,
    form,

):
    try:
        db: Session = SessionLocal()

        append_task_message(task_id, "\t🔍🔍🔍🔍🔍⚒️ Iniciando Optimización de Hiperparametros ⚒️🔍🔍🔍🔍🔍")
        # append_task_message(task_id, f"⚙️ Modelo: {model_type} - Random State: {random_state} - Test Size: {test_size} - CV folds: {cv_folds} - N trials: {n_trials} - N° de datos: {form['']} - Scoring: {scoring}⚙️ ")


        # =========================
        # Selección por modelo
        # =========================
        if model_type == "xgb":
            
            append_task_message(task_id, f"⚙️ Modelo: {model_type} - Random State: {random_state} - Test Size: {test_size} - CV folds: {cv_folds} - N trials: {n_trials} - N° de datos: {form['cant_data_selected']} - Scoring: {scoring}⚙️ ")
            model_class = XGBModel
            # param_space = eval(xgb_params)

            # 1. construir rangos desde el form
            raw_param_space = build_param_space(
                form=form,
                model_type=model_type
            )

            # 2. convertir a Optuna
            param_space = to_optuna_param_space(raw_param_space)

            # print("param_space_xgb:", param_space)

            # =========================
            # Dataset
            # =========================
            # dataset = build_raw_dataset(db, n_data=int(form["xgb_cant_data"]))
            # dataset_original = build_raw_dataset_train(db, n_data=int(form["cant_data"]))
            dataset_original = build_raw_dataset_train(
                db,
                # n_data=int(form["cant_data"]) if int(form["cant_data"]) > 0 else None,
                selected_pair_ids=selected_pairs if selected_pairs else None
            )
            print("dataset_train: \n", dataset_original)

            versiones_finales = sorted(dataset_original['version_set'].unique().tolist(), 
                           key=lambda x: int(x.replace('v', '')))
            
            dataset = dataset_original.drop(["version_set"], axis=1)
            append_task_message(task_id, f"📥📥 Cargando dataset, n° de filas {dataset.shape[0]}, n° de Columnas {dataset.shape[1]}....📥📥")
            # print("datos:", dataset)
            # print("datos columns:", dataset.columns)
            # print("dato Unnamed:", dataset['Unnamed: 0'])
            # print(dataset)
            # print(dataset.info())

            X_train_scaled, X_test_scaled, y_train_trans, y_test_trans, scaler, features = preprocess_dataset_train(
                df=dataset,
                # n_data=feature_config["n_data"],
                test_size=test_size,
                random_state=random_state
                # scaler=model_bundle["scaler"],
                # feature_set=model_bundle["feature_set"],
                # target=model_bundle["target"]
            )
            porcent_1, porcent_2 = ratio_string(test_size)
            append_task_message(task_id, f"\t✂️✂️✂️✂️ Split {porcent_1} para entrenamiento y {porcent_2} para testeo realizado...✂️✂️✂️✂️")
            append_task_message(task_id, f"Train size: X = ({X_train_scaled.shape[0]}) filas, ({X_train_scaled.shape[1]}) Columnas,  Y = ({y_train_trans.shape[0]}) filas")
            append_task_message(task_id, f"Test size: X = ({X_test_scaled.shape[0]}) filas, ({X_test_scaled.shape[1]}) Columnas,  Y = ({y_test_trans.shape[0]}) filas")
            # append_task_message(task_id, f"Train size Y: ({y_train_trans.shape[0]}) filas")
            # append_task_message(task_id, f"Test size Y: ({y_test_trans.shape[0]}) filas")

            Optimizer = (
                OptunaNoCV if cv_folds == 1 or cv_folds == 0 else OptunaCV
            )

        elif model_type == "lgbm":

            append_task_message(task_id, f"⚙️ Modelo: {model_type} - Random State: {random_state} - Test Size: {test_size} - CV folds: {cv_folds} - N trials: {n_trials} - N° de datos: {form['cant_data_selected']} - Scoring: {scoring}⚙️ ")
            model_class = LGBMModel
            # param_space = eval(lgbm_params)

            # 1. construir rangos desde el form
            raw_param_space = build_param_space(
                form=form,
                model_type=model_type
            )

            # 2. convertir a Optuna
            param_space = to_optuna_param_space(raw_param_space)
                
            # =========================
            # Dataset
            # =========================
            # dataset = build_raw_dataset_smina(db, n_data=int(form["lgbm_cant_data"]))
            # dataset_original = build_raw_dataset_smina_train(db, n_data=int(form["cant_data"]))
            dataset_original = build_raw_dataset_smina_train(
                db,
                # n_data=int(form["cant_data"]),
                selected_pair_ids=selected_pairs if selected_pairs else None
            )
            
            print("dataset_smina: \n", dataset_original)

            versiones_finales = sorted(dataset_original['version_set'].unique().tolist(), 
                           key=lambda x: int(x.replace('v', '')))
            
            dataset = dataset_original.drop(["version_set"], axis=1)
            append_task_message(task_id, f"📥📥 Cargando dataset, n° de filas {dataset.shape[0]}, n° de Columnas {dataset.shape[1]}....📥📥")
            # print("datos:", dataset)

            X_train_scaled, X_test_scaled, y_train_trans, y_test_trans, scaler, features = preprocess_dataset_train(
                df=dataset,
                # n_data=feature_config["n_data"],
                test_size=test_size,
                random_state=random_state
                # scaler=model_bundle["scaler"],
                # feature_set=model_bundle["feature_set"],
                # target=model_bundle["target"]
            )
            porcent_1, porcent_2 = ratio_string(test_size)
            append_task_message(task_id, f"\t✂️✂️✂️✂️ Split {porcent_1} para entrenamiento y {porcent_2} para testeo realizado...✂️✂️✂️✂️")
            append_task_message(task_id, f"Train size: X = ({X_train_scaled.shape[0]}) filas, ({X_train_scaled.shape[1]}) Columnas,  Y = ({y_train_trans.shape[0]}) filas")
            append_task_message(task_id, f"Test size: X = ({X_test_scaled.shape[0]}) filas, ({X_test_scaled.shape[1]}) Columnas,  Y = ({y_test_trans.shape[0]}) filas")
            # append_task_message(task_id, f"Train size Y: ({y_train_trans.shape[0]}) filas")
            # append_task_message(task_id, f"Test size Y: ({y_test_trans.shape[0]}) filas")

            Optimizer = (
                OptunaNoCV if cv_folds == 1 or cv_folds == 0 else OptunaCV
            )

        else:
            raise ValueError("Modelo no soportado")

        # =========================
        # Optimización (UNA SOLA)
        # =========================
        optimizer = Optimizer(
            model_class=model_class,
            n_trials=n_trials,
            task_id=task_id,
            param_space=param_space,
            seed=random_state,     # ✅ AQUÍ
            cv=cv_folds,          # solo usado si es CV
            scoring=scoring
        )

        append_task_message(
            task_id,
            f"\t🧷🧷🧷🧷🧷🧷 Optimización con CV de {cv_folds}.....🧷🧷🧷🧷🧷🧷" if cv_folds > 1 else "\t🧷🧷🧷🧷🧷🧷 Optimización sin CV.....🧷🧷🧷🧷🧷🧷"
        )      
        # append_task_message(task_id, f"🧷 Invervalo de Busqueda de Parametros: {param_space}...")

        if cv_folds == 1:
            start_time = time.time() 
            result = optimizer.optimize(
                X_train=X_train_scaled,
                X_test=X_test_scaled,
                y_train=y_train_trans,
                y_test=y_test_trans,
                # param_space=param_space
            )
            end_time = time.time()
        else:
            start_time = time.time() 
            result = optimizer.optimize(
                X=X_train_scaled,
                y=y_train_trans,
                # cv=cv_folds,
                # param_space=param_space
            )
            end_time = time.time()
        
        time_total = seconds_to_hms_clean(end_time - start_time)

        if is_task_cancelled(task_id):
            update_task(task_id, status="cancelled", progress=100)
            append_task_message(task_id, "\t⛔⛔⛔ Proceso cancelado por el usuario ⛔⛔⛔")
            append_task_message(task_id, f"🔧 Mejores Parametros: {result['best_params']}")
            append_task_message(task_id, f"📉 Mejor Valor de Metrica: {result['best_value']:.4f}")
            append_task_message(task_id, f"📋 Total de Trials: {result['n_trials']}")
            append_task_message(task_id, f"🕒 Total Time: {time_total}")
            return

        update_task(task_id, alert="✅✅✅ Optimización finalizada ✅✅✅")
        update_task(task_id, end=f"📦 Construyendo Modelo {model_type} con mejores parametros para guardarlo...")
        append_task_message(task_id, "\t✅✅✅✅✅✅ Optimización finalizada ✅✅✅✅✅✅")
        append_task_message(task_id, f"🔧 Mejores Parametros: {result['best_params']}")
        append_task_message(task_id, f"📈 Mejor Valor de Metrica: {result['best_value']:.4f}")
        append_task_message(task_id, f"📋 Total de Trials: {result['n_trials']}")
        append_task_message(task_id, f"🕒 Total Time: {time_total}")


        registry = ModelRegistry()

        model_info = registry.register_new_version(
            framework=model_type,
            task="regression"
        )

        model_dir = Path(model_info["path"])
        version_name = model_info["version"]

        append_task_message(task_id, f"⚒️ Creando registro para el Modelo version {version_name}⚒️ ")

        if model_type == "xgb":
            final_model = XGBModel(
                # model_name=model_type,
                seed=random_state,  
                version=version_name
            )
        elif model_type == "lgbm":
            final_model = LGBMModel(
                # model_name=model_type,
                seed=random_state, 
                version=version_name
            )

        final_model.build_model(**result["best_params"])
        final_model.scaler = scaler  # o el scaler que uses
        # features = dataset.drop(columns=['affinity'])
        final_model.feature_names = features

        append_task_message(task_id, f"🛠️⚙️ Entrenando el Modelo {model_type} con mejores parametros")
        update_task(task_id, end=f"📦⚙️ Entrenando el Modelo {model_type} con mejores parametros para guardar en PKL...")

        final_model.train(X_train_scaled, y_train_trans)
        y_preds = final_model.predict(X_test_scaled)

        metrics = regression_metrics(y_test_trans, y_preds)

        if scoring == "r2":
            best_metric = f"{metrics['r2']:.4f}"
            append_task_message(task_id, f"📊 Metrica obtenida con mejores parametros: {best_metric} 📊")

        elif scoring == "rmse":
            best_metric = f"{metrics['rmse']:.4f}"
            append_task_message(task_id, f"📊 Metrica obtenida con mejores parametros: {best_metric} 📊")

        elif scoring == "mae":
            best_metric = f"{metrics['mae']:.4f}"
            append_task_message(task_id, f"📊 Metrica obtenida con mejores parametros: {best_metric} 📊")

        feature_metadata = {
            # "model": model_type,
            "model": "XgboostRegressor" if model_type == 'xgb' else "LightGBMRegressor",
            "version": version_name,
            "voc_feature_set": "padelpy_v1",  # si viene de otro lado pásalo dinámico
            "protein_feature_set": "pypro3_v1",
            "metric": scoring,
            "score": best_metric,
            "n_trials": n_trials,
            "active": True,
            "n_data": len(dataset),
            "n_features": X_train_scaled.shape[1],
            "dataset_versions_used": versiones_finales,
            "random_state": random_state,
            "cv": True if cv_folds > 1 else False,
            "cv_folds": cv_folds,
            "target_transform": "-log10(Ki / 1e6)",
            "scaler": type(final_model.scaler).__name__ if final_model.scaler else None,
            "test_size_params": test_size,
            "train_size": len(X_train_scaled),
            "test_size": len(X_test_scaled),
            "saved_at": datetime.utcnow().isoformat(),
            "selected_pair_ids": selected_pairs,
            "features": final_model.feature_names
        }
        # append_task_message(task_id, f"Total Time: {time_total}")

        final_model.save(
            base_path=model_dir,
            metadata=feature_metadata
        )

        update_task(task_id, end=f"📦🗂️🗂️📦 Modelo Guardado con nombre {version_name}📦🗂️🗂️📦")
        append_task_message(task_id, f"\t📦🗂️🗂️🗂️🗂️📦 Modelo Guardado con nombre {version_name}📦🗂️🗂️🗂️🗂️📦")
        update_task(task_id, status="done", result=result, progress=100)

    except Exception as e:
        fail_task(task_id, str(e))
        raise

    finally:
        db.close()


def ratio_string(value: float) -> str:
    """
    Convierte un float entre 0 y 1 en un string tipo '80x20'.
    
    Ej:
    0.2  -> '80x20'
    0.3  -> '70x30'
    0.25 -> '75x25'
    """
    if not 0 <= value <= 1:
        raise ValueError("El valor debe estar entre 0 y 1")

    part2 = round(value * 100)
    part1 = 100 - part2

    porcent_1 = f"{part1}%"
    porcent_2 = f"{part2}%"

    return porcent_1, porcent_2



def seconds_to_hms_clean(seconds):
    seconds = int(seconds)

    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60

    parts = []
    if h > 0:
        parts.append(f"{h}h")
    if m > 0 or h > 0:
        parts.append(f"{m}m")
    parts.append(f"{s}s")

    return " ".join(parts)




def build_param_space(form, model_type: str):
    if model_type == "xgb":
        return {
            "n_estimators": (
                int(form["xgb_n_estimators_min"]),
                int(form["xgb_n_estimators_max"]),
                int(form["xgb_n_estimators_cuant"]),
            ),
            "learning_rate": (
                float(form["xgb_lr_min"]),
                float(form["xgb_lr_max"]),
            ),
            "max_depth": (
                int(form["xgb_max_depth_min"]),
                int(form["xgb_max_depth_max"]),
                int(form["xgb_max_depth_cuant"]),
            ),
            "min_child_weight": (
                int(form["xgb_weight_min"]),
                int(form["xgb_weight_max"]),
                int(form["xgb_weight_cuant"]),
            ),
            "gamma": (
                float(form["xgb_gamma_min"]),
                float(form["xgb_gamma_max"]),
            ),
            "subsample": (
                float(form["xgb_subsample_min"]),
                float(form["xgb_subsample_max"]),
            ),
            "colsample_bytree": (
                float(form["xgb_colsample_min"]),
                float(form["xgb_colsample_max"]),
            ),
            "reg_alpha": (
                float(form["xgb_r_alpha_min"]),
                float(form["xgb_r_alpha_max"]),
            ),
            "reg_lambda": (
                float(form["xgb_r_lambda_min"]),
                float(form["xgb_r_lambda_max"]),
            ),
        }

    if model_type == "lgbm":
        return {
            "n_estimators": (
                int(form["lgbm_n_estimators_min"]),
                int(form["lgbm_n_estimators_max"]),
                int(form["lgbm_n_estimators_cuant"]),
            ),
            "learning_rate": (
                float(form["lgbm_lr_min"]),
                float(form["lgbm_lr_max"]),
            ),
            "max_depth": (
                int(form["lgbm_depth_min"]),
                int(form["lgbm_depth_max"]),
                int(form["lgbm_depth_cuant"]),
            ),
            "num_leaves": (
                int(form["lgbm_leaves_min"]),
                int(form["lgbm_leaves_max"]),
                int(form["lgbm_leaves_cuant"]),
            ),
            "subsample": (
                float(form["lgbm_subsample_min"]),
                float(form["lgbm_subsample_max"]),
            ),
            "colsample_bytree": (
                float(form["lgbm_colsample_min"]),
                float(form["lgbm_colsample_max"]),
            ),
            "min_child_samples": (
                int(form["lgbm_child_min"]),
                int(form["lgbm_child_max"]),
                int(form["lgbm_child_cuant"]),
            ),
            "min_child_weight": (
                int(form["lgbm_weight_min"]),
                int(form["lgbm_weight_max"]),
                int(form["lgbm_weight_cuant"]),
            ),
            "reg_alpha": (
                float(form["lgbm_r_alpha_min"]),
                float(form["lgbm_r_alpha_max"]),
            ),
            "reg_lambda": (
                float(form["lgbm_r_lambda_min"]),
                float(form["lgbm_r_lambda_max"]),
            ),
        }

    raise ValueError("Modelo no soportado")


def to_optuna_param_space(raw_space: dict):
    """
    Convierte rangos simples a lambdas Optuna (SIN BUG de binding)
    """
    space = {}

    for name, values in raw_space.items():

        if len(values) == 3:
            low, high, step = values
            space[name] = (
                lambda t, n=name, l=low, h=high, s=step:
                t.suggest_int(n, l, h, step=s)
            )

        elif len(values) == 2:
            low, high = values
            space[name] = (
                lambda t, n=name, l=low, h=high:
                t.suggest_float(n, l, h)
            )

        else:
            raise ValueError(f"Formato inválido para {name}: {values}")

    return space


