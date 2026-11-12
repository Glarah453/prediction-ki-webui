
# app/ml/evaluation/evaluate_model.py

from app.ml.preprocessing.preprocess import preprocess_dataset
# from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split
import pandas as pd
import numpy as np

def evaluate_model(model, scaler, feature_config, dataset: pd.DataFrame, model_name: str):
    """
    model_bundle viene del registry.get()
    """

    # 1️⃣ Preprocess según dataset + feature_set
    # X, y = preprocess_dataset(
    #     dataset_name=model_bundle["dataset"],
    #     feature_set=model_bundle["feature_set"],
    #     target=model_bundle["target"]
    # )

    # 1. separar nombres ANTES de que el dataset entre al preprocess
    names = dataset[["protein_name", "voc_name"]].reset_index(drop=True)
    dataset = dataset.drop(columns=["protein_name", "voc_name"])

    X_train_scaled, X_test_scaled, y_train_trans, y_test_trans = preprocess_dataset(
        df=dataset,
        scaler=scaler,
        # n_data=feature_config["n_data"],
        expected_features=feature_config["features"],
        random_state=feature_config["random_state"],
        test_size=feature_config["test_size_params"],
        model_name=model_name
        # scaler=model_bundle["scaler"],
        # feature_set=model_bundle["feature_set"],
        # target=model_bundle["target"]
    )


    print("\nshape X_train_scaled, X_test_scaled, y_train_trans, y_test_trans: \n",
          X_train_scaled.shape, X_test_scaled.shape, y_train_trans.shape, y_test_trans.shape
          )
    # # 2️⃣ Split (MISMO split para cada modelo internamente)
    # X_train, X_test, y_train, y_test = train_test_split(
    #     X, y, test_size=0.2, random_state=42
    # )

    # 3️⃣ Normalización con SU scaler
    # scaler = model_bundle["scaler"]
    # X_test_scaled = scaler.transform(X_test)

    # 4️⃣ Predicción
    # model = model_bundle["model"]

    # assert X_test_scaled.shape[1] == model.n_features_in_


    y_pred = model.predict(X_test_scaled)

    # 5️⃣ Métricas
    return {
        # "rmse": mean_squared_error(y_test_trans, y_pred, squared=False),
        "rmse": root_mean_squared_error(y_test_trans, y_pred),
        "mae": mean_absolute_error(y_test_trans, y_pred),
        "r2": r2_score(y_test_trans, y_pred),
        "y_true": np.asarray(y_test_trans, dtype=float).tolist(),
        "y_pred": np.asarray(y_pred, dtype=float).tolist()
        # "y_true": y_test_trans,
        # "y_pred": y_pred
    }
