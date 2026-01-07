
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler


def remove_zero_columns(df: pd.DataFrame) -> pd.DataFrame:
    return df.loc[:, (df != 0).any(axis=0)]


def transform_affinity(y: pd.Series) -> np.ndarray:
    return np.array([-np.log10(ki / 1e9) for ki in y])


def preprocess_dataset(df: pd.DataFrame, test_size=0.2, random_state=42):
    X = df.drop(columns=["affinity"])
    y = df["affinity"]

    # Eliminar columnas con ceros totales
    X = remove_zero_columns(X)

    # Split 80/20
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state
    )

    # Escalado SOLO con train
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # Transformación de afinidad
    y_train_trans = transform_affinity(y_train)
    y_test_trans = transform_affinity(y_test)

    return {
        "X_train": X_train_scaled,
        "X_test": X_test_scaled,
        "y_train": y_train_trans,
        "y_test": y_test_trans,
        "feature_names": X.columns.tolist(),
        "scaler": scaler
    }
