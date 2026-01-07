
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
    Construye el dataset completo:
    [features VOC | features OBP | affinity]
    """

    rows = []

    pairs = db.query(TrainingPair).all()

    for pair in pairs:
        voc_feat = (
            db.query(VOCFeatures)
            .filter_by(
                voc_id=pair.voc_id,
                feature_set=VOC_FEATURE_SET
            )
            .first()
        )

        prot_feat = (
            db.query(ProteinFeatures)
            .filter_by(
                protein_id=pair.protein_id,
                feature_set=PROTEIN_FEATURE_SET
            )
            .first()
        )

        if not voc_feat or not prot_feat:
            continue

        row = {}

        # VOC descriptors
        for k, v in voc_feat.features.items():
            row[f"voc_{k}"] = v

        # Protein descriptors
        for k, v in prot_feat.features.items():
            row[f"prot_{k}"] = v

        # Target
        row["affinity"] = pair.affinity

        rows.append(row)

    df = pd.DataFrame(rows)
    return df
