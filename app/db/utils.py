import pandas as pd


# REQUIRED_COLUMNS = {
#     "Compound name",
#     "protein_name",
#     "Smiles",
#     "AA Sequence W/O signal peptide",
#     "affinity"
# }

REQUIRED_COLUMNS = {
    "compound_name",
    "protein_name",
    "smiles",
    "sequence",
    # "AA Sequence W/O signal peptide",
    "affinity"
}



def load_excel(file_path: str) -> pd.DataFrame:
    df = pd.read_excel(file_path)

    # normalizar nombres
    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Columnas faltantes: {missing}")

    return df


def normalize_columns(df):
    rename_map = {
        "Compound name": "compound_name",
        "protein_name": "protein_name",
        "smiles": "smile",      # 🔑 CLAVE
        "Smiles": "smile",
        "SMILES": "smile",
        "AA Sequence W/O signal peptide": "sequence",
        "Sequence": "sequence",
        "Binding_Affinity": "affinity",
        "Affinity": "affinity",
        "NPN": "npn",
        "Npn": "npn",
        "KD": "kd",
        "Kd": "kd"
    }

    df = df.rename(columns=rename_map)

    required = {
        "compound_name",
        "protein_name",
        "smile",
        "sequence",
        "affinity"
    }

    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Faltan columnas obligatorias: {missing}")

    return df
