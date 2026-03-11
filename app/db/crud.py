# from fastapi import Request
from sqlalchemy import func, literal, distinct, desc, select, cast, Integer
from sqlalchemy.orm import Session
from app.db.database import SessionLocal
from app.db.database import get_db
from app.db.models import (
    User,
    Protein,
    ProteinFeatures,
    VOC,
    VOCFeatures,
    VOCFeaturesMordred,
    TrainingPair,
    SminaTrainingPair,
    ChangeDataTrainingPairs,
    ChangeDataProtein,
    ChangeDataVOC

)
from datetime import datetime, timedelta
import pandas as pd
import pytz

chile_tz = pytz.timezone('America/Santiago')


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


# def get_current_user(request: Request):
#     db: Session = SessionLocal()
#
#     try:
#         user_id = request.session.get("user_id")
#
#         if not user_id:
#             return None
#
#         return db.query(User).filter(User.id == user_id).first()
#     except Exception as e:
#         raise ValueError("No se puede obtener los datos de la db...", e)
#
#     finally:
#         db.close()



def get_user_info_by_email(email):

    db: Session = SessionLocal()
    try:
        user_info= db.query(User).filter(User.email == email).first()

        if not user_info:
            return None

        return user_info
    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)

    finally:
        db.close()



def get_user_info_by_username_or_email(username_email):

    db: Session = SessionLocal()
    try:
        user_info= db.query(User).filter(
            (User.email == username_email) | (User.username == username_email)
        ).first()

        if not user_info:
            return None

        return user_info
    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)

    finally:
        db.close()


def count_data():

    db: Session = SessionLocal()
    try:
        # count_1d_2d = db.query(func.count()).select_from(TrainingPair).scalar()
        # count_1d_2d = db.query(
        #     func.count(distinct(func.concat(TrainingPair.protein_id, '-', TrainingPair.voc_id)))
        # ).scalar()

        version_num = cast(func.substring(TrainingPair.version_set, 2), Integer)
        subq = (
            select(
                TrainingPair.id,
                TrainingPair.protein_id,
                TrainingPair.voc_id,
                func.row_number().over(
                    partition_by=[TrainingPair.protein_id, TrainingPair.voc_id],
                    order_by=desc(version_num)
                ).label("rn")
            ).subquery()
        )
        count_1d_2d = db.execute(
            select(func.count()).select_from(subq).where(subq.c.rn == 1)
        ).scalar()

        print(f"DEBUG count_data: {count_1d_2d}")  # ← agrega esto

        # version_num = cast(func.substring(TrainingPair.version_set, 2), Integer)
        #
        # subq = (
        #     select(
        #         TrainingPair.protein_id,
        #         TrainingPair.voc_id,
        #         func.row_number().over(
        #             partition_by=[TrainingPair.protein_id, TrainingPair.voc_id],
        #             order_by=desc(version_num)
        #         ).label("rn")
        #     )
        #     .where(TrainingPair.affinity.isnot(None)) # Filtro 1: Evita nulos en afinidad
        #     .where(TrainingPair.protein_id.isnot(None)) # Filtro 2: Evita nulos en IDs
        #     .where(TrainingPair.voc_id.isnot(None))
        #     .subquery()
        # )
        #
        # # Contamos solo los registros válidos y únicos
        # count_1d_2d =

        # Conteo para la tabla 3D (Smina)
        count_3d = db.query(func.count()).select_from(SminaTrainingPair).scalar()

        return count_1d_2d, count_3d

    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)

    finally:
        db.close()



def count_total_vocs():
    db: Session = SessionLocal()
    try:
        count_vocs = db.query(func.count()).select_from(VOC).scalar()

        # print(count_vocs)
        return count_vocs
    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)
    finally:
        db.close()



def count_total_obps():
    db: Session = SessionLocal()
    try:
        count_obps = db.query(func.count()).select_from(Protein).scalar()

        return count_obps
    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)
    finally:
        db.close()



def voc_alls():
    db: Session = SessionLocal()

    try:

        vocs = db.query(VOC).order_by(VOC.name).all()

        return vocs

    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)

    finally:
        db.close()


def voc_info_by_id(voc_id: int):
    db: Session = SessionLocal()

    try:

        # voc = db.query(VOC).filter(VOC.name == name_voc).first()
        voc = db.query(VOC).filter_by(id=voc_id).first()

        return voc

    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)

    finally:
        db.close()

def voc_info_by_name(name_voc: str):
    db: Session = SessionLocal()

    try:

        voc = db.query(VOC).filter(VOC.name == name_voc).first()

        return voc

    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)

    finally:
        db.close()


def voc_exists(voc_smile: str):

    db: Session = SessionLocal()
    try:
        exists = (
            db.query(VOC)
            .filter_by(
                # name=protein_name,
                smile=voc_smile
            )
            .first()
        )
        return exists
    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)

    finally:
        db.close()
        


# def vocs_ki_interactions(db: Session, voc_id: int):
def vocs_ki_interactions(voc_id: int):
    db: Session = SessionLocal()
    try:
        # voc = db.query(VOC).filter_by(id=voc_id).first()
        voc = voc_info_by_id(voc_id)

        training_rows = (
            db.query(
                # VOC.id,
                TrainingPair.id,
                VOC.name,
                VOC.smile,
                Protein.id,
                Protein.name,
                Protein.sequence,
                TrainingPair.npn_concentration,
                TrainingPair.ic50,
                TrainingPair.affinity,
                TrainingPair.version_set
            )
            .join(VOC)
            .join(Protein)
            .filter(TrainingPair.voc_id == voc_id)
            .order_by(TrainingPair.id)
            .all()
        )

        df = pd.DataFrame(
            training_rows, 
            columns=["id_pair","VOC","smile", "id_obp", "Protein","sequence","NPN","IC50","Ki_uM", "Version_set"]
        )
        df['id_pair'] = df['id_pair'].astype(str)
        # print(df)

        # return df.to_dict(orient="records"), protein.name
        # return df, voc.id, voc.name, voc.smile, voc.source_mol2
        return df, voc.name, voc.smile, voc.source_mol2

    except Exception as e:
        raise ValueError("No se ecuentra el VOC en la Base de Datos:", e)
        
    finally:
        db.close()


def get_voc_features(voc_id: int) -> dict:
    db: Session = SessionLocal()

    try:
        rec = (
            db.query(VOCFeatures)
            .filter_by(voc_id=voc_id, feature_set="padelpy_v1")
            # .one_or_none()
            .first()
        )
        if not rec:
            raise ValueError("VOC features not found")
        return rec.features
    
    except Exception as e:
        raise ValueError("No se ecuentra el VOC en la Base de Datos:", e)
        
    finally:
        db.close()


def get_all_voc_features(voc_feature_set: str) -> dict:
    db: Session = SessionLocal()

    try:
        voc_rows = (
            db.query(VOC.id, VOC.name, VOCFeatures.features)
            .join(VOCFeatures)
            .filter(VOCFeatures.feature_set == voc_feature_set)
            .all()
        )

        if not voc_rows:
            raise ValueError("VOC features not found")
        return voc_rows
    
    except Exception as e:
        raise ValueError("No se ecuentra el VOC en la Base de Datos:", e)
        
    finally:
        db.close()


def get_all_voc_mordred_features(voc_feature_set: str) -> dict:
    db: Session = SessionLocal()

    try:
        voc_rows = (
            db.query(VOC.id, VOC.name, VOCFeaturesMordred.features)
            .join(VOCFeaturesMordred)
            .filter(VOCFeaturesMordred.feature_set == voc_feature_set)
            .all()
        )

        if not voc_rows:
            raise ValueError("VOC features not found")
        return voc_rows
    
    except Exception as e:
        raise ValueError("No se ecuentra el VOC en la Base de Datos:", e)
        
    finally:
        db.close()
        


def get_mordred_features(voc_id: int) -> dict:
    db: Session = SessionLocal()

    try:
        rec = (
            db.query(VOCFeaturesMordred)
            .filter_by(voc_id=voc_id, feature_set="mordred_v1")
            # .one_or_none()
            .first()
        )
        if not rec:
            raise ValueError("VOC features not found")
        return rec.features
    
    except Exception as e:
        raise ValueError("No se ecuentra el VOC en la Base de Datos:", e)
        
    finally:
        db.close()



def get_smina_features(voc_id: int, protein_id: int) -> dict:
    db: Session = SessionLocal()

    try:
        rec = (
            db.query(SminaTrainingPair)
            .filter_by(
                voc_id=voc_id,
                protein_id=protein_id,
                feature_set="smina_v1"
            )
            # .one_or_none()
            .first()
        )
        if not rec:
            # raise ValueError("VOC features not found")
            raise ValueError("No existe la combinación compuesto–proteína para el Modelo LightGBM, Pruebe con Xgboost")
        return rec.features
    
    except Exception as e:
        raise ValueError("No se ecuentra el VOC en la Base de Datos:", e)
        
    finally:
        db.close()




def obp_alls():
    db: Session = SessionLocal()

    try:

        # vocs = db.query(VOC).order_by(VOC.name).all()
        proteins = db.query(Protein).order_by(Protein.name).all()

        return proteins

    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)

    finally:
        db.close()

def obp_info_by_id(protein_id: int):
    db: Session = SessionLocal()

    try:

        # voc = db.query(VOC).filter(VOC.name == name_voc).first()
        protein = db.query(Protein).filter_by(id=protein_id).first()

        return protein

    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)

    finally:
        db.close()

def obp_info_by_name(name_obp: str):
    db: Session = SessionLocal()

    try:

        protein = db.query(Protein).filter(Protein.name == name_obp).first()

        return protein

    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)

    finally:
        db.close()


def protein_exists(protein_name: str, protein_sequence: str):

    db: Session = SessionLocal()
    try:
        exists = (
            db.query(Protein)
            .filter_by(
                name=protein_name,
                sequence=protein_sequence
            )
            .first()
        )
        return exists
    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)

    finally:
        db.close()


# def proteins_ki_interactions(db: Session, protein_id: int):
def proteins_ki_interactions(protein_id: int):
    db: Session = SessionLocal()
    try:
        # protein = db.query(Protein).filter_by(id=protein_id).first()
        protein = obp_info_by_id(protein_id)

        training_rows = (
            db.query(
                # Protein.id,
                TrainingPair.id,
                Protein.name,
                Protein.sequence,
                VOC.id,
                VOC.name,
                VOC.smile,
                TrainingPair.npn_concentration,
                TrainingPair.ic50,
                TrainingPair.affinity,
                TrainingPair.version_set
            )
            .join(Protein)
            .join(VOC)
            .filter(TrainingPair.protein_id == protein_id)
            .order_by(TrainingPair.id)
            .all()
        )

        df = pd.DataFrame(
            training_rows, 
            columns=["id_pair","Protein","sequence", "id_voc", "VOC","smile","NPN","IC50","Ki_uM","Version_set"]
        )
        df['id_pair'] = df['id_pair'].astype(str)
        # print(df)

        # return df.to_dict(orient="records"), protein.name
        return df, protein.name, protein.sequence, protein.kd_npn, protein.source_pdb

    except Exception as e:
        raise ValueError("No se ecuentra la Proteina en la Base de Datos:", e)
        
    finally:
        db.close()


def get_protein_features(protein_id: int) -> dict:
    db: Session = SessionLocal()

    try:
        rec = (
            db.query(ProteinFeatures)
            .filter_by(
                protein_id=protein_id,
                feature_set="pypro3_v1"
            )
            .first()
        )
        if not rec:
            raise ValueError("Protein features not found")
        return rec.features
        
    except Exception as e:
        raise ValueError("No se ecuentra el VOC en la Base de Datos:", e)
        
    finally:
        db.close()

def get_all_protein_features(protein_feature_set: str) -> dict:
    db: Session = SessionLocal()

    try:
        protein_rows = (
            db.query(Protein.id, Protein.name, Protein.kd_npn, ProteinFeatures.features)
            .join(ProteinFeatures)
            .filter(ProteinFeatures.feature_set == protein_feature_set)
            .all()
        )
        if not protein_rows:
            raise ValueError("Protein features not found")
        return protein_rows
        
    except Exception as e:
        raise ValueError("No se ecuentra el VOC en la Base de Datos:", e)
        
    finally:
        db.close()


def update_protein_data(user_id, id_obp, kd):
    db: Session = SessionLocal()
    try:
        
        protein_data = obp_info_by_id(id_obp)

        # revisar cambios
        if kd != protein_data.kd_npn:

            change_kd = ChangeDataProtein(
                user_id=user_id,
                protein_id=id_obp,
                column_name="kd",
                old_value=protein_data.kd_npn,
                new_value=kd,
                date_edit=datetime.now(chile_tz)
            )

            db.add(change_kd)

        # if ic50 != training_data.kd_npn:
        #
        #     change_ic50 = ChangeDataTrainingPairs(
        #         user_id=user_id,
        #         training_pair_id=pair_id,
        #         column_name="ic50",
        #         old_value=training_data.ic50,
        #         new_value=ic50,
        #         date_edit=datetime.utcnow()
        #     )
        #
        #     db.add(change_ic50)

        db.query(Protein).filter(
            Protein.id == id_obp,
        ).update({
            "kd_npn": kd,
            # "ic50": ic50,
            "last_edit": datetime.now(chile_tz)
        })

        db.commit()

        return db.query(Protein).filter(Protein.id == id_obp).first()

    except Exception as e:
        raise ValueError("No se ecuentra la Proteina en la Base de Datos:", e)
        
    finally:
        db.close()


def get_training_interaction_data(pair_id):
    db: Session = SessionLocal()
    try:
        
        training_data = (
            db.query(
                TrainingPair.id,
                VOC.name,
                Protein.name,
                TrainingPair.npn_concentration,
                TrainingPair.ic50,
                TrainingPair.affinity,
                TrainingPair.version_set
            )
            .join(Protein)
            .join(VOC)
            .filter(TrainingPair.id == pair_id)
            .first()
        )

        return training_data

    except Exception as e:
        raise ValueError("No se ecuentra el dato en la Base de Datos:", e)
        
    finally:
        db.close()


def update_training_interaction_data(user_id, pair_id, npn_concentration, ic50):
    db: Session = SessionLocal()
    try:
        
        training_data = get_training_interaction_data(pair_id)

        # revisar cambios
        if npn_concentration != training_data.npn_concentration:

            change_npn = ChangeDataTrainingPairs(
                user_id=user_id,
                training_pair_id=pair_id,
                column_name="npn_concentration",
                old_value=training_data.npn_concentration,
                new_value=npn_concentration,
                date_edit=datetime.now(chile_tz)
            )

            db.add(change_npn)

        if ic50 != training_data.ic50:

            change_ic50 = ChangeDataTrainingPairs(
                user_id=user_id,
                training_pair_id=pair_id,
                column_name="ic50",
                old_value=training_data.ic50,
                new_value=ic50,
                date_edit=datetime.now(chile_tz)
            )

            db.add(change_ic50)

        db.query(TrainingPair).filter(
            TrainingPair.id == pair_id,
        ).update({
            "npn_concentration": npn_concentration,
            "ic50": ic50,
            "last_edit": datetime.now(chile_tz)
        })

        db.commit()

        return db.query(TrainingPair).filter(TrainingPair.id == pair_id).first()

    except Exception as e:
        raise ValueError("No se ecuentra la Proteina en la Base de Datos:", e)
        
    finally:
        db.close()


def search_items(db: Session, query: str):

    # ---------- SUBQUERY PROTEIN COUNTS ----------

    training_protein_sub = (
        db.query(
            TrainingPair.protein_id.label("protein_id"),
            func.count(TrainingPair.id).label("training_count")
        )
        .group_by(TrainingPair.protein_id)
        .subquery()
    )

    smina_protein_sub = (
        db.query(
            SminaTrainingPair.protein_id.label("protein_id"),
            func.count(SminaTrainingPair.id).label("smina_count")
        )
        .group_by(SminaTrainingPair.protein_id)
        .subquery()
    )

    proteins = (
        db.query(
            Protein.id.label("id"),
            Protein.name.label("name"),
            literal("protein").label("type"),
            func.coalesce(training_protein_sub.c.training_count, 0).label("training_count"),
            func.coalesce(smina_protein_sub.c.smina_count, 0).label("smina_count")
        )
        .outerjoin(training_protein_sub, Protein.id == training_protein_sub.c.protein_id)
        .outerjoin(smina_protein_sub, Protein.id == smina_protein_sub.c.protein_id)
        .filter(Protein.name.ilike(f"%{query}%"))
    )

    # ---------- SUBQUERY COMPOUND COUNTS ----------

    training_compound_sub = (
        db.query(
            TrainingPair.voc_id.label("compound_id"),
            func.count(TrainingPair.id).label("training_count")
        )
        .group_by(TrainingPair.voc_id)
        .subquery()
    )

    smina_compound_sub = (
        db.query(
            SminaTrainingPair.voc_id.label("compound_id"),
            func.count(SminaTrainingPair.id).label("smina_count")
        )
        .group_by(SminaTrainingPair.voc_id)
        .subquery()
    )

    compounds = (
        db.query(
            VOC.id.label("id"),
            VOC.name.label("name"),
            literal("compound").label("type"),
            func.coalesce(training_compound_sub.c.training_count, 0).label("training_count"),
            func.coalesce(smina_compound_sub.c.smina_count, 0).label("smina_count")
        )
        .outerjoin(training_compound_sub, VOC.id == training_compound_sub.c.compound_id)
        .outerjoin(smina_compound_sub, VOC.id == smina_compound_sub.c.compound_id)
        .filter(VOC.name.ilike(f"%{query}%"))
    )

    # ---------- UNIR RESULTADOS ----------

    results = proteins.union_all(compounds).limit(20).all()

    return [
        {
            "id": r.id,
            "name": r.name,
            "type": r.type,
            "training_count": r.training_count,
            "smina_count": r.smina_count
        }
        for r in results
    ]
