
from sqlalchemy.orm import Session
from app.db.models import VOC, Protein
from app.db.crud_features import (
    voc_features_exist, save_voc_features,
    protein_features_exist, save_protein_features
)
from app.features.voc_features import generate_voc_features
from app.features.protein_features import generate_protein_features


def generate_all_features(db: Session,
                          voc_feature_set: str,
                          protein_feature_set: str):

    vocs = db.query(VOC).all()
    proteins = db.query(Protein).all()

    for voc in vocs:
        if not voc_features_exist(db, voc.id, voc_feature_set):
            features = generate_voc_features(voc.smile)
            save_voc_features(db, voc.id, voc_feature_set, features)

    for protein in proteins:
        if not protein_features_exist(db, protein.id, protein_feature_set):
            features = generate_protein_features(protein.sequence)
            save_protein_features(db, protein.id, protein_feature_set, features)
