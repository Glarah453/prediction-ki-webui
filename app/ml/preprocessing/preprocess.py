
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import unicodedata
import re



def align_features(X: pd.DataFrame, expected_features) -> pd.DataFrame:
    # expected_features = feature_config["features"]

    # 1️⃣ Agregar columnas faltantes
    for col in expected_features:
        if col not in X.columns:
            X[col] = 0.0   # o np.nan si luego imputas

    # 2️⃣ Botar columnas extra
    X = X[expected_features]

    return X

def remove_zero_columns(df: pd.DataFrame, expected_features) -> pd.DataFrame:
    # return df.loc[:, (df != 0).any(axis=0)]
    return df.reindex(columns=expected_features, fill_value=0)


def transform_affinity_nM(y: pd.Series) -> np.ndarray:
    return np.array([-np.log10(ki / 1e9) for ki in y])


def transform_affinity_uM(y: pd.Series) -> np.ndarray:
    return np.array([-np.log10(ki / 1e6) for ki in y])


def normalize_columns_affinity(df: pd.DataFrame) -> pd.DataFrame:
    rename_map = {
        "Binding_Affinity": "affinity",
        "Affinity": "affinity",
        "afinidad": "affinity"
    }

    df = df.rename(columns=rename_map)
    
    return df




def normalize_chemical_name(text: str) -> str:
    if text is None:
        return None

    # Normalización Unicode para aplanar caracteres raros
    text = unicodedata.normalize("NFKC", text)

    # Reemplazar solo guiones no estándar por guion normal
    text = re.sub(r"[‐‐‒–—―]", "-", text)

    # Eliminar caracteres invisibles o de control
    text = re.sub(r"[\u200b\u200c\u200d\uFEFF]", "", text)

    # Mantener las letras griegas y otros caracteres especiales sin cambios adicionales

    return text.strip()


def preprocess_dataset(
        df: pd.DataFrame, 
        scaler, 
        expected_features, 
        # n_data: int, 
        test_size=0.2, 
        random_state=42,
        model_name=None
):
    
    # print("antes del normalized:", df.columns)
    # df = df.iloc[:n_data, :]
    df = normalize_columns_affinity(df)

    # print(df)
    # print(df.info())

    # print("despues del normalized:", df.columns)
    df['affinity'] = df['affinity'].astype(float)

    X = df.drop(columns=["affinity"])
    # X = df[expected_features]
    y = df["affinity"]

    X = X.apply(pd.to_numeric, errors='coerce')
    # Eliminar columnas con ceros totales
    # X = align_features(X, expected_features)
    X = remove_zero_columns(X, expected_features)
    # X =  df.reindex(columns=self.expected_features, fill_value=0)
    # print("\nshape de X, y:", X.shape, y.shape)

    # Split 80/20
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state
    )

    if model_name == "xgb_v0":
        # Escalado SOLO con train
        scaler_new = StandardScaler()
        X_train_scaled = scaler_new.fit_transform(X_train)
        # X_train_scaled = scaler.transform(X_train)
        X_test_scaled = scaler_new.transform(X_test)
        # X_test_scaled = scaler.transform(X_test)
    else:
        # Escalado SOLO con train
        # scaler_new = StandardScaler()
        # X_train_scaled = scaler_new.fit_transform(X_train)
        X_train_scaled = scaler.transform(X_train)
        # X_test_scaled = scaler_new.transform(X_test)
        X_test_scaled = scaler.transform(X_test)



    # scaler_train = StandardScaler()
    # X_train_scaled = scaler_train.fit_transform(X_train)
    # scaler_test = StandardScaler()
    # X_test_scaled = scaler_test.fit_transform(X_test)

    # Transformación de afinidad
    y_train_trans = transform_affinity_uM(y_train)
    y_test_trans = transform_affinity_uM(y_test)

    # return {
    #     "X_train": X_train_scaled,
    #     "X_test": X_test_scaled,
    #     "y_train": y_train_trans,
    #     "y_test": y_test_trans,
    #     "feature_names": X.columns.tolist(),
    #     "scaler": scaler
    # }

    return  X_train_scaled, X_test_scaled, y_train_trans, y_test_trans
    

def preprocess_dataset_train(
        df: pd.DataFrame, 
        # n_data: int, 
        test_size=0.2, 
        random_state=42
):
    
    # print("antes del normalized:", df.columns)
    # df = df.iloc[:n_data, :]
    df = normalize_columns_affinity(df)

    # print(df)
    # print(df.info())

    # print("despues del normalized:", df.columns)

    # X = df.drop(columns=["Unnamed: 0", "voc_id","protein_id","affinity"])
    X = df.drop(columns=["affinity"])
    # X = df[expected_features]
    y = df["affinity"]

    # X = X.replace(r'^\s*$', np.nan, regex=True)
    X = X.apply(pd.to_numeric, errors='coerce')
    X = X.fillna(0)
    # Eliminar columnas con ceros totales
    # X = remove_zero_columns(X, expected_features)
    X = X.loc[:, (X != 0).any(axis=0)]
    expected_features = X.columns.tolist()
    # X =  df.reindex(columns=self.expected_features, fill_value=0)

    # print("\nshape de X, y:", X.shape, y.shape)

    # Split 80/20
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state
    )


    # Escalado SOLO con train
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)


    # scaler_train = StandardScaler()
    # X_train_scaled = scaler_train.fit_transform(X_train)
    # scaler_test = StandardScaler()
    # X_test_scaled = scaler_test.fit_transform(X_test)

    # Transformación de afinidad
    y_train_trans = transform_affinity_uM(y_train)
    y_test_trans = transform_affinity_uM(y_test)

    return  X_train_scaled, X_test_scaled, y_train_trans, y_test_trans, scaler, expected_features
