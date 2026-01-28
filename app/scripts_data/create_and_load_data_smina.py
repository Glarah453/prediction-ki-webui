from app.db.database import engine
from app.db.models import Base

import pandas as pd
from sqlalchemy.orm import Session
from app.db.models import (
    VOC, 
    Protein, 
    VOCFeatures, 
    VOCFeaturesMordred, 
    ProteinFeatures, 
    TrainingPair, 
    SminaTrainingPair
)
from app.db.database import SessionLocal


SMINA_FEATURE_SET = "smina_v1"
VOC_FEATURE_SET = "padelpy_v1"
VOC_FEATURE_MORDRED_SET = "mordred_v1"
# SMINA_EXCEL = "original_data/dataset_smina - 1458x3057.xlsx"
SMINA_EXCEL = "original_data/datasetSmina.xlsx"
VOC_MORDRED_EXCEL = "original_data/datasetLigandos.xlsx"

# ==============================
# LOAD TRAINING PAIRS
# ==============================

# def create_smina_pairs():
#     SminaTrainingPair.metadata.create_all(bind=engine)
#     print("✔ Tabla creada correctamente")

def get_or_create_voc(db: Session, name: str, smile: str) -> VOC:
    voc = db.query(VOC).filter_by(name=name).first()
    if not voc:
        voc = VOC(name=name, smile=smile)
        db.add(voc)
        db.commit()
        db.refresh(voc)
    return voc


def load_vocs_features_mordred(db: Session):
    df = pd.read_excel(VOC_MORDRED_EXCEL)

    base_cols = ["Compound name"]
    descriptor_cols = [c for c in df.columns if c not in base_cols]

    for _, row in df.iterrows():
        voc = get_or_create_voc(db, row["Compound name"])

        exists = (
            db.query(VOCFeatures)
            .filter_by(voc_id=voc.id, feature_set=VOC_FEATURE_SET)
            .first()
        )
        if exists:
            continue

        features = row[descriptor_cols].dropna().to_dict()

        record = VOCFeaturesMordred(
            voc_id=voc.id,
            feature_set=VOC_FEATURE_MORDRED_SET,
            features=features
        )
        db.add(record)

    db.commit()
    print("✔ Descriptores de Mordred cargados")


def load_smina_training_pairs(db: Session):
    df = pd.read_excel(SMINA_EXCEL)

    base_cols = ["Compound name", "proteina", "Binding_Affinity"]
    descriptor_cols = [c for c in df.columns if c not in base_cols]
    
    for _, row in df.iterrows():
        voc = db.query(VOC).filter_by(name=row["Compound name"]).first()
        protein = db.query(Protein).filter_by(name=row["proteina"]).first()

        if not voc or not protein:
            continue

        exists = (
            db.query(SminaTrainingPair)
            .filter_by(voc_id=voc.id, protein_id=protein.id, feature_set=SMINA_FEATURE_SET)
            .first()
        )
        if exists:
            continue

        features = row[descriptor_cols].dropna().to_dict()

        pair = SminaTrainingPair(
            voc_id=voc.id,
            protein_id=protein.id,
            affinity=row["Binding_Affinity"],
            feature_set=SMINA_FEATURE_SET,
            features=features
        )
        db.add(pair)

    db.commit()
    print("✔ SminaPairs de entrenamiento cargados")

def main():
    # Base.metadata.create_all(bind=engine)
    # print("✔ Tablas creadas correctamente")

    db = SessionLocal()
    try:
        # load_vocs(db)
        # create_smina_pairs()
        load_smina_training_pairs(db)
    finally:
        db.close()

if __name__ == "__main__":
    main()
