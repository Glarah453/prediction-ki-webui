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
    "specie_name",
    "smile",
    "sequence",
    # "AA Sequence W/O signal peptide",
    "affinity"
}



def load_excel(file_path: str, task_id: str) -> pd.DataFrame:
    append_task_message(task_id, "\t⚒️📥 Initiating structural validation of the Excel file...")
    
    df = pd.read_excel(file_path)
    df.columns = df.columns.str.strip()

    # Normalización de nombres de columnas (tu función previa)
    df = normalize_columns(df, task_id)

    # Limpieza de decimales (asegura que affinity sea numérico antes de validar)
    for col in ['affinity', 'ic50']:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col].astype(str).str.replace(',', '.'), errors='coerce')

    # Validación e Inteligencia de Datos
    # Si esta función lanza ValueError, load_excel se detiene aquí.
    df = validate_and_clean_dataset(df, task_id)

    return df


def normalize_columns(df, task_id: str):
    append_task_message(task_id, "⚒️📥📥 Normalizing Excel column names.... ⚒️")
    
    # print(df)

    # 1. Aplicamos el mapeo (Asegúrate de haber quitado el .replace(" ", "_") previo)
    rename_map = {
        "Compound Name": "compound_name",
        "Compound name": "compound_name",
        "compound name": "compound_name",
        "Compound": "compound_name",
        "Protein Name": "protein_name",
        "Protein name": "protein_name",
        "protein name": "protein_name",
        "Protein": "protein_name",
        "protein": "protein_name",
        "Specie Name": "specie_name",
        "Specie name": "specie_name",
        "specie name": "specie_name",
        "Species Name": "specie_name",
        "Species name": "specie_name",
        "species name": "specie_name",
        "Specie": "specie_name",
        "specie": "specie_name",
        "Species": "specie_name",
        "species": "specie_name",
        "Especie": "specie_name",
        "especie": "specie_name",
        "especies": "specie_name",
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
        "affinity_(ki)": "affinity",
        "Affinity (Ki uM)": "affinity",
        "Affinity (Ki_uM)": "affinity",
        "Affinity (ki)": "affinity",
        "Affinity (KiuM)": "affinity",
        "Affinity (ki uM)": "affinity",
        "Affinity (ki um)": "affinity",
        "Ki uM": "affinity",
        "Ki": "affinity",
        "ki uM": "affinity",
        "Affinity": "affinity",
        "affinity": "affinity",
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
        "IC50": "ic50",
        "ic50": "ic50"
    }

    df = df.rename(columns=rename_map)

    # print(df)

    # 2. Identificar qué columnas faltan
    current_columns = set(df.columns)
    missing = REQUIRED_COLUMNS - current_columns

    if missing:
        # Creamos un mensaje detallado
        missing_str = ", ".join(missing)
        error_msg = f"❌ Formatting error: The required column was not found: [{missing_str}]"
        
        # Enviamos un mensaje al log visual
        append_task_message(task_id, error_msg)
        append_task_message(task_id, "💡 Suggestion: Check that the name in your Excel file is similar to those in the example table above the form.")

        # Actualizamos el estado de la tarea para mostrar la alerta roja
        update_task(
            task_id, 
            alert=f"⛔ The column {missing_str} is missing. Please correct the file and try again.",
            status="error", # Esto detiene el proceso
            progress=100
        )
        
        # Lanzamos excepción para detener la ingesta en el background_task
        raise ValueError(f"Missing columns: {missing}")

    append_task_message(task_id, "✅ All required columns were correctly identified.")
    return df

    # missing = REQUIRED_COLUMNS - set(df.columns)
    # if missing:
    #     update_task(
    #         task_id, 
    #         alert=f"⛔⛔⛔ Faltan columnas en el dataset: {missing}.... ⛔⛔⛔",
    #         progress=100
    #     )
    #     # raise ValueError(f"Faltan columnas obligatorias: {missing}")
    #
    # return df


def validate_and_clean_dataset(df, task_id: str):
    errors_found = []
    
    # 1. Inteligencia de Columnas Duplicadas
    base_cols = ['compound_name', 'protein_name', 'specie_name', 'smile', 'sequence', 'affinity']
    for base in base_cols:
        similar_cols = [c for c in df.columns if c == base or c.startswith(f"{base}.")]
        if len(similar_cols) > 1:
            best_col = df[similar_cols].notna().sum().idxmax()
            df[base] = df[best_col]
            df.drop(columns=[c for c in similar_cols if c != base], inplace=True)

    # 2. Validación de Filas (Escaneo Total)
    seen_vocs = set()
    seen_proteins = set()
    seen_species = set()

    for i, row in df.iterrows():
        linea = i + 2  # Excel base 1 + cabecera
        
        # Extraer valores básicos
        c_name = str(row.get('compound_name', '')).strip()
        p_name = str(row.get('protein_name', '')).strip()
        s_name = str(row.get('specie_name', '')).strip()
        aff = row.get('affinity')
        smile = str(row.get('smile', '')).strip()
        seq = str(row.get('sequence', '')).strip()

        # Check A: Datos Críticos faltantes
        faltantes = []
        if not c_name or c_name.lower() == 'nan': faltantes.append("Compoud Name")
        if not p_name or p_name.lower() == 'nan': faltantes.append("Protein Name")
        if not s_name or s_name.lower() == 'nan': faltantes.append("Specie Name")
        if pd.isna(aff): faltantes.append("Affinity")
        
        if faltantes:
            errors_found.append(f"📍 Row {linea}: Required data is missing ({', '.join(faltantes)})")

        # Check B: Química necesaria (SMILES/SEQUENCE)
        # Si el compuesto es nuevo para este archivo, DEBE traer SMILES
        if c_name and c_name not in seen_vocs:
            if not smile or smile.lower() == 'nan':
                errors_found.append(f"🧪 Row {linea}: The compound '{c_name}' is new and has no SMILES.")
            else:
                seen_vocs.add(c_name)

        # Si la proteína es nueva para este archivo, DEBE traer SEQUENCE
        if p_name and p_name not in seen_proteins:
            if not seq or seq.lower() == 'nan':
                errors_found.append(f"🧬 Row {linea}: The protein '{p_name}' is new and has no SEQUENCE.")
            else:
                seen_proteins.add(p_name)

        # if s_name and s_name not in seen_species:
        #     if not seq or seq.lower() == 'nan':
        #         errors_found.append(f"🧬 Row {linea}: The protein '{p_name}' is new and has no SEQUENCE.")
        #     else:
        #         seen_species.add(p_name)

    # 3. Reporte Final y Bloqueo
    if errors_found:
        append_task_message(task_id, "⚠️ Integrity errors were found in the file:")
        for err in errors_found[:10]: # Mostramos los primeros 10 para no saturar el log
            append_task_message(task_id, f"   {err}")
        
        if len(errors_found) > 10:
            append_task_message(task_id, f"   ... and {len(errors_found)-10} more errors.")

        error_final = "⛔ Intake cancelled: The Excel file contains incomplete or inconsistent data."
        update_task(task_id, status="error", alert=error_final)
        raise ValueError(error_final)

    append_task_message(task_id, "✅ Row integrity successfully verified.")
    return df
