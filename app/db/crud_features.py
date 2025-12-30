
from sqlalchemy.orm import Session
from app.db.models import VOCFeatures, ProteinFeatures


def voc_features_exist(db: Session, voc_id: int, feature_set: str) -> bool:
    return (
        db.query(VOCFeatures)
        .filter_by(voc_id=voc_id, feature_set=feature_set)
        .first()
        is not None
    )


def save_voc_features(db: Session, voc_id: int, feature_set: str, features: dict):
    record = VOCFeatures(
        voc_id=voc_id,
        feature_set=feature_set,
        features=features
    )
    db.add(record)
    db.commit()


def protein_features_exist(db: Session, protein_id: int, feature_set: str) -> bool:
    return (
        db.query(ProteinFeatures)
        .filter_by(protein_id=protein_id, feature_set=feature_set)
        .first()
        is not None
    )


def save_protein_features(db: Session, protein_id: int, feature_set: str, features: dict):
    record = ProteinFeatures(
        protein_id=protein_id,
        feature_set=feature_set,
        features=features
    )
    db.add(record)
    db.commit()
