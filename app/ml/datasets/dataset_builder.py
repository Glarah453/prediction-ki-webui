
import pandas as pd
import numpy as np
from sqlalchemy import func, desc, select, cast, Integer
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.db.models import (
    TrainingPair,
    Protein,
    VOC,
    SminaTrainingPair,
    VOCFeatures,
    VOCFeaturesMordred,
    ProteinFeatures
)


# ===============================
# CONFIG
# ===============================
SMINA_FEATURE_SET = "smina_v1"
VOC_FEATURE_SET = "padelpy_v1"
VOC_FEATURE_MORDRED_SET = "mordred_v1"
PROTEIN_FEATURE_SET = "pypro3_v1"



def build_raw_dataset_evaluation(
    db: Session, 
    versions_list: list, 
    n_data=None, 
    selected_pair_ids: list[int] | None = None,
    include_names=True
) -> pd.DataFrame:
    """
    Construye el dataset filtrando por una lista específica de versiones.
    Si una interacción existe en varias de esas versiones, elige la más alta.
    """

    db: Session = SessionLocal()
    # -----------------------------
    # 1️⃣ Training pairs (Filtrado por lista y limpieza)
    # -----------------------------
    # Convertimos 'v1' -> 1 para ordenamiento numérico correcto
    # 1️⃣ Identificar la versión más reciente por interacción
    version_num = cast(func.substring(TrainingPair.version_set, 2), Integer)

    subq = (
        select(
            TrainingPair.id,  # IMPORTANTE: Traemos el ID para ordenar al final
            TrainingPair.voc_id,
            TrainingPair.protein_id,
            TrainingPair.affinity,
            TrainingPair.version_set,
            func.row_number().over(
                partition_by=[TrainingPair.protein_id, TrainingPair.voc_id],
                order_by=desc(version_num)
            ).label("rn")
        )
        .filter(TrainingPair.version_set.in_(versions_list))
        .subquery()
    )

    # 2️⃣ Seleccionamos los registros únicos (rn=1) y REORDENAMOS por ID
    # query = select(
    #     subq.c.voc_id, 
    #     subq.c.protein_id, 
    #     subq.c.affinity,
    #     subq.c.version_set
    # ).where(subq.c.rn == 1).order_by(subq.c.id) # <--- AQUÍ se recupera el orden original
    #

    # query = select(
    #     subq.c.voc_id,
    #     subq.c.protein_id,
    #     subq.c.affinity,
    #     subq.c.version_set
    # ).where(subq.c.rn == 1)


    query = (
        select(
            subq.c.voc_id,
            subq.c.protein_id,
            subq.c.affinity,
            subq.c.version_set,
            VOC.name.label("voc_name"),
            Protein.name.label("protein_name"),
        )
        .join(VOC, VOC.id == subq.c.voc_id)
        .join(Protein, Protein.id == subq.c.protein_id)
        .where(subq.c.rn == 1)
    )


    if selected_pair_ids:
        query = query.where(subq.c.id.in_(selected_pair_ids))

    query = query.order_by(subq.c.id)


    pairs = db.execute(query).all()

    if not pairs:
        return pd.DataFrame()

    # df_pairs = pd.DataFrame(
    #     pairs,
    #     columns=["voc_id", "protein_id", "affinity", "version_set"]
    # )
    df_pairs = pd.DataFrame(
        pairs,
        columns=["voc_id", "protein_id", "affinity", "version_set", "voc_name", "protein_name"]
    )

    # -----------------------------
    # 2️⃣ VOC features (Carga de descriptores químicos)
    # -----------------------------
    # voc_feats = db.query(VOCFeatures.voc_id, VOCFeatures.features).filter(
    #     VOCFeatures.feature_set == VOC_FEATURE_SET
    # ).all()

    voc_feats = db.query(VOCFeatures.voc_id, VOCFeatures.features).all()

    df_voc = pd.DataFrame(voc_feats, columns=["voc_id", "features"])
    df_voc = pd.concat([
        df_voc.drop(columns="features"),
        df_voc["features"].apply(pd.Series)
    ], axis=1)

    df_voc = df_voc.apply(pd.to_numeric, errors='coerce')
    # -----------------------------
    # 3️⃣ Protein features (Carga de descriptores de proteína)
    # -----------------------------
    # prot_feats = db.query(ProteinFeatures.protein_id, ProteinFeatures.features).filter(
    #     ProteinFeatures.feature_set == PROTEIN_FEATURE_SET
    # ).all()

    prot_feats = db.query(ProteinFeatures.protein_id, ProteinFeatures.features).all()

    df_prot = pd.DataFrame(prot_feats, columns=["protein_id", "features"])
    df_prot = pd.concat([
        df_prot.drop(columns="features"),
        df_prot["features"].apply(pd.Series)
    ], axis=1)

    df_prot = df_prot.apply(pd.to_numeric, errors='coerce')
    # -----------------------------
    # 4️⃣ Merge final
    # -----------------------------
    df = (
        df_pairs
        .merge(df_voc, on="voc_id", how="inner")
        .merge(df_prot, on="protein_id", how="inner")
    )

    # -----------------------------
    # 5️⃣ Limpieza de columnas técnicas
    # -----------------------------
    # Eliminamos IDs y columnas basura, pero mantenemos version_set 
    # por si quieres verificar el conteo final por versión antes del entrenamiento.
    cols_to_drop = ["voc_id", "protein_id"]

    if not include_names:
        cols_to_drop += ["voc_name", "protein_name"]

    if "Unnamed: 0" in df.columns:
        cols_to_drop.append("Unnamed: 0")
    
    df = df.drop(columns=cols_to_drop)

    if n_data is not None:
        df = df.iloc[:n_data, :]

    return df


# ===============================
# LOAD RAW DATASET
# ===============================
def build_raw_dataset_train(
    db: Session,
    n_data=None,
    selected_pair_ids: list[int] | None = None
) -> pd.DataFrame:
    """
    Dataset:
    [VOC descriptors | Protein descriptors | affinity]
    """

    # db: Session = SessionLocal()
    # -----------------------------
    # 1️⃣ Training pairs
    # -----------------------------
    version_num = cast(func.substring(TrainingPair.version_set, 2), Integer)

    subq = (
        select(
            TrainingPair.id,  # IMPORTANTE: Traemos el ID para ordenar al final
            TrainingPair.voc_id,
            TrainingPair.protein_id,
            TrainingPair.affinity,
            TrainingPair.version_set,
            func.row_number().over(
                partition_by=[TrainingPair.protein_id, TrainingPair.voc_id],
                order_by=desc(version_num)
            ).label("rn")
        ).subquery()
    )

    # # Solo nos quedamos con la versión más reciente (rn=1)
    # query = select(
    #     subq.c.voc_id, 
    #     subq.c.protein_id, 
    #     subq.c.affinity,
    #     subq.c.version_set # La mantenemos para saber qué versiones usamos
    # ).where(subq.c.rn == 1).order_by(subq.c.id) # <--- AQUÍ se recupera el orden original

    # ← SOLO ESTO CAMBIA
    query = select(
        subq.c.voc_id,
        subq.c.protein_id,
        subq.c.affinity,
        subq.c.version_set
    ).where(subq.c.rn == 1)


    if selected_pair_ids:
        query = query.where(subq.c.id.in_(selected_pair_ids))

    query = query.order_by(subq.c.id)
    # ← HASTA ACÁ


    pairs = db.execute(query).all()

    # pairs = db.query(
    #     TrainingPair.voc_id,
    #     TrainingPair.protein_id,
    #     TrainingPair.affinity
    # ).order_by(TrainingPair.id).all()
    #


    if not pairs:
        return pd.DataFrame()

    df_pairs = pd.DataFrame(
        pairs,
        columns=["voc_id", "protein_id", "affinity", "version_set"]
    )

    # -----------------------------
    # 2️⃣ VOC features
    # -----------------------------
    # voc_feats = db.query(
    #     VOCFeatures.voc_id,
    #     VOCFeatures.features
    # ).filter(
    #     VOCFeatures.feature_set == VOC_FEATURE_SET
    # ).all()
    voc_feats = db.query(
        VOCFeatures.voc_id,
        VOCFeatures.features
    ).all()

    df_voc = pd.DataFrame(voc_feats, columns=["voc_id", "features"])
    df_voc = pd.concat(
        [df_voc.drop(columns="features"),
         df_voc["features"].apply(pd.Series)],
        axis=1
    )
    df_voc = df_voc.apply(pd.to_numeric, errors='coerce')

    # -----------------------------
    # 3️⃣ Protein features
    # -----------------------------
    # prot_feats = db.query(
    #     ProteinFeatures.protein_id,
    #     ProteinFeatures.features
    # ).filter(
    #     ProteinFeatures.feature_set == PROTEIN_FEATURE_SET
    # ).all()

    prot_feats = db.query(
        ProteinFeatures.protein_id,
        ProteinFeatures.features
    ).all()

    df_prot = pd.DataFrame(prot_feats, columns=["protein_id", "features"])
    df_prot = pd.concat(
        [df_prot.drop(columns="features"),
         df_prot["features"].apply(pd.Series)],
        axis=1
    )
    df_prot = df_prot.apply(pd.to_numeric, errors='coerce')

    # -----------------------------
    # 4️⃣ Merge final
    # -----------------------------
    df = (
        df_pairs
        .merge(df_voc, on="voc_id", how="inner")
        .merge(df_prot, on="protein_id", how="inner")
    )


    # print("df_pairs:", len(df_pairs))
    # print("df_voc:", len(df_voc))
    # print("df_prot:", len(df_prot))
    #
    #
    # print("pairs únicos voc:", df_pairs["voc_id"].nunique())
    # print("voc con features:", df_voc["voc_id"].nunique())
    #
    # print("pairs únicos protein:", df_pairs["protein_id"].nunique())
    # print("protein con features:", df_prot["protein_id"].nunique())
    #
    #
    # missing_voc = set(df_pairs["voc_id"]) - set(df_voc["voc_id"])
    # missing_prot = set(df_pairs["protein_id"]) - set(df_prot["protein_id"])
    #
    # print("VOC faltantes:", missing_voc)
    # print("Proteínas faltantes:", missing_prot)



    # cols_to_drop = ["voc_id", "protein_id", "Unnamed: 0_x", "Unnamed: 0_y"]
    cols_to_drop = ["voc_id", "protein_id"]
    if "Unnamed: 0" in df.columns:
        cols_to_drop.append("Unnamed: 0")
    
    df = df.drop(columns=cols_to_drop)

    if n_data is not None:
        df = df.iloc[:n_data, :]

    return df



def build_raw_dataset_smina_evaluation(
    db: Session,
    versions_list: list,
    n_data=None,
    selected_pair_ids: list[int] | None = None,
    include_names=True
) -> pd.DataFrame:
    """
    Construye el dataset Smina filtrando por versiones y preservando el orden.
    [features Smina | features VOC Mordred | features Protein | affinity]
    """

    db: Session = SessionLocal()
    # -----------------------------
    # 1️⃣ Smina Training pairs (Filtrado y Deduplicado)
    # -----------------------------
    version_num = cast(func.substring(TrainingPair.version_set, 2), Integer)

    # Subconsulta para obtener la versión más reciente por interacción
    subq_pairs = (
        select(
            TrainingPair.id,
            TrainingPair.voc_id,
            TrainingPair.protein_id,
            TrainingPair.affinity,
            TrainingPair.version_set,
            func.row_number().over(
                partition_by=[TrainingPair.protein_id, TrainingPair.voc_id],
                order_by=desc(version_num)
            ).label("rn")
        )
        .filter(TrainingPair.version_set.in_(versions_list))
        .subquery()
    )

    # Consulta final uniendo con SminaTrainingPair para traer los features
    # query = (
    #     select(
    #         subq_pairs.c.id,
    #         subq_pairs.c.voc_id,
    #         subq_pairs.c.protein_id,
    #         subq_pairs.c.affinity,
    #         SminaTrainingPair.features,
    #         subq_pairs.c.version_set
    #     )
    #     .join(SminaTrainingPair, SminaTrainingPair.training_pair_id == subq_pairs.c.id)
    #     .where(subq_pairs.c.rn == 1)
    #     # .order_by(subq_pairs.c.id) # Preservamos orden original
    # )

    # ← SOLO ESTO CAMBIA
    # query = select(
    #     subq_pairs.c.id,
    #         subq_pairs.c.voc_id,
    #         subq_pairs.c.protein_id,
    #         subq_pairs.c.affinity,
    #         SminaTrainingPair.features,
    #         subq_pairs.c.version_set
    # ).join(SminaTrainingPair, SminaTrainingPair.training_pair_id == subq_pairs.c.id).where(subq_pairs.c.rn == 1)

    query = (
        select(
            subq_pairs.c.voc_id,
            subq_pairs.c.protein_id,
            subq_pairs.c.affinity,
            SminaTrainingPair.features,
            subq_pairs.c.version_set,
            VOC.name.label("voc_name"),
            Protein.name.label("protein_name"),
        )
        .join(VOC, VOC.id == subq_pairs.c.voc_id)
        .join(Protein, Protein.id == subq_pairs.c.protein_id)
        .join(SminaTrainingPair, SminaTrainingPair.training_pair_id == subq_pairs.c.id)
        .where(subq_pairs.c.rn == 1)
    )


    if selected_pair_ids:
        query = query.where(subq_pairs.c.id.in_(selected_pair_ids))

    # query = query.order_by(subq_pairs.c.id)

    pairs = db.execute(query).all()

    if not pairs:
        return pd.DataFrame()

    # NOTA: Ahora pasamos 6 nombres de columnas porque el SELECT tiene 6 campos
    # df_pairs = pd.DataFrame(
    #     pairs,
    #     columns=["pair_id", "voc_id", "protein_id", "affinity", "features", "version_set"]
    # )

    df_pairs = pd.DataFrame(
        pairs,
        columns=["voc_id", "protein_id", "affinity", "features", "version_set", "voc_name", "protein_name"]
    )

    # Expandir los features de Smina (JSON/Series)
    df_pairs = pd.concat([
        df_pairs.drop(columns="features"),
        df_pairs["features"].apply(pd.Series)
    ], axis=1)

    # -----------------------------
    # 2️⃣ VOC Mordred features
    # -----------------------------
    # voc_feats = db.query(
    #     VOCFeaturesMordred.voc_id,
    #     VOCFeaturesMordred.features
    # ).filter(
    #     VOCFeaturesMordred.feature_set == VOC_FEATURE_MORDRED_SET
    # ).all()


    voc_feats = db.query(
        VOCFeaturesMordred.voc_id,
        VOCFeaturesMordred.features
    ).all()

    df_voc = pd.DataFrame(voc_feats, columns=["voc_id", "features"])
    df_voc = pd.concat([
        df_voc.drop(columns="features"),
        df_voc["features"].apply(pd.Series)
    ], axis=1)

    df_voc = df_voc.apply(pd.to_numeric, errors='coerce')
    # -----------------------------
    # 3️⃣ Protein features
    # -----------------------------
    # prot_feats = db.query(
    #     ProteinFeatures.protein_id,
    #     ProteinFeatures.features
    # ).filter(
    #     ProteinFeatures.feature_set == PROTEIN_FEATURE_SET
    # ).all()

    prot_feats = db.query(
        ProteinFeatures.protein_id,
        ProteinFeatures.features
    ).all()

    df_prot = pd.DataFrame(prot_feats, columns=["protein_id", "features"])
    df_prot = pd.concat([
        df_prot.drop(columns="features"),
        df_prot["features"].apply(pd.Series)
    ], axis=1)

    df_prot = df_prot.apply(pd.to_numeric, errors='coerce')
    # -----------------------------
    # 4️⃣ Merge final
    # -----------------------------
    df = (
        df_pairs
        .merge(df_voc, on="voc_id", how="inner")
        .merge(df_prot, on="protein_id", how="inner")
    )

    # -----------------------------
    # 5️⃣ Limpieza y N_DATA
    # -----------------------------
    # Mantenemos version_set hasta el final por si quieres extraerla para el JSON
    cols_to_drop = ["voc_id", "protein_id"]
    # cols_to_drop = ["pair_id", "voc_id", "protein_id", "Unnamed: 0_x", "Unnamed: 0_y"]


    if "Unnamed: 0" in df.columns:
        cols_to_drop.append("Unnamed: 0")


    if not include_names:
        cols_to_drop += ["voc_name", "protein_name"]
    
    if n_data is not None:
        df = df.iloc[:n_data, :]

    # Eliminamos IDs técnicos para el entrenamiento
    df = df.drop(columns=cols_to_drop)

    return df




def build_raw_dataset_smina_train(
    db: Session,
    n_data=None,
    selected_pair_ids: list[int] | None = None
) -> pd.DataFrame:
    """
    Construye el dataset Smina filtrando por versiones y preservando el orden.
    [features Smina | features VOC Mordred | features Protein | affinity]
    """

    db: Session = SessionLocal()
    # -----------------------------
    # 1️⃣ Smina Training pairs (Filtrado y Deduplicado)
    # -----------------------------
    version_num = cast(func.substring(TrainingPair.version_set, 2), Integer)

    # Subconsulta para obtener la versión más reciente por interacción
    subq_pairs = (
        select(
            TrainingPair.id,
            TrainingPair.voc_id,
            TrainingPair.protein_id,
            TrainingPair.affinity,
            TrainingPair.version_set,
            func.row_number().over(
                partition_by=[TrainingPair.protein_id, TrainingPair.voc_id],
                order_by=desc(version_num)
            ).label("rn")
        )
        # .filter(TrainingPair.version_set.in_(versions_list))
        .subquery()
    )

    # Consulta final uniendo con SminaTrainingPair para traer los features
    # query = (
    #     select(
    #         # SminaTrainingPair.id,
    #         subq_pairs.c.id,
    #         subq_pairs.c.voc_id,
    #         subq_pairs.c.protein_id,
    #         subq_pairs.c.affinity,
    #         SminaTrainingPair.features,
    #         subq_pairs.c.version_set
    #     )
    #     .join(SminaTrainingPair, SminaTrainingPair.training_pair_id == subq_pairs.c.id)
    #     .where(subq_pairs.c.rn == 1)
    #     # .order_by(subq_pairs.c.id) # Preservamos orden original
    # )


    # ← SOLO ESTO CAMBIA
    query = select(
        subq_pairs.c.id,
            subq_pairs.c.voc_id,
            subq_pairs.c.protein_id,
            subq_pairs.c.affinity,
            SminaTrainingPair.features,
            subq_pairs.c.version_set
    ).join(SminaTrainingPair, SminaTrainingPair.training_pair_id == subq_pairs.c.id).where(subq_pairs.c.rn == 1)


    if selected_pair_ids:
        query = query.where(subq_pairs.c.id.in_(selected_pair_ids))

    # query = query.order_by(subq_pairs.c.id)

    pairs = db.execute(query).all()

    if not pairs:
        return pd.DataFrame()

    # NOTA: Ahora pasamos 6 nombres de columnas porque el SELECT tiene 6 campos
    df_pairs = pd.DataFrame(
        pairs,
        columns=["pair_id", "voc_id", "protein_id", "affinity", "features", "version_set"]
    )

    # Expandir los features de Smina (JSON/Series)
    df_pairs = pd.concat([
        df_pairs.drop(columns="features"),
        df_pairs["features"].apply(pd.Series)
    ], axis=1)

    # -----------------------------
    # 2️⃣ VOC Mordred features
    # -----------------------------
    # voc_feats = db.query(
    #     VOCFeaturesMordred.voc_id,
    #     VOCFeaturesMordred.features
    # ).filter(
    #     VOCFeaturesMordred.feature_set == VOC_FEATURE_MORDRED_SET
    # ).all()


    voc_feats = db.query(
        VOCFeaturesMordred.voc_id,
        VOCFeaturesMordred.features
    ).all()

    df_voc = pd.DataFrame(voc_feats, columns=["voc_id", "features"])
    df_voc = pd.concat([
        df_voc.drop(columns="features"),
        df_voc["features"].apply(pd.Series)
    ], axis=1)

    df_voc = df_voc.apply(pd.to_numeric, errors='coerce')
    # -----------------------------
    # 3️⃣ Protein features
    # -----------------------------
    # prot_feats = db.query(
    #     ProteinFeatures.protein_id,
    #     ProteinFeatures.features
    # ).filter(
    #     ProteinFeatures.feature_set == PROTEIN_FEATURE_SET
    # ).all()


    prot_feats = db.query(
        ProteinFeatures.protein_id,
        ProteinFeatures.features
    ).all()

    df_prot = pd.DataFrame(prot_feats, columns=["protein_id", "features"])
    df_prot = pd.concat([
        df_prot.drop(columns="features"),
        df_prot["features"].apply(pd.Series)
    ], axis=1)

    df_prot = df_prot.apply(pd.to_numeric, errors='coerce')
    # -----------------------------
    # 4️⃣ Merge final
    # -----------------------------
    df = (
        df_pairs
        .merge(df_voc, on="voc_id", how="inner")
        .merge(df_prot, on="protein_id", how="inner")
    )

    # -----------------------------
    # 5️⃣ Limpieza y N_DATA
    # -----------------------------
    # Mantenemos version_set hasta el final por si quieres extraerla para el JSON
    cols_to_drop = ["pair_id", "voc_id", "protein_id", "Unnamed: 0_x", "Unnamed: 0_y"]
    # cols_to_drop = ["voc_id", "protein_id"]
    if "Unnamed: 0" in df.columns:
        cols_to_drop.append("Unnamed: 0")
    
    df = df.drop(columns=cols_to_drop)

    if n_data is not None:
        df = df.iloc[:n_data, :]

    return df



def get_pairs_for_selection() -> list[dict]:
    """
    Trae solo los datos necesarios para mostrar el listado de selección.
    Sin features, solo metadata de cada interacción.
    """
    db: Session = SessionLocal()

    version_num = cast(func.substring(TrainingPair.version_set, 2), Integer)

    subq = (
        select(
            TrainingPair.id,
            TrainingPair.voc_id,
            TrainingPair.protein_id,
            TrainingPair.affinity,
            TrainingPair.version_set,
            func.row_number().over(
                partition_by=[TrainingPair.protein_id, TrainingPair.voc_id],
                order_by=desc(version_num)
            ).label("rn")
        ).subquery()
    )

    query = (
        select(
            subq.c.id,
            subq.c.affinity,
            subq.c.version_set,
            VOC.name.label("voc_name"),
            Protein.name.label("protein_name"),
        )
        .join(VOC, VOC.id == subq.c.voc_id)
        .join(Protein, Protein.id == subq.c.protein_id)
        .where(subq.c.rn == 1)
        .order_by(subq.c.id)
    )

    rows = db.execute(query).all()

    return [
        {
            "id": r.id,
            "voc_name": r.voc_name,
            "protein_name": r.protein_name,
            "affinity": r.affinity,
            "version_set": r.version_set,
        }
        for r in rows
    ]


def get_pairs_for_selection_smina() -> list[dict]:
    """
    Trae solo los datos necesarios para mostrar el listado de selección.
    Sin features, solo metadata de cada interacción.
    """
    db: Session = SessionLocal()

    version_num = cast(func.substring(TrainingPair.version_set, 2), Integer)

    subq = (
        select(
            TrainingPair.id,
            TrainingPair.voc_id,
            TrainingPair.protein_id,
            TrainingPair.affinity,
            TrainingPair.version_set,
            func.row_number().over(
                partition_by=[TrainingPair.protein_id, TrainingPair.voc_id],
                order_by=desc(version_num)
            ).label("rn")
        ).subquery()
    )

    query = (
        select(
            subq.c.id,
            subq.c.affinity,
            subq.c.version_set,
            VOC.name.label("voc_name"),
            Protein.name.label("protein_name"),
            SminaTrainingPair.features,
        )
        .join(VOC, VOC.id == subq.c.voc_id)
        .join(Protein, Protein.id == subq.c.protein_id)
        .join(SminaTrainingPair, SminaTrainingPair.training_pair_id == subq.c.id)
        .where(subq.c.rn == 1)
        # .order_by(subq.c.id)
    )

    rows = db.execute(query).all()


    return [
        {
            "id": r.id,
            "voc_name": r.voc_name,
            "protein_name": r.protein_name,
            "affinity": r.affinity,
            "version_set": r.version_set,
        }
        for r in rows
    ]



    
#
# def get_latest_training_data_auto(session):
#     # Subconsulta para clasificar versiones por interacción automáticamente
#     # Usamos cast y substring para ordenar v10 después de v2 correctamente
#     version_num = cast(func.substring(TrainingPair.version_set, 2), Integer)
#
#     subq = (
#         select(
#             TrainingPair.voc_id,
#             TrainingPair.protein_id,
#             TrainingPair.affinity,
#             TrainingPair.version_set,
#             func.row_number().over(
#                 partition_by=[TrainingPair.protein_id, TrainingPair.voc_id],
#                 order_by=desc(version_num) # Orden numérico: v10, v9... v1
#             ).label("rn")
#         )
#         # Ya no filtramos por una lista; toma todas las filas de la tabla
#         .subquery()
#     )
#
#     # Seleccionamos el registro más nuevo (rn=1) de cada interacción
#     query = select(
#         subq.c.voc_id, 
#         subq.c.protein_id, 
#         subq.c.affinity, 
#         subq.c.version_set
#     ).where(subq.c.rn == 1)
#
#     return session.execute(query).all()
#
#
# def get_training_data(session, versions_list):
#     # Subconsulta para clasificar versiones por interacción
#     subq = (
#         select(
#             TrainingPair.voc_id,
#             TrainingPair.protein_id,
#             TrainingPair.affinity,
#             TrainingPair.version_set,
#             func.row_number().over(
#                 partition_by=[TrainingPair.protein_id, TrainingPair.voc_id],
#                 order_by=desc(TrainingPair.version_set) # v2 > v1
#             ).label("rn")
#         )
#         .filter(TrainingPair.version_set.in_(versions_list))
#         .subquery()
#     )
#
#     # Seleccionamos solo el registro con rn=1 (el más nuevo de cada par)
#     query = select(
#         subq.c.voc_id, 
#         subq.c.protein_id, 
#         subq.c.affinity, 
#         subq.c.version_set
#     ).where(subq.c.rn == 1)
#
#     return session.execute(query).all()
