from sqlalchemy.orm import Session
from app.db.models import Protein, VOC, TrainingPair

def get_or_create_protein(db: Session, name: str):
    protein = db.query(Protein).filter_by(name=name).first()
    if not protein:
        protein = Protein(name=name, is_new=False)
        db.add(protein)
        db.commit()
        db.refresh(protein)
    return protein


def get_or_create_voc(db: Session, name: str):
    voc = db.query(VOC).filter_by(name=name).first()
    if not voc:
        voc = VOC(name=name)
        db.add(voc)
        db.commit()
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
