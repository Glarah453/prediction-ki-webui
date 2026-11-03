# from fastapi import Request
from sqlalchemy import func, literal, distinct, desc, select, cast, Integer, or_
from sqlalchemy.orm import Session
from app.db.database import SessionLocal
from app.db.database import get_db
from app.db.models import (
    User,
    Sessions,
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
from pathlib import Path
import os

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



# def get_user_info_by_username_or_email(username_email):
#
#     db: Session = SessionLocal()
#     try:
#         user_info= db.query(User).filter(
#             (User.email == username_email) | (User.username == username_email)
#         ).first()
#
#         if not user_info:
#             return None
#
#         return user_info
#     except Exception as e:
#         raise ValueError("No se puede obtener los datos de la db...", e)
#
#     finally:
#         db.close()


def count_data_home():

    db: Session = SessionLocal()
    try:
        count_1d_2d = db.query(func.count()).select_from(TrainingPair).scalar()
        # count_1d_2d = db.query(
        #     func.count(distinct(func.concat(TrainingPair.protein_id, '-', TrainingPair.voc_id)))
        # ).scalar()

        # version_num = cast(func.substring(TrainingPair.version_set, 2), Integer)
        # subq = (
        #     select(
        #         TrainingPair.id,
        #         TrainingPair.protein_id,
        #         TrainingPair.voc_id,
        #         func.row_number().over(
        #             partition_by=[TrainingPair.protein_id, TrainingPair.voc_id],
        #             order_by=desc(version_num)
        #         ).label("rn")
        #     ).subquery()
        # )
        # count_1d_2d = db.execute(
        #     select(func.count()).select_from(subq).where(subq.c.rn == 1)
        # ).scalar()
        #
        # # Conteo para la tabla 3D (Smina)
        # count_3d = db.execute(
        #     select(func.count()).select_from(subq)
        #     .join(SminaTrainingPair, SminaTrainingPair.training_pair_id == subq.c.id)
        #     .where(subq.c.rn == 1)
        # ).scalar()
        #

        # print("count_3D: ",count_3d)

        return count_1d_2d 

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

        # Conteo para la tabla 3D (Smina)
        count_3d = db.execute(
            select(func.count()).select_from(subq)
            .join(SminaTrainingPair, SminaTrainingPair.training_pair_id == subq.c.id)
            .where(subq.c.rn == 1)
        ).scalar()


        # print("count_3D: ",count_3d)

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


def get_changes_with_training_pairs():
    db: Session = SessionLocal()
    try:
        query = (
            db.query(
                # Usuario que hizo el cambio
                # User.username.label("edited_by"),
                User.photo_url.label("user_avatar"),
                User.role.label("user_role"),
                User.email.label("email"),
                # Proteína y VOC
                Protein.id.label("protein_id"),
                Protein.name.label("protein_name"),
                VOC.id.label("voc_id"),
                VOC.name.label("voc_name"),
                # Detalle del cambio
                ChangeDataTrainingPairs.training_pair_id,
                ChangeDataTrainingPairs.column_name,
                ChangeDataTrainingPairs.old_value,
                ChangeDataTrainingPairs.new_value,
                # ChangeDataTrainingPairs.is_new,
                TrainingPair.version_set,
                ChangeDataTrainingPairs.date_edit,
            )
            .join(TrainingPair, ChangeDataTrainingPairs.training_pair_id == TrainingPair.id)
            .join(User, ChangeDataTrainingPairs.user_id == User.id)
            .join(Protein, TrainingPair.protein_id == Protein.id)
            .join(VOC, TrainingPair.voc_id == VOC.id)
            .order_by(ChangeDataTrainingPairs.date_edit.desc())
            .all()
        )
        # return query
        #
        df = pd.DataFrame([row._mapping for row in query])
        # df['id_pair'] = df['id_pair'].astype(str)

        # print(df)

        return df
            
    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)
    finally:
        db.close()

        

def get_changes_with_proteins():
    db: Session = SessionLocal()
    try:
        query = (
            db.query(
                # Usuario que hizo el cambio
                # User.username.label("edited_by"),
                User.photo_url.label("user_avatar"),
                User.role.label("user_role"),
                User.email.label("email"),
                # Proteína y VOC
                Protein.id.label("protein_id"),
                Protein.name.label("protein_name"),
                # Detalle del cambio
                ChangeDataProtein.protein_id,
                ChangeDataProtein.column_name,
                ChangeDataProtein.old_value,
                ChangeDataProtein.new_value,
                # ChangeDataProtein.is_new,
                ChangeDataProtein.date_edit,
            )
            .join(Protein, ChangeDataProtein.protein_id == Protein.id)
            .join(User, ChangeDataProtein.user_id == User.id)
            # .join(Protein, TrainingPair.protein_id == Protein.id)
            # .join(VOC, TrainingPair.voc_id == VOC.id)
            .order_by(ChangeDataProtein.date_edit.desc())
            .all()
        )
        # return query
        #
        df = pd.DataFrame([row._mapping for row in query])
        # df['id_pair'] = df['id_pair'].astype(str)

        # print(df)

        return df

    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)
    finally:
        db.close()


def get_changes_with_vocs():
    db: Session = SessionLocal()
    try:
        query = (
            db.query(
                # Usuario que hizo el cambio
                # User.username.label("edited_by"),
                User.photo_url.label("user_avatar"),
                User.role.label("user_role"),
                User.email.label("email"),
                # Proteína y VOC
                VOC.id.label("voc_id"),
                VOC.name.label("voc_name"),
                # Detalle del cambio
                ChangeDataVOC.voc_id,
                ChangeDataVOC.column_name,
                ChangeDataVOC.old_value,
                ChangeDataVOC.new_value,
                # ChangeDataVOC.is_new,
                ChangeDataVOC.date_edit,
            )
            .join(VOC, ChangeDataVOC.voc_id == VOC.id)
            .join(User, ChangeDataVOC.user_id == User.id)
            # .join(Protein, TrainingPair.protein_id == Protein.id)
            # .join(VOC, TrainingPair.voc_id == VOC.id)
            .order_by(ChangeDataVOC.date_edit.desc())
            .all()
        )
        # return query
        #
        df = pd.DataFrame([row._mapping for row in query])
        # df['id_pair'] = df['id_pair'].astype(str)

        # print(df)

        return df

    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)
    finally:
        db.close()


def get_all_users():
    db: Session = SessionLocal()
    try:
        query = (
            db.query(
                # Usuario que hizo el cambio
                User.id,
                # User.username,
                User.email,
                User.photo_url,
                # User.country,
                # User.institute,
                User.role,
                User.is_verified,
                User.created_it,
                User.last_edit,
            )
            # .join(VOC, ChangeDataVOC.voc_id == VOC.id)
            # .join(User, ChangeDataVOC.user_id == User.id)
            # # .join(Protein, TrainingPair.protein_id == Protein.id)
            # # .join(VOC, TrainingPair.voc_id == VOC.id)
            .order_by(User.created_it.desc())
            .all()
        )
        # return query
        #
        df = pd.DataFrame([row._mapping for row in query])
        # df['id_pair'] = df['id_pair'].astype(str)

        # print(df)

        return df
            
    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)
    finally:
        db.close()


def get_user_info_by_id(user_id: int):
    db: Session = SessionLocal()
    try:
        query = (
            db.query(
                # Usuario que hizo el cambio
                User
            )
            .filter_by(id=user_id)
            .first()
        )
        return query
        #
        # df = pd.DataFrame([row._mapping for row in query])
        # # df['id_pair'] = df['id_pair'].astype(str)
        #
        # # print(df)
        #
        # return df
            
    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)
    finally:
        db.close()


def get_pairs_dataframe() -> pd.DataFrame:
    """
    Devuelve las interacciones (última versión por par proteína-VOC)
    como DataFrame, sin features, listo para exportar.
    """
    db: Session = SessionLocal()
    try:
        version_num = cast(func.substring(TrainingPair.version_set, 2), Integer)

        # subq = (
        #     select(
        #         TrainingPair.id,
        #         TrainingPair.voc_id,
        #         TrainingPair.protein_id,
        #         TrainingPair.affinity,
        #         TrainingPair.ic50,  # ← nueva columna
        #         TrainingPair.version_set,
        #         func.row_number().over(
        #             partition_by=[TrainingPair.protein_id, TrainingPair.voc_id],
        #             order_by=desc(version_num)
        #         ).label("rn")
        #     ).subquery()
        # )
        subq = (
            select(
                TrainingPair.id,
                TrainingPair.voc_id,
                TrainingPair.protein_id,
                TrainingPair.affinity,
                TrainingPair.ic50,  # ← nueva columna
                TrainingPair.version_set,
                # func.row_number().over(
                #     partition_by=[TrainingPair.protein_id, TrainingPair.voc_id],
                #     order_by=desc(version_num)
                # ).label("rn")
            ).subquery()
        )

        query = (
            select(
                subq.c.id,
                VOC.name.label("Compound Name"),
                VOC.smile.label("smile"),
                Protein.name.label("Protein Name"),
                Protein.sequence.label("AA Sequence W/O signal peptide"),
                subq.c.affinity,
                subq.c.ic50,
                subq.c.version_set,
            )
            .join(VOC, VOC.id == subq.c.voc_id)
            .join(Protein, Protein.id == subq.c.protein_id)
            # .where(subq.c.rn == 1)
            .order_by(subq.c.id)
        )

        rows = db.execute(query).all()

        return pd.DataFrame(
            rows,
            columns=["id", "Compound Name", "Smile", "Protein Name", "AA Sequence W/O signal peptide", "Affinity", "IC50", "version_set"]
        )
    finally:
        db.close()




def update_role_user(user_id, user_role):
    db: Session = SessionLocal()
    try:
        
        # user_data = get_user_info_by_id(user_id)

        db.query(User).filter(
            User.id == user_id,
        ).update({
            "role": user_role,
            # "ic50": ic50,
            "last_edit": datetime.now(chile_tz)
        })

        db.commit()

        return db.query(User).filter(User.id == user_id).first()

    except Exception as e:
        raise ValueError("No se ecuentra la Proteina en la Base de Datos:", e)
        
    finally:
        db.close()


def user_cascade_delete(user_id: int):
    db: Session = SessionLocal()
    try:
        # Intentamos borrar registros de entrenamiento (1D/2D)
        # Si no hay, no pasa nada, el código sigue.
        
        # Intentamos borrar registros de Smina (3D)
        db.query(ChangeDataTrainingPairs).filter(ChangeDataTrainingPairs.user_id == user_id).delete()
        # db.query(ChangeDataProtein).filter(ChangeDataProtein.user_id == user_id).delete()
        # db.query(ChangeDataVOC).filter(ChangeDataVOC.user_id == user_id).delete()
        db.query(ProteinFeatures).filter(ProteinFeatures.user_id == user_id).delete()
        db.query(VOCFeatures).filter(VOCFeatures.user_id == user_id).delete()
        db.query(SminaTrainingPair).filter(SminaTrainingPair.user_id == user_id).delete()
        db.query(TrainingPair).filter(TrainingPair.user_id == user_id).delete()
        db.query(Protein).filter(Protein.user_id == user_id).delete()
        db.query(VOC).filter(VOC.user_id == user_id).delete()
        db.query(Sessions).filter(Sessions.user_id == user_id).delete()
        
        # Finalmente borramos al usuario principal
        db.query(User).filter(User.id == user_id).delete()
        
        db.commit()
        return True
    except Exception as e:
        db.rollback()
        print(f"Error al intentar eliminar: {e}")
        return False

    finally:
        db.close()


# def pair_cascade_delete(pair_id: int):
#     db: Session = SessionLocal()
#     try:
#         # Intentamos borrar registros de entrenamiento (1D/2D)
#         # Si no hay, no pasa nada, el código sigue.
#
#         # Intentamos borrar registros de Smina (3D)
#         db.query(ChangeDataTrainingPairs).filter(ChangeDataTrainingPairs.training_pair_id == pair_id).delete()
#         # db.query(ChangeDataProtein).filter(ChangeDataProtein.user_id == user_id).delete()
#         # db.query(ChangeDataVOC).filter(ChangeDataVOC.user_id == user_id).delete()
#         # db.query(ProteinFeatures).filter(ProteinFeatures.user_id == user_id).delete()
#         # db.query(VOCFeatures).filter(VOCFeatures.user_id == user_id).delete()
#         db.query(SminaTrainingPair).filter(SminaTrainingPair.training_pair_id == pair_id).delete()
#         db.query(TrainingPair).filter(TrainingPair.id == pair_id).delete()
#         # db.query(Protein).filter(Protein.user_id == user_id).delete()
#         # db.query(VOC).filter(VOC.user_id == user_id).delete()
#         # db.query(Sessions).filter(Sessions.user_id == user_id).delete()
#
#         # Finalmente borramos al usuario principal
#         # db.query(User).filter(User.id == user_id).delete()
#
#         db.commit()
#         return True
#     except Exception as e:
#         db.rollback()
#         print(f"Error al intentar eliminar: {e}")
#         return False
#
#     finally:
#         db.close()


def pair_cascade_delete(pair_id: int):
    db: Session = SessionLocal()
    try:
        # # 1. Eliminamos de las tablas hijas usando .delete(synchronize_session=False) para mayor velocidad
        # deleted_changes = db.query(ChangeDataTrainingPairs).filter(
        #     ChangeDataTrainingPairs.training_pair_id == pair_id
        # ).delete(synchronize_session=False)
        #
        # deleted_smina = db.query(SminaTrainingPair).filter(
        #     SminaTrainingPair.training_pair_id == pair_id
        # ).delete(synchronize_session=False)
        #
        # # 2. Eliminamos de la tabla padre
        # deleted_pairs = db.query(TrainingPair).filter(
        #     TrainingPair.id == pair_id
        # ).delete(synchronize_session=False)
        #
        # # Clonamos el comportamiento para asegurar el impacto en base de datos
        # db.commit()
        #
        # # Imprimimos en consola para auditar qué pasó realmente
        # print(f"Eliminación exitosa. Reporte: {deleted_changes} cambios, {deleted_smina} smina_pairs, {deleted_pairs} training_pairs.")
        #
        # # Si deleted_pairs es 0, significa que el ID enviado no existía
        # return deleted_pairs > 0

        print(f"Intentando eliminar pair_id: {pair_id}, tipo: {type(pair_id)}")
        
        pair_exists = db.query(TrainingPair).filter(TrainingPair.id == pair_id).first()
        print(f"Pair encontrado: {pair_exists}")
        
        deleted_changes = db.query(ChangeDataTrainingPairs).filter(
            ChangeDataTrainingPairs.training_pair_id == pair_id
        ).delete(synchronize_session=False)
        
        deleted_smina = db.query(SminaTrainingPair).filter(
            SminaTrainingPair.training_pair_id == pair_id
        ).delete(synchronize_session=False)

        # deleted_smina_descriptors = db.query(SminaTrainingPair).filter(
        #     SminaTrainingPair.training_pair_id == pair_id
        # ).delete(synchronize_session=False)
        
        deleted_pairs = db.query(TrainingPair).filter(
            TrainingPair.id == pair_id
        ).delete(synchronize_session=False)
        
        db.commit()
        
        print(f"Reporte: {deleted_changes} cambios, {deleted_smina} smina_pairs, {deleted_pairs} training_pairs.")
        
        return deleted_pairs > 0

    except Exception as e:
        db.rollback()
        print(f"Error crítico al intentar eliminar: {e}")
        return False

    finally:
        db.close()


def pair_cascade_delete_bulk(pair_ids: list[int]):
    db: Session = SessionLocal()
    try:
        db.query(ChangeDataTrainingPairs).filter(
            ChangeDataTrainingPairs.training_pair_id.in_(pair_ids)
        ).delete(synchronize_session=False)

        db.query(SminaTrainingPair).filter(
            SminaTrainingPair.training_pair_id.in_(pair_ids)
        ).delete(synchronize_session=False)

        deleted = db.query(TrainingPair).filter(
            TrainingPair.id.in_(pair_ids)
        ).delete(synchronize_session=False)

        db.commit()
        print(f"Eliminación masiva: {deleted} training_pairs eliminados.")
        return deleted > 0

    except Exception as e:
        db.rollback()
        print(f"Error crítico al eliminar en bulk: {e}")
        return False

    finally:
        db.close()



# def protein_cascade_delete(protein_id: int):
#     db: Session = SessionLocal()
#     try:
#         # Intentamos borrar registros de entrenamiento (1D/2D)
#         # Si no hay, no pasa nada, el código sigue.
#
#         # Intentamos borrar registros de Smina (3D)
#         # db.query(ChangeDataTrainingPairs).filter(ChangeDataTrainingPairs.training_pair_id == pair_id).delete()
#         db.query(ChangeDataProtein).filter(ChangeDataProtein.protein_id == protein_id).delete()
#         # db.query(ChangeDataVOC).filter(ChangeDataVOC.user_id == user_id).delete()
#         db.query(ProteinFeatures).filter(ProteinFeatures.protein_id == protein_id).delete()
#         # db.query(VOCFeatures).filter(VOCFeatures.user_id == user_id).delete()
#         # db.query(SminaTrainingPair).filter(SminaTrainingPair.training_pair_id == pair_id).delete()
#         # db.query(TrainingPair).filter(TrainingPair.id == pair_id).delete()
#         db.query(Protein).filter(Protein.id == protein_id).delete()
#         # db.query(VOC).filter(VOC.user_id == user_id).delete()
#         # db.query(Sessions).filter(Sessions.user_id == user_id).delete()
#
#         # Finalmente borramos al usuario principal
#         # db.query(User).filter(User.id == user_id).delete()
#
#         db.commit()
#         return True
#     except Exception as e:
#         db.rollback()
#         print(f"Error al intentar eliminar: {e}")
#         return False
#
#     finally:
#         db.close()



def protein_cascade_delete(protein_id: int):
    db: Session = SessionLocal()
    try:
        # Recuperar paths antes de eliminar
        protein = db.query(Protein).filter(Protein.id == protein_id).first()
        if not protein:
            return False
        
        pdb_path = protein.source_pdb
        pdbqt_path = protein.source_pdbqt

        # Eliminar tablas hijas
        db.query(ChangeDataProtein).filter(
            ChangeDataProtein.protein_id == protein_id
        ).delete(synchronize_session=False)
        
        db.query(ProteinFeatures).filter(
            ProteinFeatures.protein_id == protein_id
        ).delete(synchronize_session=False)

        # Eliminar training pairs relacionados en cascada
        pair_ids = [
            row.id for row in db.query(TrainingPair.id).filter(
                TrainingPair.protein_id == protein_id
            ).all()
        ]
        if pair_ids:
            db.query(ChangeDataTrainingPairs).filter(
                ChangeDataTrainingPairs.training_pair_id.in_(pair_ids)
            ).delete(synchronize_session=False)
            db.query(SminaTrainingPair).filter(
                SminaTrainingPair.training_pair_id.in_(pair_ids)
            ).delete(synchronize_session=False)
            db.query(TrainingPair).filter(
                TrainingPair.protein_id == protein_id
            ).delete(synchronize_session=False)

        # Eliminar proteína
        db.query(Protein).filter(
            Protein.id == protein_id
        ).delete(synchronize_session=False)

        db.commit()

        # Eliminar archivos físicos después del commit exitoso
        for path in [pdb_path, pdbqt_path]:
            if path:
                full_path = Path(path)
                if not full_path.is_absolute():
                    full_path = Path.cwd() / full_path
                if full_path.exists():
                    full_path.unlink()
                    print(f"Archivo eliminado: {full_path}")

        print(f"Proteína {protein_id} eliminada correctamente.")
        return True

    except Exception as e:
        db.rollback()
        print(f"Error al eliminar proteína: {e}")
        return False

    finally:
        db.close()




def voc_cascade_delete(protein_id: int):
    db: Session = SessionLocal()
    try:
        # Recuperar paths antes de eliminar
        protein = db.query(Protein).filter(Protein.id == protein_id).first()
        if not protein:
            return False
        
        pdb_path = protein.source_pdb
        pdbqt_path = protein.source_pdbqt

        # Eliminar tablas hijas
        db.query(ChangeDataProtein).filter(
            ChangeDataProtein.protein_id == protein_id
        ).delete(synchronize_session=False)
        
        db.query(ProteinFeatures).filter(
            ProteinFeatures.protein_id == protein_id
        ).delete(synchronize_session=False)

        # Eliminar training pairs relacionados en cascada
        pair_ids = [
            row.id for row in db.query(TrainingPair.id).filter(
                TrainingPair.protein_id == protein_id
            ).all()
        ]
        if pair_ids:
            db.query(ChangeDataTrainingPairs).filter(
                ChangeDataTrainingPairs.training_pair_id.in_(pair_ids)
            ).delete(synchronize_session=False)
            db.query(SminaTrainingPair).filter(
                SminaTrainingPair.training_pair_id.in_(pair_ids)
            ).delete(synchronize_session=False)
            db.query(TrainingPair).filter(
                TrainingPair.protein_id == protein_id
            ).delete(synchronize_session=False)

        # Eliminar proteína
        db.query(Protein).filter(
            Protein.id == protein_id
        ).delete(synchronize_session=False)

        db.commit()

        # Eliminar archivos físicos después del commit exitoso
        for path in [pdb_path, pdbqt_path]:
            if path:
                full_path = Path(path)
                if not full_path.is_absolute():
                    full_path = Path.cwd() / full_path
                if full_path.exists():
                    full_path.unlink()
                    print(f"Archivo eliminado: {full_path}")

        print(f"Proteína {protein_id} eliminada correctamente.")
        return True

    except Exception as e:
        db.rollback()
        print(f"Error al eliminar proteína: {e}")
        return False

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
                # TrainingPair.npn_concentration,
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
            # columns=["id_pair","VOC","smile", "id_obp", "Protein","sequence","NPN","IC50","Ki_uM", "Version_set"]
            columns=["id_pair","VOC","smile", "id_obp", "Protein","sequence", "IC50", "Ki_uM", "Version_set"]
        )
        df['id_pair'] = df['id_pair'].astype(str)
        # print(df)

        # return df.to_dict(orient="records"), protein.name
        # return df, voc.id, voc.name, voc.smile, voc.source_mol2
        return df, voc.name, voc.smile, voc.source_pdb, voc.source_mol2, voc.source_pdbqt

    except Exception as e:
        raise ValueError("No se ecuentra el VOC en la Base de Datos:", e)
        
    finally:
        db.close()


def get_voc_features(voc_id: int) -> dict:
    db: Session = SessionLocal()

    try:
        rec = (
            db.query(VOCFeatures)
            .filter_by(voc_id=voc_id)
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


# def get_all_voc_features(voc_feature_set: str) -> dict:
def get_all_voc_features() -> dict:
    db: Session = SessionLocal()

    try:
        voc_rows = (
            db.query(VOC.id, VOC.name, VOCFeatures.features)
            .join(VOCFeatures)
            # .filter(VOCFeatures.feature_set == voc_feature_set)
            .all()
        )

        if not voc_rows:
            raise ValueError("VOC features not found")
        return voc_rows
    
    except Exception as e:
        raise ValueError("No se ecuentra el VOC en la Base de Datos:", e)
        
    finally:
        db.close()


# def get_all_voc_mordred_features(voc_feature_set: str) -> dict:
def get_all_voc_mordred_features() -> dict:
    db: Session = SessionLocal()

    try:
        voc_rows = (
            db.query(VOC.id, VOC.name, VOCFeaturesMordred.features)
            .join(VOCFeaturesMordred)
            # .filter(VOCFeaturesMordred.feature_set == voc_feature_set)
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
                protein_id=protein_id
            )
            # .one_or_none()
            .first()
        )
        if not rec:
            rec2 = (
                db.query(SminaDescriptorsPair)
                .filter_by(
                    voc_id=voc_id,
                    protein_id=protein_id
                )
                # .one_or_none()
                .first()
            )
            if not rec2:
            # raise ValueError("VOC features not found")
                raise ValueError("No existe la combinación compuesto–proteína para el Modelo LightGBM, Pruebe con Xgboost")
            return rec2.features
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
                # TrainingPair.npn_concentration,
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
            # columns=["id_pair","Protein","sequence", "id_voc", "VOC","smile","NPN","IC50","Ki_uM","Version_set"]
            columns=["id_pair","Protein","sequence", "id_voc", "VOC","smile", "IC50", "Ki_uM", "Version_set"]
        )
        df['id_pair'] = df['id_pair'].astype(str)
        # print(df)

        # return df.to_dict(orient="records"), protein.name
        return df, protein.name, protein.sequence, protein.source_pdb, protein.source_pdbqt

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
                protein_id=protein_id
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

# def get_all_protein_features(protein_feature_set: str) -> dict:
def get_all_protein_features() -> dict:
    db: Session = SessionLocal()

    try:
        protein_rows = (
            db.query(Protein.id, Protein.name, ProteinFeatures.features)
            .join(ProteinFeatures)
            # .filter(ProteinFeatures.feature_set == protein_feature_set)
            .all()
        )
        if not protein_rows:
            raise ValueError("Protein features not found")
        return protein_rows
        
    except Exception as e:
        raise ValueError("No se ecuentra el VOC en la Base de Datos:", e)
        
    finally:
        db.close()


# def update_protein_data(user_id, id_obp, kd):
#     db: Session = SessionLocal()
#     try:
#
#         protein_data = obp_info_by_id(id_obp)
#
#         # revisar cambios
#         if kd != protein_data.kd_npn:
#
#             change_kd = ChangeDataProtein(
#                 user_id=user_id,
#                 protein_id=id_obp,
#                 column_name="kd",
#                 old_value=protein_data.kd_npn,
#                 new_value=kd,
#                 date_edit=datetime.now(chile_tz)
#             )
#
#             db.add(change_kd)
#
#
#         db.query(Protein).filter(
#             Protein.id == id_obp,
#         ).update({
#             "kd_npn": kd,
#             # "ic50": ic50,
#             "last_edit": datetime.now(chile_tz)
#         })
#
#         db.commit()
#
#         return db.query(Protein).filter(Protein.id == id_obp).first()
#
#     except Exception as e:
#         raise ValueError("No se ecuentra la Proteina en la Base de Datos:", e)
#
#     finally:
#         db.close()


def get_training_interaction_data(pair_id):
    db: Session = SessionLocal()
    try:
        
        training_data = (
            db.query(
                TrainingPair.id,
                VOC.name,
                Protein.name,
                # TrainingPair.npn_concentration,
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



# def update_training_interaction_data(user_id, pair_id, npn_concentration, ic50, affinity=None, role=None):
def update_training_interaction_data(user_id, pair_id, ic50=None, affinity=None, role=None):
# def update_training_interaction_data(user_id, pair_id, affinity=None, role=None):
    db: Session = SessionLocal()
    try:
        training_data = get_training_interaction_data(pair_id)
        update_fields = {
            # "npn_concentration": npn_concentration,
            # "ic50": ic50,
            "last_edit": datetime.now(chile_tz)
        }

        # Auditoría NPN e IC50 (Tu lógica actual)
        # if npn_concentration != training_data.npn_concentration:
        #     db.add(ChangeDataTrainingPairs(
        #         user_id=user_id, training_pair_id=pair_id, column_name="npn",
        #         old_value=training_data.npn_concentration, new_value=npn_concentration,
        #         date_edit=datetime.now(chile_tz)
        #     ))
        #
        if ic50 is not None:
            # Convertimos ambos a float para asegurar compatibilidad total
            nuevo_valor = float(ic50)
            valor_antiguo = float(training_data.ic50) if training_data.ic50 is not None else 0.0

            if nuevo_valor != valor_antiguo:
                print(f"Registrando cambio ic50: {valor_antiguo} -> {nuevo_valor}")
                
                db.add(ChangeDataTrainingPairs(
                    user_id=user_id, 
                    training_pair_id=pair_id, 
                    column_name="ic50",
                    old_value=valor_antiguo, # Ahora es float garantizado
                    new_value=nuevo_valor,   # Ahora es float garantizado
                    date_edit=datetime.now(chile_tz)
                ))
                update_fields["ic50"] = nuevo_valor

        # ✅ Lógica Especial para Admin y Affinity
        if role == "admin" and affinity is not None:
            if affinity != training_data.affinity: # Asumiendo que el campo se llama affinity_ki
                db.add(ChangeDataTrainingPairs(
                    user_id=user_id,
                    training_pair_id=pair_id,
                    column_name="affinity",
                    old_value=training_data.affinity,
                    new_value=affinity,
                    date_edit=datetime.now(chile_tz)
                ))
                update_fields["affinity"] = affinity

        # Ejecutar actualización masiva de los campos modificados
        db.query(TrainingPair).filter(TrainingPair.id == pair_id).update(update_fields)
        db.commit()

        return db.query(TrainingPair).filter(TrainingPair.id == pair_id).first()

    except Exception as e:
        db.rollback()
        raise ValueError(f"Error al actualizar la interacción: {e}")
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

    # proteins = (
    #     db.query(
    #         Protein.id.label("id"),
    #         Protein.name.label("name"),
    #         literal("protein").label("type"),
    #         func.coalesce(training_protein_sub.c.training_count, 0).label("training_count"),
    #         func.coalesce(smina_protein_sub.c.smina_count, 0).label("smina_count")
    #     )
    #     .outerjoin(training_protein_sub, Protein.id == training_protein_sub.c.protein_id)
    #     .outerjoin(smina_protein_sub, Protein.id == smina_protein_sub.c.protein_id)
    #     .filter(Protein.name.ilike(f"%{query}%"))
    # )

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
        .filter(
            or_(
                Protein.name.ilike(f"%{query}%"),
                Protein.species.ilike(f"%{query}%")
            )
        )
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

    results = proteins.union_all(compounds).limit(22).all()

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
