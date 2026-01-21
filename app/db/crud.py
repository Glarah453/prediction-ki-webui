from sqlalchemy.orm import Session
from app.db.models import Protein, VOC, TrainingPair
import pandas as pd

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



def proteins_ki_interactions(db: Session, protein_id: int):
    try:
        protein = db.query(Protein).filter_by(id=protein_id).first()

        training_rows = (
            db.query(
                Protein.name,
                Protein.sequence,
                VOC.name,
                VOC.smile,
                TrainingPair.affinity
            )
            .join(Protein)
            .join(VOC)
            .filter(TrainingPair.protein_id == protein_id)
            .all()
        )

        df = pd.DataFrame(
            training_rows, 
            columns=["Protein","sequence","VOC","smile","Ki_uM"]
        )
        # print(df)

        # return df.to_dict(orient="records"), protein.name
        return df, protein.name, protein.sequence

    except Exception as e:
        raise ValueError("No se ecuentra la Proteina en la Base de Datos:", e)
        
    finally:
        db.close()


def vocs_ki_interactions(db: Session, voc_id: int):
    try:
        voc = db.query(VOC).filter_by(id=voc_id).first()

        training_rows = (
            db.query(
                VOC.name,
                VOC.smile,
                Protein.name,
                Protein.sequence,
                TrainingPair.affinity
            )
            .join(VOC)
            .join(Protein)
            .filter(TrainingPair.voc_id == voc_id)
            .all()
        )

        df = pd.DataFrame(
            training_rows, 
            columns=["VOC","smile","Protein","sequence","Ki_uM"]
        )
        # print(df)

        # return df.to_dict(orient="records"), protein.name
        return df, voc.id, voc.name, voc.smile

    except Exception as e:
        raise ValueError("No se ecuentra el VOC en la Base de Datos:", e)
        
    finally:
        db.close()
