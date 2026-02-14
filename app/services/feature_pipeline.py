
from sqlalchemy.orm import Session
from app.db.models import (
    VOC,
    Protein,
    TrainingPair,
    VOCFeatures,
    ProteinFeatures
)
from app.db.crud_features import (
    voc_features_exist, save_voc_features,
    protein_features_exist, save_protein_features
)
from app.db.crud import get_or_create_protein, get_or_create_voc, insert_pair
from app.ml.features.voc_features import generate_voc_features
from app.ml.features.protein_features import generate_protein_features


def insert_protein_features(
    db,
    protein_id: int,
    features: dict,
    feature_set: str
):

    row = ProteinFeatures(
        protein_id=protein_id,
        feature_set=feature_set,
        features=features
    )

    db.add(row)


def insert_voc_features(
    db,
    voc_id: int,
    features: dict,
    feature_set: str
):

    row = VOCFeatures(
        voc_id=voc_id,
        feature_set=feature_set,
        features=features
    )

    db.add(row)

def ingest_dataset(
    df,
    db: Session,
    voc_feature_set: str,
    protein_feature_set: str
) -> dict:


    inserted = {
        "vocs": 0,
        "proteins": 0,
        "voc_features": 0,
        "protein_features": 0,
        "pairs": 0
    }

    try:
        for row in df.itertuples(index=False):

            # =====================
            # VOC
            # =====================
            # print(row)
         

            voc = db.query(VOC).filter(VOC.name == row.compound_name).first()

            if not voc:
                if not row.smile:
                    raise ValueError(f"SMILES vacío para {row.compound_name}")

                smile = "".join(row.smile.split())

                voc = VOC(
                    name=row.compound_name,
                    smile=smile
                )
                db.add(voc)
                db.flush()
                inserted["vocs"] += 1

                voc_desc = generate_voc_features(smile)
                db.add(VOCFeatures(voc_id=voc.id, feature_set=voc_feature_set, features=voc_desc))

            # =====================
            # PROTEIN
            # =====================

            protein = db.query(Protein).filter(Protein.name == row.protein_name).first()

            if not protein:
                if not row.sequence:
                    raise ValueError(f"SEQUEMCE vacío para {row.protein_name}")


                sequence = "".join(row.sequence.split())

                protein = Protein(
                    name=row.protein_name,
                    sequence=sequence,
                    
                )
                db.add(protein)
                db.flush()
                inserted["proteins"] += 1

                prot_desc = generate_protein_features(sequence)
                db.add(ProteinFeatures(protein_id=protein.id, feature_set=protein_feature_set, features=prot_desc))


            # =====================
            # TRAINING PAIR
            # =====================
            exists_pair = (
                db.query(TrainingPair)
                .filter_by(
                    voc_id=voc.id,
                    protein_id=protein.id
                )
                .first()
            )

            if not exists_pair:
                db.add(
                    TrainingPair(
                        voc_id=voc.id,
                        protein_id=protein.id,
                        npn=row.npn,
                        kd=row.kd,
                        ic50=row.ic50,
                        affinity=row.affinity
                    )
                )
                inserted["pairs"] += 1

        db.commit()
        return inserted

    except Exception:
        db.rollback()
        raise


# def ingest_dataset(df, db: Session) -> dict:
#     inserted = {
#         "vocs": 0,
#         "proteins": 0,
#         "pairs": 0
#     }
#
#     try:
#         for row in df.itertuples(index=False):
#
#             # -------------------------
#             # VOC
#             # -------------------------
#             voc = (
#                 db.query(VOC)
#                 .filter(VOC.name == row.compound_name)
#                 .first()
#             )
#
#             if not voc:
#                 voc = VOC(
#                     name=row.compound_name,
#                     smile=row.smile
#                 )
#                 db.add(voc)
#                 db.flush()
#                 inserted["vocs"] += 1
#
#                 voc_desc = generate_voc_features(row.smile)
#                 db.add(
#                     VOCFeatures(
#                         voc_id=voc.id,
#                         **voc_desc
#                     )
#                 )
#
#             # -------------------------
#             # PROTEIN
#             # -------------------------
#             protein = (
#                 db.query(Protein)
#                 .filter(Protein.name == row.protein_name)
#                 .first()
#             )
#
#             if not protein:
#                 protein = Protein(
#                     name=row.protein_name,
#                     sequence=row.sequence
#                 )
#                 db.add(protein)
#                 db.flush()
#                 inserted["proteins"] += 1
#
#                 prot_desc = generate_protein_features(row.sequence)
#                 db.add(
#                     ProteinFeatures(
#                         protein_id=protein.id,
#                         **prot_desc
#                     )
#                 )
#
#             # -------------------------
#             # TRAINING PAIR
#             # -------------------------
#             exists = (
#                 db.query(TrainingPair)
#                 .filter(
#                     TrainingPair.voc_id == voc.id,
#                     TrainingPair.protein_id == protein.id
#                 )
#                 .first()
#             )
#
#             if not exists:
#                 db.add(
#                     TrainingPairs(
#                         voc_id=voc.id,
#                         protein_id=protein.id,
#                         affinity=row.affinity
#                     )
#                 )
#                 inserted["pairs"] += 1
#
#         db.commit()
#         return inserted
#
#     except Exception:
#         db.rollback()
#         raise





# def generate_all_features(db: Session,
#                           voc_feature_set: str,
#                           protein_feature_set: str):
#
#     vocs = db.query(VOC).all()
#     proteins = db.query(Protein).all()
#
#     for voc in vocs:
#         if not voc_features_exist(db, voc.id, voc_feature_set):
#             features = generate_voc_features(voc.smile)
#             save_voc_features(db, voc.id, voc_feature_set, features)
#
#     for protein in proteins:
#         if not protein_features_exist(db, protein.id, protein_feature_set):
#             features = generate_protein_features(protein.sequence)
#             save_protein_features(db, protein.id, protein_feature_set, features)
