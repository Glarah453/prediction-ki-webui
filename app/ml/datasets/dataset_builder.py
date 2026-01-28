
import pandas as pd
import numpy as np
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.db.models import (
    TrainingPair,
    VOCFeatures,
    ProteinFeatures
)


# ===============================
# CONFIG
# ===============================
VOC_FEATURE_SET = "padelpy_v1"
PROTEIN_FEATURE_SET = "pypro3_v1"


# ===============================
# LOAD RAW DATASET
# ===============================
def build_raw_dataset(db: Session) -> pd.DataFrame:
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


    # df = pd.read_excel("original_data/dataset_cov_obps_4 - 1459x3427.xlsx")
    # df = df.drop(['Compound name', 'protein_name','Smiles','AA Sequence W/O signal peptide'], axis=1)

    return df



def build_raw_dataset_smina() -> pd.DataFrame:
    """
    Construye el dataset completo:
    [features VOC | features OBP | affinity]
    """

    dataset_entero = pd.read_excel("original_data/dataset_smina - 1458x3057.xlsx")
    dataset = dataset_entero.drop(['Compound name', 'proteina'], axis=1)

    # df = pd.DataFrame(rows)
    return dataset
