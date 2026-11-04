from sqlalchemy import func, literal, desc, select, cast, Integer, String, or_, text
from sqlalchemy.orm import Session
from app.db.database import SessionLocal
from app.db.database import get_db
from app.db.models import (
    User,
    VOC,
    VOCiOBPdb,
    Protein,
    TrainingPair,
    VOCFeatures,
    VOCFeaturesMordred,
    ProteinFeatures,
    TrainingPair,
    SminaTrainingPair,
    SminaDescriptorsPair,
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
import time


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




def ingest_dataset(df, user_id, task_id: str, filepath):

    db: Session = SessionLocal()
    total_rows = len(df)

    inserted = {"vocs": 0, "proteins": 0, "pairs": 0, "update": 0}
    errors = 0

    avg_time = 0.0
    time_index = 0.0
    promedio_time = 0.0
    time_estimed = 0.0
    time_restard = 0.0

    created_files_global = []
    created_voc_ids = []
    created_protein_ids = []
    created_smina_desc_ids = []
    created_pair_ids = []

    append_task_message(task_id, f"⚒️🚀📥 Starting intake. Total rows: {total_rows}")
    update_task(task_id, status="running", progress=0)

    try:
        for i, row in enumerate(df.itertuples(index=False), 1):

            created_files = []  # 🔥 ahora es por fila

            try:
                start_time = time.time()
                progress = int((i / total_rows) * 100)
                # 🛑 Cancelación GLOBAL
                if is_task_cancelled(task_id):
                    raise InterruptedError("Cancelled by the user")

                append_task_message(task_id, f"{'=' * 20}📥 Processing row {i}/{total_rows} {'=' * 20}")
                update_task(
                    task_id,
                    progress=progress,
                    times=f"⌛⏱️ Average Time = {promedio_time} | Estimated Time = {time_estimed} | Time Remaining = {time_restard}⏱️⌛",
                    message=f"📥 Processing row {i}/{total_rows} | ❇️ Success: {inserted['pairs']} | 🔄 Updates: {inserted['update']} | ⚠️ Errors: {errors}"
                )

                # =====================
                # 🔥 EXTRACCIÓN Y LIMPIEZA SEGURA
                # =====================
                # Convertimos a string y limpiamos SOLO si es texto. 
                # Si es NaN o número, lo manejamos con cuidado.

                compound_name = str(row.compound_name).strip() if pd.notna(row.compound_name) else ""
                protein_name = str(row.protein_name).strip() if pd.notna(row.protein_name) else ""
                specie_name = str(row.specie_name).strip() if pd.notna(row.specie_name) else ""
                smile = str(row.smile).strip() if pd.notna(row.smile) else ""
                sequence = str(row.sequence).strip() if pd.notna(row.sequence) else ""

                # =====================
                # 🔥 VALIDACIÓN AFINIDAD
                # =====================
                #affinity = row.affinity
                #ic50 = row.ic50 if hasattr(row, "ic50") else 0
                    
                # Para los numéricos, usamos pd.to_numeric para asegurar que sean floats y no strings
                affinity = pd.to_numeric(row.affinity, errors='coerce')
                ic50 = pd.to_numeric(getattr(row, "ic50", 0), errors='coerce')

                if pd.isna(affinity) or not (0 < affinity < 10000):
                    append_task_message(task_id, f"⚠️ Row {i}: invalid affinity ({affinity}) in interaction {compound_name} <-> {protein_name}, omitted.")
                    continue

                # =====================
                # VOC
                # =====================
                # voc = db.query(VOC).filter(VOC.name == row.compound_name).first()


                voc = find_by_name_or_smile(db, VOC, compound_name, smile)

                if not voc:
                    # Busca en la tabla secundaria
                    compound_ref = find_by_name_or_smile(db, VOCiOBPdb, compound_name, smile)
                    
                    if compound_ref:
                        # ✅ Encontrado en tabla secundaria → usar sus datos para crear VOC
                        smile = "".join(compound_ref.smile.split()).upper()  # usar SMILE de la referencia
                        
                        voc_id_new = (db.query(func.count(VOC.id)).scalar() or 0) + 1

                        path_pdb = convert_smile_to_pdb(smile, voc_id_new)
                        if not path_pdb:
                            raise ValueError(f"PDB could not be generated for {compound_name}")

                        path_mol2 = convert_pdb_to_mol2(path_pdb, voc_id_new)
                        path_pdbqt = convert_pdb_to_pdbqt(path_pdb, voc_id_new)

                        if not path_mol2 or not path_pdbqt:
                            raise ValueError(f"3D VOC conversion error: {compound_name}")
                        
                        created_files.extend([path_pdb, path_mol2, path_pdbqt])
                        created_files_global.extend(created_files)
                        
                        voc = VOC(
                            user_id=user_id,
                            name=compound_ref.name,  # usar nombre canónico de la referencia
                            smile=smile,
                            obps=compound_ref.obps,
                            molecular_formula=compound_ref.molecular_formula,
                            source_pdb=path_pdb,
                            source_mol2=path_mol2,
                            source_pdbqt=path_pdbqt
                        )
                        db.add(voc)
                        db.flush()
                        append_task_message(task_id, f"🔄✨ New compound registered from reference: {compound_ref.name}")

                    else:
                        # ❌ No está en ninguna tabla → crear desde cero con SMILES del excel
                        if not row.smile:
                            raise ValueError(f"Empty Smiles for {compound_name}")
                        
                        smile = "".join(smile.split()).upper()
                        voc_id_new = (db.query(func.count(VOC.id)).scalar() or 0) + 1

                        path_pdb = convert_smile_to_pdb(smile, voc_id_new)
                        if not path_pdb:
                            raise ValueError(f"PDB could not be generated for {compound_name}")

                        path_mol2 = convert_pdb_to_mol2(path_pdb, voc_id_new)
                        path_pdbqt = convert_pdb_to_pdbqt(path_pdb, voc_id_new)
                        if not path_mol2 or not path_pdbqt:
                            raise ValueError(f"3D VOC conversion error: {compound_name}")
                        
                        created_files.extend([path_pdb, path_mol2, path_pdbqt])
                        created_files_global.extend(created_files)
                        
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
                        # append_task_message(task_id, f"✨ Nuevo compuesto registrado desde cero: {row.compound_name}")
                        append_task_message(task_id, f"❇️✨ New compound registered: {compound_name}")

                    # Esto se ejecuta tanto si vino de referencia como si fue desde cero
                    if voc.id not in [v for v in created_voc_ids]:  # evitar duplicar logs
                        change_voc_new = ChangeDataVOC(
                            user_id=user_id,
                            voc_id=voc.id,
                            column_name="new_voc",
                            old_value=None,
                            new_value=None,
                            date_edit=datetime.now(chile_tz)
                        )
                        db.add(change_voc_new)
                        inserted["vocs"] += 1

                        voc_desc = generate_voc_features(smile)
                        voc_desc = pd.to_numeric(voc_desc, errors='coerce')
                        db.add(VOCFeatures(
                            user_id=user_id,
                            voc_id=voc.id,
                            feature_set=VOC_FEATURE_SET,
                            features=clean_nan(voc_desc.to_dict() if hasattr(voc_desc, 'to_dict') else dict(voc_desc))
                        ))
                        voc_desc_mordred = generate_voc_features_mordred(smile)
                        voc_desc_mordred = pd.to_numeric(voc_desc_mordred, errors='coerce')
                        db.add(VOCFeaturesMordred(
                            user_id=user_id,
                            voc_id=voc.id,
                            feature_set=MORDRED_FEATURE_SET,
                            features=clean_nan(voc_desc_mordred.to_dict() if hasattr(voc_desc_mordred, 'to_dict') else dict(voc_desc_mordred))
                        ))
                        created_voc_ids.append(voc.id)

                        # bulk_docking_new_voc(db, voc, task_id, user_id,
                        #     created_files=created_files,
                        #     created_smina_desc_ids=created_smina_desc_ids,
                        #     created_files_global=created_files_global
                        # )

                path_pdb = voc.source_pdb
                path_pdbqt = voc.source_pdbqt

                # =====================
                # PROTEIN
                # =====================
                protein = db.query(Protein).filter(Protein.name == protein_name).first()

                if not protein:
                    if not row.sequence:
                        raise ValueError(f"Empty Sequence for protein {protein_name}")

                    sequence = "".join(sequence.split()).upper()

                    pdb_file = convert_sequence_to_pdb(sequence, protein_name)
                    if not pdb_file:
                        raise ValueError(f"PDB could not be generated for protein {protein_name}")

                    pdbqt_file = convert_protein_to_pdbqt(pdb_file)
                    if not pdbqt_file:
                        raise ValueError(f"PDBQT conversion error for protein {protein_name}")

                    created_files.extend([pdb_file, pdbqt_file])
                    created_files_global.extend(created_files)

                    protein = Protein(
                        user_id=user_id,
                        name=protein_name,
                        species=specie_name,
                        sequence=sequence,
                        source_pdb=pdb_file,
                        source_pdbqt=pdbqt_file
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

                    prot_desc = generate_protein_features(sequence)
                    prot_desc = pd.to_numeric(prot_desc, errors='coerce')

                    db.add(ProteinFeatures(
                        user_id=user_id,
                        protein_id=protein.id,
                        feature_set=PROTEIN_FEATURE_SET,
                        features=clean_nan(prot_desc.to_dict() if hasattr(prot_desc, 'to_dict') else dict(prot_desc))
                    ))
                    created_protein_ids.append(protein.id)
                    append_task_message(task_id, f"🧬 New protein registered: {protein_name}")

                    # bulk_docking_new_protein(db, protein, task_id, user_id,
                    #     created_files=created_files,
                    #     created_smina_desc_ids=created_smina_desc_ids,
                    #     created_files_global=created_files_global
                    # )

                pdbqt_file_protein = protein.source_pdbqt

                # =====================
                # TRAINING PAIR
                # =====================
                new_pair = insert_interaction(
                    db,
                    task_id,
                    user_id,
                    protein.id,
                    voc.id,
                    ic50,
                    affinity
                )

                if new_pair:
                    db.add(new_pair)
                    db.flush()

                    created_pair_ids.append(new_pair.id)
                    # inserted["pairs"] += 1


                    if new_pair.version_set != "v1":
                        append_task_message(task_id, f"🔄 Updated interaction to {new_pair.version_set}: {compound_name} <-> {protein_name}")
                        inserted["update"] += 1
                    else:
                        append_task_message(task_id, f"✨🧬 New interaction recorded: {compound_name} <-> {protein_name}")
                        inserted["pairs"] += 1

                    datos_newa = [
                        # ("npn", row.npn),
                        ("ic50", ic50),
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
                                training_pair_id=new_pair.id,
                                column_name=nombre_col,
                                old_value=None,
                                new_value=valor,
                                # is_new=True,
                                date_edit=datetime.now(chile_tz)
                            )
                            db.add(log_cambio)


                    # =====================
                    # SMINA
                    # =====================
                    if pdbqt_file_protein and path_pdb and path_pdbqt:

                        path_sdf, path_log = run_smina_docking(
                            path_pdbqt_obp=pdbqt_file_protein,
                            path_pdbqt_voc=path_pdbqt,
                            path_pdb_voc=path_pdb,
                            protein_name=protein.name,
                            voc_id=voc.id
                        )

                        if path_sdf and path_log:
                            created_files.extend([path_sdf, path_log])
                            created_files_global.extend(created_files)
                            append_task_message(task_id, f"✨🧬✅ Success in Molecular Docking for Interaction: {compound_name} <-> {protein_name}")

                            desc_sdf = extract_sdf_descriptors(path_sdf, protein.name, voc.id)
                            log_data = extract_smina_log_data(path_log, protein.name, voc.id)

                            if desc_sdf and log_data:
                                db.add(SminaTrainingPair(
                                    user_id=user_id,
                                    protein_id=protein.id,
                                    voc_id=voc.id,
                                    training_pair_id=new_pair.id,
                                    feature_set=SMINA_FEATURE_SET,
                                    features=clean_nan({**desc_sdf, **log_data})
                                ))
                                append_task_message(task_id, f"✨🧬🗂️ Saving Molecular Docking for interaction: {compound_name} <-> {protein_name}")
                            else:
                                append_task_message(task_id, f"⚠️ Getting Descriptors Docking failed for {compound_name} <-> {protein_name}, skipped.")
                        else:
                            append_task_message(task_id, f"⚠️ Docking failed for {compound_name} <-> {protein_name}, omitted.")
                    else:

                        append_task_message(task_id, f"⚠️ The .pdb and .pdbqt files for {compound_name} <-> {protein_name} could not be found, Docking is skipped.")
                else:
                    # Opcional: Mandar mensaje al task_id diciendo que ya existía
                    append_task_message(task_id, f"⛔ The interaction of {compound_name} <-> {protein_name} already exists with the same data, it is omitted.")

                # 🔥 commit por fila
                db.commit()

                end_time = time.time()

                index_time = end_time - start_time

                avg_time += (index_time - avg_time) / i

                time_index = seconds_to_hms_clean(index_time)
                promedio_time = seconds_to_hms_clean(avg_time)
                time_estimed = seconds_to_hms_clean(estimated_total_time(avg_time, i))
                time_restard = seconds_to_hms_clean(estimated_remaining_time(total_rows, i, avg_time))


                update_task(
                    task_id,
                    progress=progress,
                    times=f"⌛⏱️ Average Time = {promedio_time} | Estimated Time = {time_estimed} | Time Remaining = {time_restard}⏱️⌛",
                    # message=f"🔍 Trial {current_trial}/{self.n_trials}🔍 - Score: {metrics['r2']:.4f}"
                )


            # except Exception as e:
            #     db.rollback()
            #     errors += 1
            #
            #     append_task_message(task_id, f"❌ Error en fila {i}: {str(e)}")
            #
            #     # limpiar archivos SOLO de esta fila
            #     for f in created_files:
            #         try:
            #             if os.path.exists(f):
            #                 os.remove(f)
            #         except:
            #             pass
            #
            #     continue

            # === MODIFICACIÓN CRÍTICA AQUÍ ===
            except (InterruptedError, Exception) as e:
                # 1. Verificamos si es una CANCELACIÓN
                if isinstance(e, InterruptedError):
                    # Si es cancelación, RE-LANZAMOS EL ERROR para que 
                    # rompa el bucle 'for' y vaya al except externo.
                    raise e 

                # 2. Si es un ERROR DE DATOS (normal), hacemos rollback por fila y seguimos
                db.rollback()
                errors += 1
                append_task_message(task_id, f"❌ Row error {i}: {str(e)}")

                # Limpieza de archivos de la fila fallida
                for f in created_files:
                    try:
                        if os.path.exists(f): os.remove(f)
                    except: pass
                
                continue # Sigue con la siguiente fila

        # =====================
        # FINAL
        # =====================
        append_task_message(task_id, f"{'=' * 20} ✅ Ingestion completed {'=' * 20}")
        append_task_message(task_id, f"⭐ VOCs: {inserted['vocs']} | Proteins: {inserted['proteins']} | Interactions: {inserted['pairs']} | Updated: {inserted['update']}")
        append_task_message(task_id, f"⚠️ Errors: {errors}")
        
        update_task(
            task_id,
            status="completed",
            progress=100,
            times=f"⌛⏱️ Average Time = {promedio_time} | Estimated Time = {time_estimed} | Time Remaining = {time_restard}⏱️⌛",
            message=f"📥 Processing row {i}/{total_rows} | ❇️ Success: {inserted['pairs']} | 🔄 Updates: {inserted['update']} | ⚠️ Errors: {errors}"
        )

    except InterruptedError as e:
        db.rollback()

        append_task_message(task_id, "🧹 Cancellation detected, clearing data...")

        # 🔥 BORRAR DB (orden importa por FK)
        for pair_id in created_pair_ids:
            db.query(SminaTrainingPair).filter(SminaTrainingPair.training_pair_id == pair_id).delete()
            db.query(ChangeDataTrainingPairs).filter(ChangeDataTrainingPairs.training_pair_id == pair_id).delete()
            db.query(TrainingPair).filter(TrainingPair.id == pair_id).delete()

        for protein_id in created_protein_ids:
            db.query(ProteinFeatures).filter(ProteinFeatures.protein_id == protein_id).delete()
            db.query(ChangeDataProtein).filter(ChangeDataProtein.protein_id == protein_id).delete()
            db.query(Protein).filter(Protein.id == protein_id).delete()

        for voc_id in created_voc_ids:
            db.query(VOCFeaturesMordred).filter(VOCFeaturesMordred.voc_id == voc_id).delete()
            db.query(VOCFeatures).filter(VOCFeatures.voc_id == voc_id).delete()
            db.query(ChangeDataVOC).filter(ChangeDataVOC.voc_id == voc_id).delete()
            db.query(VOC).filter(VOC.id == voc_id).delete()

        for id in created_smina_desc_ids:
            db.query(SminaDescriptorsPair).filter(SminaDescriptorsPair.id == id).delete()
            # db.query(VOCFeatures).filter(VOCFeatures.voc_id == voc_id).delete()
            # db.query(ChangeDataVOC).filter(ChangeDataVOC.voc_id == voc_id).delete()
            # db.query(VOC).filter(VOC.id == voc_id).delete()

        db.commit()

        # 🔥 BORRAR ARCHIVOS
        for file_path in created_files_global:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
            except Exception as err:
                print(f"It could not be deleted {file_path}: {err}")

        append_task_message(task_id, "🧹⛔ Process cancelled and completely cleaned....")
        update_task(task_id, status="cancelled", alert="⛔ Process cancelled and completely cleaned.")
        db.close()
        fail_task(task_id, e)

    finally:
        db.close()
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
                print(f"File deleted: {filepath}")
            except Exception as e:
                print(f"Error deleting file: {e}")






def ingest_interaction(
    compound_name: str,
    protein_name: str,
    specie_name: str,
    smile: str,
    sequence: str,
    # npn: float,
    # kd: float,
    ic50: float,
    affinity: float,
    user_id,
    task_id: str
):

    db: Session = SessionLocal()
    # pipeline_protein = ProteinPipeline(use_api=True)
    # total_rows = len(df) # Obtenemos el total antes del for

    # 📝 Rastro de archivos creados para limpieza en caso de fallo
    created_files = []
    created_smina_desc_ids = []

    inserted = {
        "vocs": 0, "proteins": 0, "pairs": 0
    }

    # Mensaje inicial de carga
    append_task_message(task_id, f"⚒️🚀📥 Starting intake")
    update_task(task_id, status="running", progress=1) # Asumiendo que tienes un campo progress

    try:
       

        # =====================
        # VOC
        # =====================
     
        # affinity = row.affinity
        ic50 = ic50 if ic50 else 0

        if pd.isna(affinity) or not (0 < affinity < 10000):
            # append_task_message(task_id, f"⚠️ afinidad inválida ({affinity}).")
            raise ValueError(f"⚠️ Invalid affinity ({affinity})")

        voc = find_by_name_or_smile(db, VOC, compound_name, smile)

        if not voc:
            # Busca en la tabla secundaria
            compound_ref = find_by_name_or_smile(db, VOCiOBPdb, compound_name, smile)
            
            if compound_ref:
                # ✅ Encontrado en tabla secundaria → usar sus datos para crear VOC
                smile = "".join(compound_ref.smile.split()).upper()  # usar SMILE de la referencia
                
                voc_id_new = (db.query(func.count(VOC.id)).scalar() or 0) + 1

                path_pdb = convert_smile_to_pdb(smile, voc_id_new)
                if not path_pdb:
                    raise ValueError(f"PDB could not be generated for {compound_name}")

                path_mol2 = convert_pdb_to_mol2(path_pdb, voc_id_new)
                path_pdbqt = convert_pdb_to_pdbqt(path_pdb, voc_id_new)

                if not path_mol2 or not path_pdbqt:
                    raise ValueError(f"3D VOC conversion error: {compound_name}")
                
                created_files.extend([path_pdb, path_mol2, path_pdbqt])
                # created_files_global.extend(created_files)
                
                voc = VOC(
                    user_id=user_id,
                    name=compound_ref.name,  # usar nombre canónico de la referencia
                    smile=smile,
                    obps=compound_ref.obps,
                    molecular_formula=compound_ref.molecular_formula,
                    source_pdb=path_pdb,
                    source_mol2=path_mol2,
                    source_pdbqt=path_pdbqt
                )
                db.add(voc)
                db.flush()
                append_task_message(task_id, f"🔄✨ New compound registered from reference: {compound_ref.name}")

            else:
                # ❌ No está en ninguna tabla → crear desde cero con SMILES del excel
                if not smile:
                    raise ValueError(f"Empty Smiles for {compound_name}")
                
                smile = "".join(smile.split()).upper()
                voc_id_new = (db.query(func.count(VOC.id)).scalar() or 0) + 1

                path_pdb = convert_smile_to_pdb(smile, voc_id_new)
                if not path_pdb:
                    raise ValueError(f"PDB could not be generated for {compound_name}")

                path_mol2 = convert_pdb_to_mol2(path_pdb, voc_id_new)
                path_pdbqt = convert_pdb_to_pdbqt(path_pdb, voc_id_new)
                if not path_mol2 or not path_pdbqt:
                    raise ValueError(f"3D VOC conversion error: {compound_name}")
                
                created_files.extend([path_pdb, path_mol2, path_pdbqt])
                # created_files_global.extend(created_files)
                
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
                # append_task_message(task_id, f"✨ Nuevo compuesto registrado desde cero: {row.compound_name}")
                append_task_message(task_id, f"❇️✨ New compound registered: {compound_name}")

            # Esto se ejecuta tanto si vino de referencia como si fue desde cero
            # if voc.id not in [v for v in created_voc_ids]:  # evitar duplicar logs
            change_voc_new = ChangeDataVOC(
                user_id=user_id,
                voc_id=voc.id,
                column_name="new_voc",
                old_value=None,
                new_value=None,
                date_edit=datetime.now(chile_tz)
            )
            db.add(change_voc_new)
            inserted["vocs"] += 1

            voc_desc = generate_voc_features(smile)
            voc_desc = pd.to_numeric(voc_desc, errors='coerce')
            db.add(VOCFeatures(
                user_id=user_id,
                voc_id=voc.id,
                feature_set=VOC_FEATURE_SET,
                features=clean_nan(voc_desc.to_dict() if hasattr(voc_desc, 'to_dict') else dict(voc_desc))
            ))
            voc_desc_mordred = generate_voc_features_mordred(smile)
            voc_desc_mordred = pd.to_numeric(voc_desc_mordred, errors='coerce')
            db.add(VOCFeaturesMordred(
                user_id=user_id,
                voc_id=voc.id,
                feature_set=MORDRED_FEATURE_SET,
                features=clean_nan(voc_desc_mordred.to_dict() if hasattr(voc_desc_mordred, 'to_dict') else dict(voc_desc_mordred))
            ))
            # created_voc_ids.append(voc.id)
            # bulk_docking_new_voc(db, voc, task_id, user_id, created_smina_desc_ids=created_smina_desc_ids, created_files=created_files)

        path_pdb = voc.source_pdb
        path_pdbqt = voc.source_pdbqt


        update_task(task_id, progress=33)
        # =====================
        # PROTEIN
        # =====================

        protein = db.query(Protein).filter(Protein.name == protein_name).first()

        if not protein:
            if not sequence:
                raise ValueError(f"Empty Sequence for {protein_name}")


            sequence = "".join(sequence.split()).upper()

            pdb_file_protein = convert_sequence_to_pdb(sequence, protein_name)

            if pdb_file_protein:
                pdbqt_file_protein = convert_protein_to_pdbqt(pdb_file_protein)
                
                # VALIDACIÓN ANTES DE INSERTAR
                if pdbqt_file_protein:
                    # created_files.append(pdb_file_protein)
                    # created_files.append(pdbqt_file_protein)
                    created_files.extend([pdb_file, pdbqt_file])

                    protein = Protein(
                        user_id=user_id,
                        name=protein_name,
                        species=specie_name,
                        sequence=sequence,
                        # kd_npn=kd,
                        source_pdb=pdb_file_protein,
                        source_pdbqt=pdbqt_file_protein # Ya no será None
                    )
                    db.add(protein)
                    db.flush()
                    update_task(task_id, progress=45)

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

                    # db.flush()
                    inserted["proteins"] += 1
                else:
                    # Si falló la conversión a PDBQT, lanzamos error para que el rollback limpie el PDB
                    raise ValueError(f"The PDBQT could not be generated for {protein_name}")

            prot_desc = generate_protein_features(sequence)
            prot_desc = pd.to_numeric(prot_desc, errors='coerce')
            db.add(ProteinFeatures(
                user_id=user_id,
                protein_id=protein.id,
                feature_set=PROTEIN_FEATURE_SET, 
                features=clean_nan(prot_desc.to_dict() if hasattr(prot_desc, 'to_dict') else dict(prot_desc))
            ))
            
            append_task_message(task_id, f"🧬 New protein registered: {protein_name}")

            # bulk_docking_new_protein(db, protein, task_id, user_id, created_smina_desc_ids=created_smina_desc_ids, created_files=created_files)


            # Mensaje de creación de nueva proteína

        pdbqt_file_protein = protein.source_pdbqt

        update_task(task_id, progress=66)

        # =====================
        # TRAINING PAIR
        # =====================

        # print("print voc: ", voc.id)

        new_entry_pair = insert_interaction(
            db, 
            task_id,
            user_id,
            protein.id, 
            voc.id, 
            # npn,
            ic50, 
            affinity
        )
        
        # SOLO agregamos a la DB si la función devolvió una versión nueva
        if new_entry_pair:
            db.add(new_entry_pair)
            db.flush()
            # inserted["pairs"] += 1

            if new_entry_pair.version_set != "v1":
                append_task_message(task_id, f"🔄 Updated interaction to {new_entry_pair.version_set}: {compound_name} <-> {protein_name}")
            else:
                append_task_message(task_id, f"✨🧬 New interaction recorded: {compound_name} <-> {protein_name}")
                inserted["pairs"] += 1

            datos_newa = [
                # ("npn", row.npn),
                ("ic50", ic50),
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
                
            # if not pd.isna(affinity) and affinity not in ["", 0]:
            #     log_cambio = ChangeDataTrainingPairs(
            #         user_id=user_id,
            #         training_pair_id=new_pair.id,
            #         column_name="affinity",
            #         old_value=None,
            #         new_value=affinity,
            #         # is_new=True,
            #         date_edit=datetime.now(chile_tz)
            #     )
            #     db.add(log_cambio)

            # =====================
            # SMINA
            # =====================
            if pdbqt_file_protein and path_pdb and path_pdbqt:

                path_sdf, path_log = run_smina_docking(
                    path_pdbqt_obp=pdbqt_file_protein,
                    path_pdbqt_voc=path_pdbqt,
                    path_pdb_voc=path_pdb,
                    protein_name=protein.name,
                    voc_id=voc.id
                )

                if path_sdf and path_log:
                    created_files.extend([path_sdf, path_log])
                    append_task_message(task_id, f"✨🧬✅ Success in Molecular Docking for Interaction: {compound_name} <-> {protein_name}")

                    desc_sdf = extract_sdf_descriptors(path_sdf, protein.name, voc.id)
                    log_data = extract_smina_log_data(path_log, protein.name, voc.id)

                    if desc_sdf and log_data:
                        db.add(SminaTrainingPair(
                            user_id=user_id,
                            protein_id=protein.id,
                            voc_id=voc.id,
                            training_pair_id=new_entry_pair.id,
                            feature_set=SMINA_FEATURE_SET,
                            features=clean_nan({**desc_sdf, **log_data})
                        ))
                        append_task_message(task_id, f"✨🧬🗂️ Saving Molecular Docking for interaction: {compound_name} <-> {protein_name}")
                    else:
                        append_task_message(task_id, f"⚠️ Getting Descriptors Docking failed for {compound_name} <-> {protein_name}, skipped.")
                else:
                    append_task_message(task_id, f"⚠️ Docking failed for {compound_name} <-> {protein_name}, omitted.")
            else:

                append_task_message(task_id, f"⚠️ The .pdb and .pdbqt files for {compound_name} <-> {protein_name} could not be found, Docking is skipped.")

        else:
            # Opcional: Mandar mensaje al task_id diciendo que ya existía
            append_task_message(task_id, f"⛔ The interaction of {compound_name} <-> {protein_name} already exists with the same data, it is omitted.")

        update_task(task_id, progress=95)
        # Solo avisamos la versión si es algo especial (v2, v3...) para no saturar
        

        db.commit()
        delete_pdb_clean()
        # return inserted
        # Mensajes Finales
        append_task_message(task_id, "✅✅ Data entry completed ✅✅")
        # append_task_message(task_id, f"⭐ Resumen: VOCs: {inserted['vocs']} | Proteínas: {inserted['proteins']} | Interacciones: {inserted['pairs']}")
        update_task(task_id, status="completed", alert="Data upload successful", progress=100)

    except (InterruptedError, Exception) as e:
        db.rollback()
        
        # 🔥 LIMPIEZA DE ARCHIVOS FÍSICOS
        append_task_message(task_id, f"🧹 Cleaning temporary files ({len(created_files)} files)...")
        for file_path in created_files:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
            except Exception as err:
                print(f"It could not be deleted {file_path}: {err}")

        for id in created_smina_desc_ids:
            db.query(SminaDescriptorsPair).filter(SminaDescriptorsPair.id == id).delete()
        
        if isinstance(e, InterruptedError):
            update_task(task_id, status="cancelled", alert="⛔ Process cancelled and files deleted.")
            db.close()
        else:
            fail_task(task_id, e)
            append_task_message(task_id, f"❌ Error in Ingestion: {str(e)}")
            db.close()
            raise e

    # except Exception as e:
    #     db.rollback()
    #     fail_task(task_id, e) # Usando tu función de fail_task
    #     append_task_message(task_id, f"❌ ERROR EN LA INGESTA (Fila {i}): {str(e)}")
    #     raise e

    finally:
        db.close()

# # def insert_interaction(session, task_id, user_id, p_id, v_id, npn, ic50, aff_value):
# def insert_interaction(session, task_id, user_id, p_id, v_id, ic50, aff_value):
# # def insert_interaction(session, task_id, user_id, p_id, v_id, aff_value):
#     # 1. Buscamos la última versión completa (no solo el número)
#     # try:
#     session.expire_all() 
#
#     # Buscamos la última versión real
#     last_interaction = (
#         session.query(TrainingPair)
#         .filter_by(protein_id=p_id, voc_id=v_id)
#         .order_by(desc(TrainingPair.version_set))
#         .first()
#     )
#
#     if last_interaction:
#         # REDONDEO ESTRICTO: Para evitar el problema de 1.39 vs 1.39000001
#         db_aff = round(float(last_interaction.affinity), 2)
#         new_aff = round(float(aff_value), 2)
#
#         if db_aff == new_aff:
#             append_task_message(task_id, f"⚠️ Skipping: Identical interaction already exists on id {last_interaction.id} with {last_interaction.version_set}")
#             return None
#
#         import re
#         match = re.search(r'v(\d+)', last_interaction.version_set)
#         current_num = int(match.group(1)) if match else 1
#         new_version = f"v{current_num + 1}"
#     else:
#         new_version = "v1"
#
#     # 4. Creamos la nueva entrada
#     new_entry = TrainingPair(
#         user_id=user_id,
#         protein_id=p_id,
#         voc_id=v_id,
#         # npn_concentration=npn,
#         ic50=ic50,
#         affinity=aff_value,
#         version_set=new_version
#     )
#
#
#     return new_entry
#
#     # finally:
#     #     session.close()


# def insert_interaction(session, task_id, user_id, p_id, v_id, ic50, aff_value):
#     session.expire_all()
#
#     # 1. Buscamos TODAS las versiones de la misma interacción.
#     existing_interactions = (
#         session.query(TrainingPair)
#         .filter_by(protein_id=p_id, voc_id=v_id)
#         .all()
#     )
#
#     # Normalizamos la afinidad nueva.
#     new_aff = round(float(aff_value), 2)
#
#     if existing_interactions:
#         # 2. Verificamos si la afinidad ya existe en CUALQUIER versión.
#         for interaction in existing_interactions:
#             if interaction.affinity is None:
#                 continue
#
#             db_aff = round(float(interaction.affinity), 2)
#
#             if db_aff == new_aff:
#                 append_task_message(
#                     task_id,
#                     f"⚠️ Skipping: Identical interaction already exists "
#                     f"on id {interaction.id} with "
#                     f"{interaction.version_set} (affinity={db_aff})"
#                 )
#                 return None
#
#         # 3. Calculamos el mayor número de versión existente.
#         version_numbers = []
#
#         for interaction in existing_interactions:
#             match = re.fullmatch(
#                 r"v(\d+)",
#                 str(interaction.version_set or "")
#             )
#
#             if match:
#                 version_numbers.append(int(match.group(1)))
#
#         current_num = max(version_numbers, default=0)
#         new_version = f"v{current_num + 1}"
#
#     else:
#         # 4. Primera versión de la interacción.
#         new_version = "v1"
#
#     # 5. Creamos la nueva entrada solamente si la afinidad
#     # no existe en ninguna de las versiones anteriores.
#     new_entry = TrainingPair(
#         user_id=user_id,
#         protein_id=p_id,
#         voc_id=v_id,
#         ic50=ic50,
#         affinity=aff_value,
#         version_set=new_version
#     )
#
#     append_task_message(
#         task_id,
#         f"✅ New interaction version created: {new_version} "
#         f"(affinity={new_aff})"
#     )
#
#     return new_entry


def insert_interaction(session, task_id, user_id, p_id, v_id, ic50, aff_value):
    # Debe ejecutarse dentro de la transacción de esta fila.
    # El bloqueo se libera automáticamente al hacer COMMIT o ROLLBACK.
    session.execute(
        text("""
            SELECT pg_advisory_xact_lock(
                hashtextextended(:interaction_key, 0)
            )
        """),
        {
            "interaction_key": f"training_pair:{p_id}:{v_id}"
        }
    )

    # El bloqueo se adquiere ANTES de consultar.
    existing_interactions = (
        session.query(TrainingPair)
        .filter_by(protein_id=p_id, voc_id=v_id)
        .all()
    )

    new_aff = round(float(aff_value), 2)

    # Comprobar la afinidad en todas las versiones.
    for interaction in existing_interactions:
        if interaction.affinity is None:
            continue

        if round(float(interaction.affinity), 2) == new_aff:
            append_task_message(
                task_id,
                f"⚠️ Duplicate affinity skipped: "
                f"id={interaction.id}, "
                f"version={interaction.version_set}, "
                f"affinity={new_aff}"
            )
            return None

    # Calcular la siguiente versión numérica.
    version_numbers = []

    for interaction in existing_interactions:
        match = re.fullmatch(
            r"v(\d+)",
            str(interaction.version_set or "")
        )

        if match:
            version_numbers.append(int(match.group(1)))

    new_version = f"v{max(version_numbers, default=0) + 1}"

    new_entry = TrainingPair(
        user_id=user_id,
        protein_id=p_id,
        voc_id=v_id,
        ic50=ic50,
        affinity=aff_value,
        version_set=new_version
    )

    append_task_message(
        task_id,
        f"✅ New interaction version created: {new_version} "
        f"(affinity={new_aff})"
    )

    return new_entry



def bulk_docking_new_protein(db, protein, task_id, user_id, created_files, created_smina_desc_ids=None, created_files_global=None):
    
    all_vocs = db.query(VOC).all()
    append_task_message(task_id, f"🧬🔄 Starting mass docking: {protein.name} x {len(all_vocs)} VOCs...")

    saved = 0
    for voc in all_vocs:
        iter_files = []
        try:
            existing_pair = db.query(TrainingPair).filter(
                TrainingPair.protein_id == protein.id,
                TrainingPair.voc_id == voc.id
            ).first()
            if existing_pair:
                continue

            existing_desc = db.query(SminaDescriptorsPair).filter(
                SminaDescriptorsPair.protein_name == protein.name,
                SminaDescriptorsPair.voc_name == voc.name
            ).first()
            if existing_desc:
                continue

            if not voc.source_pdbqt or not voc.source_pdb or not protein.source_pdbqt:
                continue

            path_sdf, path_log = run_smina_docking(
                path_pdbqt_obp=protein.source_pdbqt,
                path_pdbqt_voc=voc.source_pdbqt,
                path_pdb_voc=voc.source_pdb,
                protein_name=protein.name,
                voc_id=voc.id
            )

            if path_sdf and path_log:
                iter_files.extend([path_sdf, path_log])

                desc_sdf = extract_sdf_descriptors(path_sdf, protein.name, voc.id)
                log_data = extract_smina_log_data(path_log, protein.name, voc.id)

                if desc_sdf and log_data:
                    new_desc = SminaDescriptorsPair(
                        voc_name=voc.name,
                        protein_name=protein.name,
                        feature_set=SMINA_FEATURE_SET,
                        features=clean_nan({**desc_sdf, **log_data})
                    )
                    db.add(new_desc)
                    db.flush()

                    # ✅ created_files siempre se actualiza
                    created_files.extend(iter_files)
                    created_smina_desc_ids.append(new_desc.id)

                    # ✅ Solo registrar si se pasaron (modo excel)
                    # if created_smina_desc_ids is not None:
                    #     created_smina_desc_ids.append(new_desc.id)
                    if created_files_global is not None:
                        created_files_global.extend(iter_files)

                    saved += 1

        except Exception as e:
            # ✅ Limpiar archivos de esta iteración usando created_files
            for f in iter_files:
                try:
                    if os.path.exists(f):
                        os.remove(f)
                except:
                    pass
            # ✅ También limpiar de created_files si ya se habían agregado
            for f in iter_files:
                if f in created_files:
                    created_files.remove(f)

            append_task_message(task_id, f"⚠️ Docking failed {voc.name} <-> {protein.name}: {str(e)}")
            continue

    append_task_message(task_id, f"✅ Mass docking completed: {saved}/{len(all_vocs)} saved")


def bulk_docking_new_voc(db, voc, task_id, user_id, created_files, created_smina_desc_ids=None, created_files_global=None):

    all_proteins = db.query(Protein).all()
    append_task_message(task_id, f"🧬🔄 Starting mass docking: {voc.name} x {len(all_proteins)} proteins...")

    saved = 0
    for protein in all_proteins:
        iter_files = []
        try:
            existing_pair = db.query(TrainingPair).filter(
                TrainingPair.protein_id == protein.id,
                TrainingPair.voc_id == voc.id
            ).first()
            if existing_pair:
                continue

            existing_desc = db.query(SminaDescriptorsPair).filter(
                SminaDescriptorsPair.protein_name == protein.name,
                SminaDescriptorsPair.voc_name == voc.name
            ).first()
            if existing_desc:
                continue

            if not voc.source_pdbqt or not voc.source_pdb or not protein.source_pdbqt:
                continue

            path_sdf, path_log = run_smina_docking(
                path_pdbqt_obp=protein.source_pdbqt,
                path_pdbqt_voc=voc.source_pdbqt,
                path_pdb_voc=voc.source_pdb,
                protein_name=protein.name,
                voc_id=voc.id
            )

            if path_sdf and path_log:
                iter_files.extend([path_sdf, path_log])

                desc_sdf = extract_sdf_descriptors(path_sdf, protein.name, voc.id)
                log_data = extract_smina_log_data(path_log, protein.name, voc.id)

                if desc_sdf and log_data:
                    new_desc = SminaDescriptorsPair(
                        voc_name=voc.name,
                        protein_name=protein.name,
                        feature_set=SMINA_FEATURE_SET,
                        features=clean_nan({**desc_sdf, **log_data})
                    )
                    db.add(new_desc)
                    db.flush()

                    created_files.extend(iter_files)
                    created_smina_desc_ids.append(new_desc.id)

                    # if created_smina_desc_ids is not None:
                    #     created_smina_desc_ids.append(new_desc.id)
                    if created_files_global is not None:
                        created_files_global.extend(iter_files)

                    saved += 1

        except Exception as e:
            for f in iter_files:
                try:
                    if os.path.exists(f):
                        os.remove(f)
                except:
                    pass
            for f in iter_files:
                if f in created_files:
                    created_files.remove(f)

            append_task_message(task_id, f"⚠️ Docking failed {voc.name} <-> {protein.name}: {str(e)}")
            continue

    append_task_message(task_id, f"✅ Bulk docking completed: {saved}/{len(all_proteins)} saved")


def find_by_name_or_smile(db, model, compound_name, smile):
    name_clean = compound_name.strip().lower()

    # 1. Exacta
    result = db.query(model).filter(
        func.lower(model.name) == name_clean
    ).first()
    if result:
        return result

    # 2. Buscar cada sinónimo separado por "/" en el nombre del excel
    # Ejemplo: "Z-3-hexen-1-ol / cis-3-Hexen-1-ol" → buscar cada parte
    name_synonyms = [s.strip().lower() for s in name_clean.split('/')]
    for synonym in name_synonyms:
        if len(synonym) > 3:
            result = db.query(model).filter(
                func.lower(model.name) == synonym
            ).first()
            if result:
                return result

    # 3. Buscar si algún sinónimo del excel está contenido en el nombre de la db
    for synonym in name_synonyms:
        if len(synonym) > 3:
            result = db.query(model).filter(
                func.lower(model.name).contains(synonym)
            ).first()
            if result:
                return result

    # 4. Buscar si el nombre de la db está contenido en algún sinónimo del excel
    for synonym in name_synonyms:
        if len(synonym) > 3:
            result = db.query(model).filter(
                func.lower(func.cast(synonym, String)).contains(func.lower(model.name))
            ).first()
            if result:
                return result

    # 5. Fallback por SMILE
    if smile:
        smile_clean = "".join(str(smile).split()).upper()
        if smile_clean:
            result = db.query(model).filter(
                func.upper(model.smile) == smile_clean
            ).first()
            if result:
                return result

    return None


# def find_by_name_or_smile(db, model, compound_name, smile):
#     name_clean = compound_name.strip().lower()
#
#     # 1. Exacta
#     result = db.query(model).filter(
#         func.lower(model.name) == name_clean
#     ).first()
#     if result:
#         return result
#
#     # 2. Contenido en el nombre de la db o viceversa
#     result = db.query(model).filter(
#         or_(
#             func.lower(model.name).contains(name_clean),
#             func.lower(model.name).op('~')(name_clean.replace(' ', '|'))  # regex OR
#         )
#     ).first()
#     if result:
#         return result
#
#     # 3. Por partes del nombre
#     name_parts = [p.strip().lower() for p in name_clean.replace('-', ' ').split()]
#     for part in name_parts:
#         if len(part) > 4:
#             result = db.query(model).filter(
#                 func.lower(model.name).contains(part)
#             ).first()
#             if result:
#                 return result
#
#     # 4. Fallback por SMILE
#     if smile:
#         smile_clean = "".join(smile.split()).upper()
#         result = db.query(model).filter(
#             func.upper(model.smile) == smile_clean
#         ).first()
#         if result:
#             return result
#
#     return None



def clean_nan(obj):
    """Reemplaza NaN e Inf por None recursivamente en dicts/listas."""
    if isinstance(obj, dict):
        return {k: clean_nan(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [clean_nan(v) for v in obj]
    elif isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        return None
    return obj


def estimated_total_time(avg_time, n_trials):
    return avg_time * n_trials

def estimated_remaining_time(n_trials, completed_trials, avg_time):
    remaining = n_trials - completed_trials
    return avg_time * remaining

def seconds_to_hms_clean(seconds):
    seconds = int(seconds)

    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60

    parts = []
    if h > 0:
        parts.append(f"{h}h")
    if m > 0 or h > 0:
        parts.append(f"{m}m")
    parts.append(f"{s}s")

    return " ".join(parts)



