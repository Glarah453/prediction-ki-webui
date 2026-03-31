from sqlalchemy import func, literal, desc, select, cast, Integer
from sqlalchemy.orm import Session
from app.db.database import SessionLocal
from app.db.database import get_db
from app.db.models import (
    User,
    VOC,
    Protein,
    TrainingPair,
    VOCFeatures,
    VOCFeaturesMordred,
    ProteinFeatures,
    TrainingPair,
    SminaTrainingPair,
    ChangeDataVOC,
    ChangeDataProtein,
    ChangeDataTrainingPairs
)
from app.core.task_cache import (
    create_task_list,
    get_task,
    append_task_message,
    update_task,
    fail_task,
    # TASK_LOGS,
    is_task_cancelled,
    TASK_CANCEL_FLAGS
)
# from app.db.models import Protein, VOC, TrainingPair, SminaTrainingPair
# from app.ml.features.esm_pipeline import ProteinPipeline
from app.ml.features.voc_features import (
    generate_voc_features, convert_smile_to_pdb, convert_pdb_to_mol2, convert_pdb_to_pdbqt, generate_voc_features_mordred
)
from app.ml.features.protein_features import (
    generate_protein_features, convert_sequence_to_pdb, convert_protein_to_pdbqt, delete_pdb_clean
)
from app.ml.features.smina_control import (
    run_smina_docking, extract_sdf_descriptors, extract_smina_log_data
)
import pandas as pd
import os
import io
from datetime import datetime, timedelta
import pytz
import math
import json


chile_tz = pytz.timezone('America/Santiago')


VOC_FEATURE_SET = "padelpy_v2"
PROTEIN_FEATURE_SET = "pypro3_v2"

MORDRED_FEATURE_SET = "mordred_v2"

SMINA_FEATURE_SET = "smina_v2"

PDB_FOLDER_VOCS = "/files_3D/vocs_pdbs"
MOL2_FOLDER_VOCS = "/files_3D/vocs_mols"
PDBQT_FOLDER_VOCS = "/files_3D/vocs_pdbqts"

PDB_FOLDER_PROTEINS = "/files_3D/proteins_pdbs"
PDBQT_FOLDER_PROTEINS = "/files_3D/proteins_pdbqts"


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





def ingest_dataset(df, user_id, task_id: str):

    db: Session = SessionLocal()
    # pipeline_protein = ProteinPipeline(use_api=True)
    total_rows = len(df) # Obtenemos el total antes del for

    # 📝 Rastro de archivos creados para limpieza en caso de fallo
    created_files = []

    inserted = {
        "vocs": 0, "proteins": 0, "pairs": 0
    }

    # Mensaje inicial de carga
    append_task_message(task_id, f"⚒️🚀📥 Iniciando ingesta. Total de filas a procesar: {total_rows}")
    update_task(task_id, status="running", progress=0) # Asumiendo que tienes un campo progress

    try:
        # Usamos enumerate para ir contando en qué fila vamos
        for i, row in enumerate(df.itertuples(index=False), 1):
        # for row in df.itertuples(index=False):
            try:

            
                # ✅ Inicializar variables por fila para evitar UnboundLocalError
                path_pdb = None
                path_mol2 = None
                path_pdbqt = None
                pdb_file_protein = None
                pdbqt_file_protein = None

                # 🛑 VERIFICACIÓN DE CANCELACIÓN (Usando tu lógica existente)
                if is_task_cancelled(task_id):
                    append_task_message(task_id,  f"⛔ Ingesta cancelada por el usuario en la fila {i}/{total_rows}")
                    update_task(task_id,  progress=100, status="cancelled")
                    # Lanzamos el error para ir al rollback
                    raise InterruptedError("Cancelado por el usuario")

                # --- Indicador visual de fila actual ---
                # if i % 10 == 0 or i == total_rows: # Mostramos cada 10 filas o al final
                append_task_message(task_id, f"📥 Procesando fila {i} de {total_rows}...")
                # Actualizamos porcentaje de progreso si tu sistema lo soporta
                update_task(task_id, 
                            progress=int((i/total_rows)*100),
                            message=f"📥 Procesando fila {i}/{total_rows}..."
                            )

                affinity = row.affinity

                # 🧠 FILTRO DE VALORES EXTREMOS
                if pd.isna(affinity) or affinity > 1e3:  # ajusta el umbral si quieres
                    append_task_message(task_id, f"⚠️ Fila {i}: afinidad inválida ({affinity}), se omite.")
                    continue


                # =====================
                # VOC
                # =====================
                # print(row)
             

                voc = db.query(VOC).filter(VOC.name == row.compound_name).first()

                if not voc:
                    if not row.smile:
                        raise ValueError(f"SMILES vacío para {row.compound_name}")

                    voc_id_new = (db.query(func.count(VOC.id)).scalar() or 0) + 1

                    smile = "".join(row.smile.split()).upper()
                    
                    # 2. Generar archivos físicamente y obtener RUTAS
                    path_pdb = convert_smile_to_pdb(smile, voc_id_new)
                    # print(path_pdb)
                    if path_pdb:
                        path_mol2 = convert_pdb_to_mol2(path_pdb, voc_id_new)
                        path_pdbqt = convert_pdb_to_pdbqt(path_pdb, voc_id_new) # Corregido error de conversión

                        # VALIDACIÓN DE SEGURIDAD
                        if path_mol2 and path_pdbqt:
                            # Registrar para borrar si algo sale mal
                            for path in [path_pdb, path_mol2, path_pdbqt]:
                                if path: created_files.append(path)

                            # 3. Crear registro en DB con las rutas obtenidas
                            voc = VOC(
                                user_id=user_id,
                                name=row.compound_name,
                                smile=smile,
                                source_pdb=path_pdb,
                                source_mol2=path_mol2,
                                source_pdbqt=path_pdbqt
                            )
                            db.add(voc)
                            db.flush()
                            change_voc_new = ChangeDataVOC(
                                user_id=user_id,
                                voc_id=voc.id,
                                column_name="new_voc",
                                old_value=None,
                                new_value=None,
                                # is_new=True,
                                date_edit=datetime.now(chile_tz)
                            )

                            db.add(change_voc_new)
                            inserted["vocs"] += 1
                        else:
                            raise ValueError(f"Fallo en conversión 3D para el VOC: {row.compound_name}")
                    else:
                        raise ValueError(f"No se pudo generar el PDB base para el VOC: {row.compound_name}")

                    voc_desc = generate_voc_features(smile)
                    voc_desc = pd.to_numeric(voc_desc, errors='coerce')
                    voc_desc_clean = clean_nan(voc_desc.to_dict() if hasattr(voc_desc, 'to_dict') else dict(voc_desc))
                    db.add(VOCFeatures(
                        user_id=user_id,
                        voc_id=voc.id,
                        feature_set=VOC_FEATURE_SET,
                        features=voc_desc_clean
                    ))

                    voc_desc_mordred = generate_voc_features_mordred(smile)
                    voc_desc_mordred = pd.to_numeric(voc_desc_mordred, errors='coerce')
                    voc_desc_mordred_clean = clean_nan(voc_desc_mordred.to_dict() if hasattr(voc_desc_mordred, 'to_dict') else dict(voc_desc_mordred))

                    db.add(VOCFeaturesMordred(
                        user_id=user_id,
                        voc_id=voc.id,
                        feature_set=MORDRED_FEATURE_SET,
                        features=voc_desc_mordred_clean
                    ))
                    # Mensaje de creación de nuevo compuesto
                    append_task_message(task_id, f"✨ Nuevo compuesto registrado: {row.compound_name}")

                # ✅ Si ya existía o se acaba de crear, leer rutas desde el objeto
                path_pdb = voc.source_pdb
                path_mol2 = voc.source_mol2
                path_pdbqt = voc.source_pdbqt

                # =====================
                # PROTEIN
                # =====================

                protein = db.query(Protein).filter(Protein.name == row.protein_name).first()

                if not protein:
                    if not row.sequence:
                        raise ValueError(f"SEQUEMCE vacío para {row.protein_name}")


                    sequence = "".join(row.sequence.split()).upper()

                    
                    pdb_file_protein = convert_sequence_to_pdb(sequence, row.protein_name)

                    if pdb_file_protein:
                        pdbqt_file_protein = convert_protein_to_pdbqt(pdb_file_protein)
                        
                        # VALIDACIÓN ANTES DE INSERTAR
                        if pdbqt_file_protein:
                            created_files.append(pdb_file_protein)
                            created_files.append(pdbqt_file_protein)

                            protein = Protein(
                                user_id=user_id,
                                name=row.protein_name,
                                sequence=sequence,
                                # kd_npn=row.kd,
                                source_pdb=pdb_file_protein,
                                source_pdbqt=pdbqt_file_protein # Ya no será None
                            )
                            db.add(protein)
                            db.flush()

                            change_protein_new = ChangeDataProtein(
                                user_id=user_id,
                                protein_id=protein.id,
                                column_name="new_protein",
                                old_value=None,
                                new_value=None,
                                # is_new=True,
                                date_edit=datetime.now(chile_tz)
                            )

                            db.add(change_protein_new)

                            inserted["proteins"] += 1
                        else:
                            # Si falló la conversión a PDBQT, lanzamos error para que el rollback limpie el PDB
                            raise ValueError(f"No se pudo generar el PDBQT para {row.protein_name}")

                    prot_desc = generate_protein_features(sequence)
                    prot_desc = pd.to_numeric(prot_desc, errors='coerce')
                    prot_desc_clean = clean_nan(prot_desc.to_dict() if hasattr(prot_desc, 'to_dict') else dict(prot_desc))
                    db.add(ProteinFeatures(
                        user_id=user_id,
                        protein_id=protein.id,
                        feature_set=PROTEIN_FEATURE_SET, 
                        features=prot_desc_clean
                    ))
                    # Mensaje de creación de nueva proteína
                    append_task_message(task_id, f"🧬 Nueva proteína registrada: {row.protein_name}")

                # ✅ Igual para proteína
                pdb_file_protein = protein.source_pdb
                pdbqt_file_protein = protein.source_pdbqt
                

                # =====================
                # TRAINING PAIR
                # =====================
                
                new_entry_pair = insert_interaction(
                    db, 
                    task_id,
                    user_id,
                    protein.id, 
                    voc.id, 
                    # row.npn,
                    # row.ic50, 
                    affinity
                )

                if new_entry_pair:
                    db.add(new_entry_pair)
                    db.flush()
                    inserted["pairs"] += 1
                    if new_entry_pair.version_set != "v1":
                        append_task_message(task_id, f"🔄 Actualizada interacción a {new_entry_pair.version_set}: {row.compound_name} <-> {row.protein_name}")
                    else:
                        append_task_message(task_id, f"🧬 Nueva interacción registrada: {row.compound_name} <-> {row.protein_name}")
                    # Aquí puedes mandar el mensaje de "Versión X creada" al task_id
                    # Lista de campos opcionales a verificar

                    if pdbqt_file_protein and path_pdb and path_pdbqt:
                        append_task_message(task_id, f"✨🧬 Ejecutando Docking Molecular para interacción: {row.compound_name} <-> {row.protein_name}")

                        path_sdf, path_log = run_smina_docking(
                            path_pdbqt_obp=pdbqt_file_protein,
                            path_pdbqt_voc=path_pdbqt,
                            path_pdb_voc=path_pdb,
                            protein_name=protein.name,
                            voc_id=voc.id
                        )
                        if path_sdf and path_log:
                            created_files.append(path_sdf)
                            created_files.append(path_log)

                            print("Exito al crear los archivos de smina docking")
                            append_task_message(task_id, f"✨🧬✅ Exito en Docking Molecular para interacción: {row.compound_name} <-> {row.protein_name}")

                            desc_sdf = extract_sdf_descriptors(
                                sdf_path=path_sdf,
                                protein_id=protein.name,
                                voc_id=voc.id
                            )

                            log_data = extract_smina_log_data(
                                log_path=path_log,
                                protein_id=protein.name,
                                voc_id=voc.id
                            )

                            # ✅ Verificar antes de mergear
                            if desc_sdf is None or log_data is None:
                                append_task_message(task_id, f"⚠️ No se pudieron extraer descriptores de docking para {row.compound_name} <-> {row.protein_name}, se omite SminaTrainingPair.")
                            else:

                                final_vector_smina_descriptor = {**desc_sdf, **log_data}

                                final_vector_smina_descriptor = clean_nan(final_vector_smina_descriptor)

                                new_extry_smina = SminaTrainingPair(
                                    user_id=user_id,
                                    protein_id=protein.id,
                                    voc_id=voc.id,
                                    training_pair_id=new_entry_pair.id,
                                    feature_set=SMINA_FEATURE_SET, 
                                    features=final_vector_smina_descriptor
                                    # npn_concentration=npn,
                                    # ic50=ic50,
                                )

                                db.add(new_extry_smina)

                                append_task_message(task_id, f"✨🧬 Guardando Docking Molecular para interacción: {row.compound_name} <-> {row.protein_name}")
                        else:
                            append_task_message(task_id, f"⚠️ Docking falló para {row.compound_name} <-> {row.protein_name}, se omite.")


                    datos_newa = [
                        # ("npn", row.npn),
                        # ("ic50", row.ic50),
                        ("affinity", affinity)
                    ]

                    for nombre_col, valor in datos_newa:
                        # Solo registramos si el valor no es None o string vacío
                        # if valor not in [None, "", 0]: 
                        if not pd.isna(valor) and valor not in ["", 0]:
                            log_cambio = ChangeDataTrainingPairs(
                                user_id=user_id,
                                training_pair_id=new_entry_pair.id,
                                column_name=nombre_col,
                                old_value=None,
                                new_value=valor,
                                # is_new=True,
                                date_edit=datetime.now(chile_tz)
                            )
                            db.add(log_cambio)
                else:
                    # Opcional: Mandar mensaje al task_id diciendo que ya existía
                    append_task_message(task_id, f"⛔ La interacción de {row.compound_name} <-> {row.protein_name} ya existe con los mismos datos, se omite.")

                # Solo avisamos la versión si es algo especial (v2, v3...) para no saturar
                # if new_entry_pair.version_set != "v1":
                #     append_task_message(task_id, f"🔄 Actualizada interacción a {new_entry_pair.version_set}: {row.compound_name} <-> {row.protein_name}")

            except (InterruptedError, Exception) as e:
                db.rollback()
                
                # 🔥 LIMPIEZA DE ARCHIVOS FÍSICOS
                append_task_message(task_id, f"🧹 Limpiando archivos temporales ({len(created_files)} archivos)...")
                for file_path in created_files:
                    try:
                        if os.path.exists(file_path):
                            os.remove(file_path)
                    except Exception as err:
                        print(f"No se pudo borrar {file_path}: {err}")
                
                if isinstance(e, InterruptedError):
                    update_task(task_id, status="cancelled", alert="⛔ Proceso cancelado y archivos borrados.")
                else:
                    fail_task(task_id, e)
                    append_task_message(task_id, f"❌ ERROR EN LA INGESTA (Fila {i}): {str(e)}")
                    raise e

        db.commit()
        delete_pdb_clean()
        # return inserted
        # Mensajes Finales
        append_task_message(task_id, "✅✅ Ingreso de datos Finalizado ✅✅")
        append_task_message(task_id, f"⭐ Resumen: VOCs: {inserted['vocs']} | Proteínas: {inserted['proteins']} | Interacciones: {inserted['pairs']}")
        update_task(task_id, status="completed", alert="Carga de datos exitosa", progress=100)

    # except (InterruptedError, Exception) as e:
    #     db.rollback()
    #
    #     # 🔥 LIMPIEZA DE ARCHIVOS FÍSICOS
    #     append_task_message(task_id, f"🧹 Limpiando archivos temporales ({len(created_files)} archivos)...")
    #     for file_path in created_files:
    #         try:
    #             if os.path.exists(file_path):
    #                 os.remove(file_path)
    #         except Exception as err:
    #             print(f"No se pudo borrar {file_path}: {err}")
    #
    #     if isinstance(e, InterruptedError):
    #         update_task(task_id, status="cancelled", alert="⛔ Proceso cancelado y archivos borrados.")
    #     else:
    #         fail_task(task_id, e)
    #         append_task_message(task_id, f"❌ ERROR EN LA INGESTA (Fila {i}): {str(e)}")
    #         raise e

    # except Exception as e:
    #     db.rollback()
    #     fail_task(task_id, e) # Usando tu función de fail_task
    #     append_task_message(task_id, f"❌ ERROR EN LA INGESTA (Fila {i}): {str(e)}")
    #     raise e

    finally:
        db.close()


def ingest_interaction(
    compound_name: str,
    protein_name: str,
    smile: str,
    sequence: str,
    # npn: float,
    # kd: float,
    # ic50: float,
    affinity: float,
    user_id,
    task_id: str
):

    db: Session = SessionLocal()
    # pipeline_protein = ProteinPipeline(use_api=True)
    # total_rows = len(df) # Obtenemos el total antes del for

    # 📝 Rastro de archivos creados para limpieza en caso de fallo
    created_files = []

    inserted = {
        "vocs": 0, "proteins": 0, "pairs": 0
    }

    # Mensaje inicial de carga
    append_task_message(task_id, f"⚒️🚀📥 Iniciando ingesta")
    update_task(task_id, status="running", progress=1) # Asumiendo que tienes un campo progress

    try:
       

        # =====================
        # VOC
        # =====================
     

        voc = db.query(VOC).filter(VOC.name == compound_name).first()

        if not voc:
            if not smile:
                raise ValueError(f"SMILES vacío para {compound_name}")

            voc_id_new = (db.query(func.count(VOC.id)).scalar() or 0) + 1

            smile = "".join(smile.split()).upper()
            
            # 2. Generar archivos físicamente y obtener RUTAS
            path_pdb = convert_smile_to_pdb(smile, voc_id_new)
            print(path_pdb)
            if path_pdb:
                path_mol2 = convert_pdb_to_mol2(path_pdb, voc_id_new)
                path_pdbqt = convert_pdb_to_pdbqt(path_pdb, voc_id_new) # Corregido error de conversión

                # VALIDACIÓN DE SEGURIDAD
                if path_mol2 and path_pdbqt:
                    # Registrar para borrar si algo sale mal
                    for path in [path_pdb, path_mol2, path_pdbqt]:
                        if path: created_files.append(path)

                    # 3. Crear registro en DB con las rutas obtenidas
                    voc = VOC(
                        user_id=user_id,
                        name=compound_name,
                        smile=smile,
                        source_pdb=path_pdb,
                        source_mol2=path_mol2,
                        source_pdbqt=path_pdbqt
                    )
                    db.add(voc)
                    db.flush()
                    update_task(task_id, progress=15)

                    # change_voc_new = ChangeDataVOC(
                    #     user_id=user_id,
                    #     voc_id=voc.id,
                    #     column_name="new_voc",
                    #     old_value=None,
                    #     new_value=None,
                    #     is_new=True,
                    #     date_edit=datetime.now(chile_tz)
                    # )
                    #
                    # db.add(change_voc_new)

                    inserted["vocs"] += 1
                else:
                    raise ValueError(f"Fallo en conversión 3D para el VOC: {compound_name}")
            else:
                raise ValueError(f"No se pudo generar el PDB base para el VOC: {compound_name}")

            voc_desc = generate_voc_features(smile)
            voc_desc = pd.to_numeric(voc_desc, errors='coerce')
            db.add(VOCFeatures(
                user_id=user_id,
                voc_id=voc.id,
                feature_set=VOC_FEATURE_SET,
                features=voc_desc
            ))
            # Mensaje de creación de nuevo compuesto
            append_task_message(task_id, f"✨ Nuevo compuesto registrado: {compound_name}")

        update_task(task_id, progress=33)
        # =====================
        # PROTEIN
        # =====================

        protein = db.query(Protein).filter(Protein.name == protein_name).first()

        if not protein:
            if not sequence:
                raise ValueError(f"SEQUEMCE vacío para {protein_name}")


            sequence = "".join(sequence.split()).upper()

            pdb_file_protein = convert_sequence_to_pdb(sequence, protein_name)

            if pdb_file_protein:
                pdbqt_file_protein = convert_protein_to_pdbqt(pdb_file_protein)
                
                # VALIDACIÓN ANTES DE INSERTAR
                if pdbqt_file_protein:
                    created_files.append(pdb_file_protein)
                    created_files.append(pdbqt_file_protein)

                    protein = Protein(
                        user_id=user_id,
                        name=protein_name,
                        sequence=sequence,
                        # kd_npn=kd,
                        source_pdb=pdb_file_protein,
                        source_pdbqt=pdbqt_file_protein # Ya no será None
                    )
                    db.add(protein)
                    db.flush()
                    update_task(task_id, progress=45)

                    # change_protein_new = ChangeDataProtein(
                    #     user_id=user_id,
                    #     protein_id=protein.id,
                    #     column_name="new_protein",
                    #     old_value=None,
                    #     new_value=kd,
                    #     is_new=True,
                    #     date_edit=datetime.now(chile_tz)
                    # )
                    #
                    # db.add(change_protein_new)

                    # db.flush()
                    inserted["proteins"] += 1
                else:
                    # Si falló la conversión a PDBQT, lanzamos error para que el rollback limpie el PDB
                    raise ValueError(f"No se pudo generar el PDBQT para {protein_name}")

            prot_desc = generate_protein_features(sequence)
            db.add(ProteinFeatures(
                user_id=user_id,
                protein_id=protein.id,
                feature_set=PROTEIN_FEATURE_SET, 
                features=prot_desc
            ))
            # Mensaje de creación de nueva proteína
            append_task_message(task_id, f"🧬 Nueva proteína registrada: {protein_name}")


        update_task(task_id, progress=66)

        # =====================
        # TRAINING PAIR
        # =====================

        new_entry_pair = insert_interaction(
            db, 
            task_id,
            user_id,
            protein.id, 
            voc.id, 
            # npn,
            # ic50, 
            affinity
        )
        
        # SOLO agregamos a la DB si la función devolvió una versión nueva
        if new_entry_pair:
            db.add(new_entry_pair)
            db.flush()
            inserted["pairs"] += 1

            if new_entry_pair.version_set != "v1":
                append_task_message(task_id, f"🔄 Actualizada interacción a {new_entry_pair.version_set}: {compound_name} <-> {protein_name}")

            # new_extry_smina = SminaTrainingPair(
            #     user_id=user_id,
            #     protein_id=protein.id,
            #     voc_id=voc.id,
            #     training_pair_id=new_entry_pair.id,
            #     feature_set=PROTEIN_FEATURE_SET, 
            #     features=prot_desc
            #     # npn_concentration=npn,
            #     # ic50=ic50,
            # )

            # Aquí puedes mandar el mensaje de "Versión X creada" al task_id
            # Lista de campos opcionales a verificar
            datos_newa = [
                # ("npn", npn),
                # ("ic50", ic50),
                ("affinity", affinity)
            ]
            update_task(task_id, progress=80)

            for nombre_col, valor in datos_newa:
                # Solo registramos si el valor no es None o string vacío
                # if valor not in [None, "", 0]: 
                if not pd.isna(valor) and valor not in ["", 0]:
                    log_cambio = ChangeDataTrainingPairs(
                        user_id=user_id,
                        training_pair_id=new_entry_pair.id,
                        column_name=nombre_col,
                        old_value=None,
                        new_value=valor,
                        # is_new=True,
                        date_edit=datetime.now(chile_tz)
                    )
                    db.add(log_cambio)
        else:
            # Opcional: Mandar mensaje al task_id diciendo que ya existía
            append_task_message(task_id, f"⛔ La interacción de {compound_name} <-> {protein_name} ya existe con los mismos datos, se omite.")

        



        update_task(task_id, progress=96)
        # Solo avisamos la versión si es algo especial (v2, v3...) para no saturar
        

        db.commit()
        delete_pdb_clean()
        # return inserted
        # Mensajes Finales
        append_task_message(task_id, "✅✅ Ingreso de datos Finalizado ✅✅")
        # append_task_message(task_id, f"⭐ Resumen: VOCs: {inserted['vocs']} | Proteínas: {inserted['proteins']} | Interacciones: {inserted['pairs']}")
        update_task(task_id, status="completed", alert="Carga de datos exitosa", progress=100)

    except (InterruptedError, Exception) as e:
        db.rollback()
        
        # 🔥 LIMPIEZA DE ARCHIVOS FÍSICOS
        append_task_message(task_id, f"🧹 Limpiando archivos temporales ({len(created_files)} archivos)...")
        for file_path in created_files:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
            except Exception as err:
                print(f"No se pudo borrar {file_path}: {err}")
        
        if isinstance(e, InterruptedError):
            update_task(task_id, status="cancelled", alert="⛔ Proceso cancelado y archivos borrados.")
        else:
            fail_task(task_id, e)
            append_task_message(task_id, f"❌ ERROR EN LA INGESTA: {str(e)}")
            raise e

    # except Exception as e:
    #     db.rollback()
    #     fail_task(task_id, e) # Usando tu función de fail_task
    #     append_task_message(task_id, f"❌ ERROR EN LA INGESTA (Fila {i}): {str(e)}")
    #     raise e

    finally:
        db.close()

# def insert_interaction(session, task_id, user_id, p_id, v_id, npn, ic50, aff_value):
def insert_interaction(session, task_id, user_id, p_id, v_id, aff_value):
    # 1. Buscamos la última versión completa (no solo el número)
    session.expire_all() 

    # Buscamos la última versión real
    last_interaction = (
        session.query(TrainingPair)
        .filter_by(protein_id=p_id, voc_id=v_id)
        .order_by(desc(TrainingPair.version_set))
        .first()
    )

    if last_interaction:
        # REDONDEO ESTRICTO: Para evitar el problema de 1.39 vs 1.39000001
        db_aff = round(float(last_interaction.affinity), 2)
        new_aff = round(float(aff_value), 2)

        if db_aff == new_aff:
            append_task_message(task_id, f"⚠️ Salteando: Interacción idéntica ya existe en id {last_interaction.id} con {last_interaction.version_set}")
            return None

        import re
        match = re.search(r'v(\d+)', last_interaction.version_set)
        current_num = int(match.group(1)) if match else 1
        new_version = f"v{current_num + 1}"
    else:
        new_version = "v1"

    # 4. Creamos la nueva entrada
    new_entry = TrainingPair(
        user_id=user_id,
        protein_id=p_id,
        voc_id=v_id,
        # npn_concentration=npn,
        # ic50=ic50,
        affinity=aff_value,
        version_set=new_version
    )

    
    return new_entry


def clean_nan(obj):
    """Reemplaza NaN e Inf por None recursivamente en dicts/listas."""
    if isinstance(obj, dict):
        return {k: clean_nan(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [clean_nan(v) for v in obj]
    elif isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        return None
    return obj
