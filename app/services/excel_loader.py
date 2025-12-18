
import pandas as pd

REQUIRED_COLUMNS = {
    "protein",
    "voc",
    "ki"
}

def load_excel(file_path: str) -> pd.DataFrame:
    df = pd.read_excel(file_path)

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Faltan columnas requeridas: {missing}")

    df = df.dropna(subset=["protein", "voc", "ki"])
    return df
