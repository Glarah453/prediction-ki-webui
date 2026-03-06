from sqlalchemy import func, literal
from sqlalchemy.orm import Session
from app.db.database import SessionLocal
from app.db.database import get_db
from app.db.models import (
    User,
    VOC,
    Protein,
    TrainingPair,
    VOCFeatures,
    ProteinFeatures,
    TrainingPair,
    SminaTrainingPair
)
# from app.db.models import Protein, VOC, TrainingPair, SminaTrainingPair
from app.ml.features.voc_features import generate_voc_features
from app.ml.features.protein_features import generate_protein_features
import pandas as pd
from datetime import datetime, timedelta

def get_or_create_protein(db: Session, name: str, sequence: str):
    protein = db.query(Protein).filter_by(name=name).first()
    if not protein:
        protein = Protein(name=name, sequence=sequence, is_new=True)
        db.add(protein)
        # db.commit()
        db.flush()   # ⬅ NO commit aquí
        db.refresh(protein)
    return protein


def get_or_create_voc(db: Session, name: str, smile: str):
    voc = db.query(VOC).filter_by(name=name, smile=smile).first()
    if not voc:
        voc = VOC(name=name, smile=smile)
        db.add(voc)
        # db.commit()
        db.flush()   # ⬅ NO commit aquí
        db.refresh(voc)
    return voc


def insert_pair(db: Session, protein_id: int, voc_id: int, ki: float):
    # pair = DatasetPair(
    #     protein_id=protein_id,
    #     voc_id=voc_id,
    #     ki_log=ki_log
    # )
    pair = TrainingPair(
        voc_id=voc_id,
        protein_id=protein_id,
        affinity=ki
    )

    db.add(pair)
    db.commit()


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
    # db: Session,
    voc_feature_set: str,
    protein_feature_set: str
) -> dict:


    db: Session = SessionLocal()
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

    finally:
        db.close()


def insert_interaction(session, p_id, v_id, aff_value):
    # Buscamos si existe alguna versión previa de esta interacción
    last_version = (
        session.query(TrainingPair.version_set)
        .filter_by(protein_id=p_id, voc_id=v_id)
        .order_by(desc(TrainingPair.version_set))
        .first()
    )

    if last_version:
        # Extraemos el número después de la 'v' y sumamos 1
        current_num = int(last_version[0].replace('v', ''))
        new_version = f"v{current_num + 1}"
    else:
        new_version = "v1"

    new_entry = TrainingPair(
        protein_id=p_id,
        voc_id=v_id,
        affinity=aff_value,
        version_set=new_version
    )
    
    session.add(new_entry)
    session.commit()
