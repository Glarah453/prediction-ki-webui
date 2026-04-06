from app.core.task_cache import (
    create_task_list,
    get_task,
    append_task_message,
    update_task,
    fail_task,
    # TASK_LOGS,
    TASK_CANCEL_FLAGS
)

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
    "smile",
    "sequence",
    # "AA Sequence W/O signal peptide",
    "affinity"
}



def load_excel(file_path: str, task_id: str) -> pd.DataFrame:
    
    append_task_message(task_id, "\t⚒️📥📥 Cargando Excel con nuevos datos..... ⚒️")
    df = pd.read_excel(file_path)

    # normalizar nombres
    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    df = normalize_columns(df, task_id)
    # missing = REQUIRED_COLUMNS - set(df.columns)
    # if missing:
    #     update_task(
    #         task_id, 
    #         alert=f"⛔⛔⛔ Faltan columnas en el dataset: {missing}.... ⛔⛔⛔",
    #         progress=100
    #     )
        # raise ValueError(f"Columnas faltantes: {missing}")

    return df


def normalize_columns(df, task_id: str):
    append_task_message(task_id, "⚒️📥📥 Normalizando los nombres de las columnas del Excel.... ⚒️")
    rename_map = {
        "Compound name": "compound_name",
        "compound name": "compound_name",
        "Compound": "compound_name",
        "Protein name": "protein_name",
        "protein name": "protein_name",
        "Protein": "protein_name",
        "protein": "protein_name",
        "smiles": "smile",      # 🔑 CLAVE
        "Smile": "smile",      # 🔑 CLAVE
        "Smiles": "smile",
        "SMILES": "smile",
        "AA Sequence W/O signal peptide": "sequence",
        "Sequence": "sequence",
        "AA Sequence": "sequence",
        "AA sequence": "sequence",
        "aa sequence": "sequence",
        "SEQUENCE": "sequence",
        "Binding_Affinity": "affinity",
        "Affinity Ki (uM)": "affinity",
        "Affinity Ki (um)": "affinity",
        "affinity Ki (uM)": "affinity",
        "Affinity ki (uM)": "affinity",
        "affinity ki (um)": "affinity",
        "Affinity": "affinity",
        "Affinity (Ki)": "affinity",
        "Affinity (Ki uM)": "affinity",
        "Affinity (Ki_uM)": "affinity",
        "Affinity (KiuM)": "affinity",
        # "NPN": "npn",
        # "NPN (Opcional)": "npn",
        # "NPN (opcional)": "npn",
        # "npn (opcional)": "npn",
        # "Npn": "npn",
        # "NPn": "npn",
        # "KD (Opcional)": "kd",
        # "Kd (Opcional)": "kd",
        # "kd (opcional)": "kd",
        # "KD": "kd",
        # "Kd": "kd",
        "IC50 (uM) (Opcional)": "ic50",
        "ic50 (um) (opcional)": "ic50",
        "IC50 (um) (Opcional)": "ic50",
        "IC50 (uM) (opcional)": "ic50",
        "ic50 (uM) (Opcional)": "ic50",
        "Ic50": "ic50",
        "Ic50": "ic50",
        "Ic 50": "ic50",
        "ic 50": "ic50",
        "IC_50": "ic50",
        "Ic_50": "ic50",
        "ic_50": "ic50",
        "IC50": "ic50"
    }

    df = df.rename(columns=rename_map)

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        update_task(
            task_id, 
            alert=f"⛔⛔⛔ Faltan columnas en el dataset: {missing}.... ⛔⛔⛔",
            progress=100
        )
        # raise ValueError(f"Faltan columnas obligatorias: {missing}")

    return df
