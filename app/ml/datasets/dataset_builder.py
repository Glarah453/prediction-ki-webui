
import pandas as pd
import numpy as np
from sqlalchemy import func, desc, select, cast, Integer
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.db.models import (
    TrainingPair,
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


# ===============================
# LOAD RAW DATASET
# ===============================
def build_raw_dataset(db: Session, n_data=None) -> pd.DataFrame:
    """
    Dataset:
    [VOC descriptors | Protein descriptors | affinity]
    """

    # -----------------------------
    # 1️⃣ Training pairs
    # -----------------------------
    pairs = db.query(
        TrainingPair.voc_id,
        TrainingPair.protein_id,
        TrainingPair.affinity
    ).all()

    if not pairs:
        return pd.DataFrame()

    df_pairs = pd.DataFrame(
        pairs,
        columns=["voc_id", "protein_id", "affinity"]
    )

    # -----------------------------
    # 2️⃣ VOC features
    # -----------------------------
    voc_feats = db.query(
        VOCFeatures.voc_id,
        VOCFeatures.features
    ).filter(
        VOCFeatures.feature_set == VOC_FEATURE_SET
    ).all()

    df_voc = pd.DataFrame(voc_feats, columns=["voc_id", "features"])
    df_voc = pd.concat(
        [df_voc.drop(columns="features"),
         df_voc["features"].apply(pd.Series)],
        axis=1
    )

    # -----------------------------
    # 3️⃣ Protein features
    # -----------------------------
    prot_feats = db.query(
        ProteinFeatures.protein_id,
        ProteinFeatures.features
    ).filter(
        ProteinFeatures.feature_set == PROTEIN_FEATURE_SET
    ).all()

    df_prot = pd.DataFrame(prot_feats, columns=["protein_id", "features"])
    df_prot = pd.concat(
        [df_prot.drop(columns="features"),
         df_prot["features"].apply(pd.Series)],
        axis=1
    )

    # -----------------------------
    # 4️⃣ Merge final
    # -----------------------------
    df = (
        df_pairs
        .merge(df_voc, on="voc_id", how="inner")
        .merge(df_prot, on="protein_id", how="inner")
    )


    if n_data is None:
        # df = df.drop(["voc_id","protein_id"], axis=1)
        df = df.drop(["Unnamed: 0", "voc_id","protein_id"], axis=1)

        return df
    else:
        df = df.iloc[:n_data, :]
        # df = df.drop(["voc_id","protein_id"], axis=1)
        df = df.drop(["Unnamed: 0", "voc_id","protein_id"], axis=1)

        return df




def build_raw_dataset_smina(db: Session, n_data=None) -> pd.DataFrame:
    """
    Construye el dataset completo:
    [features VOC | features OBP | affinity]
    """

    # dataset_entero = pd.read_excel("original_data/dataset_smina - 1458x3057.xlsx")
    # dataset = dataset_entero.drop(['Compound name', 'proteina'], axis=1)
    #
    # # df = pd.DataFrame(rows)
    # return dataset


    # -----------------------------
    # 1️⃣ Smina Training pairs
    # -----------------------------
    pairs = db.query(
        SminaTrainingPair.voc_id,
        SminaTrainingPair.protein_id,
        SminaTrainingPair.affinity,
        SminaTrainingPair.features
    ).all()

    # pairs_smina = db.query(
    #     TrainingPair.voc_id,
    #     TrainingPair.protein_id,
    #     TrainingPair.affinity,
    #     SminaTrainingPair.features
    # )
    # .join(SminaTrainingPair)
    # .all()

    if not pairs:
        return pd.DataFrame()

    df_pairs = pd.DataFrame(
        pairs,
        columns=["voc_id", "protein_id", "affinity", "features"]
    )
    df_pairs = pd.concat(
        [df_pairs.drop(columns="features"),
         df_pairs["features"].apply(pd.Series)],
        axis=1
    )

    # -----------------------------
    # 2️⃣ VOC features
    # -----------------------------
    voc_feats = db.query(
        VOCFeaturesMordred.voc_id,
        VOCFeaturesMordred.features
    ).filter(
        VOCFeaturesMordred.feature_set == VOC_FEATURE_MORDRED_SET
    ).all()

    df_voc = pd.DataFrame(voc_feats, columns=["voc_id", "features"])
    df_voc = pd.concat(
        [df_voc.drop(columns="features"),
         df_voc["features"].apply(pd.Series)],
        axis=1
    )

    # prefijo para evitar colisiones
    # df_voc = df_voc.rename(
    #     columns=lambda c: f"voc_{c}" if c not in ["voc_id"] else c
    # )

    # -----------------------------
    # 3️⃣ Protein features
    # -----------------------------
    prot_feats = db.query(
        ProteinFeatures.protein_id,
        ProteinFeatures.features
    ).filter(
        ProteinFeatures.feature_set == PROTEIN_FEATURE_SET
    ).all()

    df_prot = pd.DataFrame(prot_feats, columns=["protein_id", "features"])
    df_prot = pd.concat(
        [df_prot.drop(columns="features"),
         df_prot["features"].apply(pd.Series)],
        axis=1
    )

    # df_prot = df_prot.rename(
    #     columns=lambda c: f"prot_{c}" if c not in ["protein_id"] else c
    # )

    # -----------------------------
    # 4️⃣ Merge final
    # -----------------------------
    df = (
        df_pairs
        .merge(df_voc, on="voc_id", how="inner")
        .merge(df_prot, on="protein_id", how="inner")
    )



    if n_data is None:
        df = df.drop(["voc_id","protein_id"], axis=1)
        # df = df.drop(["Unnamed: 0", "voc_id","protein_id"], axis=1)

        return df
    else:
        df = df.iloc[:n_data, :]
        df = df.drop(["voc_id","protein_id"], axis=1)
        # df = df.drop(["Unnamed: 0", "voc_id","protein_id"], axis=1)

        return df

    

def get_latest_training_data_auto(session):
    # Subconsulta para clasificar versiones por interacción automáticamente
    # Usamos cast y substring para ordenar v10 después de v2 correctamente
    version_num = cast(func.substring(TrainingPair.version_set, 2), Integer)

    subq = (
        select(
            TrainingPair.voc_id,
            TrainingPair.protein_id,
            TrainingPair.affinity,
            TrainingPair.version_set,
            func.row_number().over(
                partition_by=[TrainingPair.protein_id, TrainingPair.voc_id],
                order_by=desc(version_num) # Orden numérico: v10, v9... v1
            ).label("rn")
        )
        # Ya no filtramos por una lista; toma todas las filas de la tabla
        .subquery()
    )

    # Seleccionamos el registro más nuevo (rn=1) de cada interacción
    query = select(
        subq.c.voc_id, 
        subq.c.protein_id, 
        subq.c.affinity, 
        subq.c.version_set
    ).where(subq.c.rn == 1)

    return session.execute(query).all()


def get_training_data(session, versions_list):
    # Subconsulta para clasificar versiones por interacción
    subq = (
        select(
            TrainingPair.voc_id,
            TrainingPair.protein_id,
            TrainingPair.affinity,
            TrainingPair.version_set,
            func.row_number().over(
                partition_by=[TrainingPair.protein_id, TrainingPair.voc_id],
                order_by=desc(TrainingPair.version_set) # v2 > v1
            ).label("rn")
        )
        .filter(TrainingPair.version_set.in_(versions_list))
        .subquery()
    )

    # Seleccionamos solo el registro con rn=1 (el más nuevo de cada par)
    query = select(
        subq.c.voc_id, 
        subq.c.protein_id, 
        subq.c.affinity, 
        subq.c.version_set
    ).where(subq.c.rn == 1)
    
    return session.execute(query).all()
