
import pandas as pd
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.db.models import VOC, Protein, VOCFeatures, ProteinFeatures, TrainingPair

# ==============================
# CONFIG
# ==============================
VOC_FEATURE_SET = "padelpy_v1"
PROTEIN_FEATURE_SET = "pypro3_v1"

VOC_EXCEL = "original_data/cov_descriptors.xlsx"
PROTEIN_EXCEL = "original_data/pbp_gobp_descriptors.xlsx"
TRAIN_EXCEL = "original_data/dataset_cov_obps_4 - 1459x4327.xlsx"


# ==============================
# HELPERS
# ==============================
def get_or_create_voc(db: Session, name: str, smile: str) -> VOC:
    voc = db.query(VOC).filter_by(name=name).first()
    if not voc:
        voc = VOC(name=name, smile=smile)
        db.add(voc)
        db.commit()
        db.refresh(voc)
    return voc


def get_or_create_protein(db: Session, name: str, sequence: str) -> Protein:
    protein = db.query(Protein).filter_by(name=name).first()
    if not protein:
        protein = Protein(name=name, sequence=sequence, is_new=False)
        db.add(protein)
        db.commit()
        db.refresh(protein)
    return protein


# ==============================
# LOAD VOCs + FEATURES
# ==============================
def load_vocs(db: Session):
    df = pd.read_excel(VOC_EXCEL)

    base_cols = ["Compound name", "Smiles"]
    descriptor_cols = [c for c in df.columns if c not in base_cols]

    for _, row in df.iterrows():
        voc = get_or_create_voc(db, row["Compound name"], row["Smiles"])

        exists = (
            db.query(VOCFeatures)
            .filter_by(voc_id=voc.id, feature_set=VOC_FEATURE_SET)
            .first()
        )
        if exists:
            continue

        features = row[descriptor_cols].dropna().to_dict()

        record = VOCFeatures(
            voc_id=voc.id,
            feature_set=VOC_FEATURE_SET,
            features=features
        )
        db.add(record)

    db.commit()
    print("✔ VOCs y descriptores cargados")


# ==============================
# LOAD PROTEINS + FEATURES
# ==============================
def load_proteins(db: Session):
    df = pd.read_excel(PROTEIN_EXCEL)

    base_cols = ["Binding Protein Name", "AA Sequence W/O signal peptide"]
    descriptor_cols = [c for c in df.columns if c not in base_cols]

    for _, row in df.iterrows():
        protein = get_or_create_protein(
            db,
            row["Binding Protein Name"],
            row["AA Sequence W/O signal peptide"]
        )

        exists = (
            db.query(ProteinFeatures)
            .filter_by(
                protein_id=protein.id,
                feature_set=PROTEIN_FEATURE_SET
            )
            .first()
        )
        if exists:
            continue

        features = row[descriptor_cols].dropna().to_dict()

        record = ProteinFeatures(
            protein_id=protein.id,
            feature_set=PROTEIN_FEATURE_SET,
            features=features
        )
        db.add(record)

    db.commit()
    print("✔ Proteínas y descriptores cargados")


# ==============================
# LOAD TRAINING PAIRS
# ==============================
def load_training_pairs(db: Session):
    df = pd.read_excel(TRAIN_EXCEL)

    for _, row in df.iterrows():
        voc = db.query(VOC).filter_by(name=row["Compound name"]).first()
        protein = db.query(Protein).filter_by(name=row["protein_name"]).first()

        if not voc or not protein:
            continue

        exists = (
            db.query(TrainingPair)
            .filter_by(voc_id=voc.id, protein_id=protein.id)
            .first()
        )
        if exists:
            continue

        pair = TrainingPair(
            voc_id=voc.id,
            protein_id=protein.id,
            affinity=row["affinity"]
        )
        db.add(pair)

    db.commit()
    print("✔ Pairs de entrenamiento cargados")


# ==============================
# MAIN
# ==============================
def main():
    db = SessionLocal()
    try:
        load_vocs(db)
        load_proteins(db)
        load_training_pairs(db)
    finally:
        db.close()


if __name__ == "__main__":
    main()
