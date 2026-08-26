
from app.db.database import SessionLocal
from sqlalchemy import func, desc, select, cast, Integer
from sqlalchemy.orm import Session
# from app.ml.datasets.dataset_builder import build_raw_dataset, build_raw_dataset_smina
# from app.ml.preprocess import preprocess_dataset
import pandas as pd
from pathlib import Path

from app.db.models import (
    User,
    Sessions,
    Protein,
    ProteinFeatures,
    VOC,
    VOCFeatures,
    VOCFeaturesMordred,
    VOCiOBPdb,
    News,
    TrainingPair,
    SminaTrainingPair,
    SminaDescriptorsPair,
    ChangeDataTrainingPairs,
    ChangeDataProtein,
    ChangeDataVOC

)

# Definir una vez
# BASE_DIR = Path(__file__).parent.parent
BASE_DIR = Path(__file__).parent.parent.parent
ORIGINAL_DATA = BASE_DIR / "original_data" / "XLSX data"


def training_pair():
    # db = SessionLocal()
    db: Session = SessionLocal()

    try:
        query = db.query(
                # Usuario que hizo el cambio
                # User.id,
                # User.username,
                TrainingPair.id,
                TrainingPair.user_id,
                TrainingPair.voc_id,
                # User.country,
                # User.institute,
                TrainingPair.protein_id,
                TrainingPair.ic50,
                TrainingPair.affinity,
                TrainingPair.version_set,
                TrainingPair.created_it,
                TrainingPair.last_edit,
                # TrainingPair.version_set,
            ).all()
            # .join(VOC, ChangeDataVOC.voc_id == VOC.id)
            # .join(User, ChangeDataVOC.user_id == User.id)
            # # .join(Protein, TrainingPair.protein_id == Protein.id)
            # # .join(VOC, TrainingPair.voc_id == VOC.id)
            # .order_by(User.created_it.desc())
            
        # return query
        #
        df = pd.DataFrame(query, columns=[ "id", "user_id", "voc_id", "protein_id", "ic50", "affinity", "version_set", "created_it", "last_edit"])


        print("📦 Dataset TrainingPair crudo:\n", df.shape)
        # print(df)

        # data = preprocess_dataset(df)

        # print("X_train:", data["X_train"].shape)
        # print("X_test:", data["X_test"].shape)
        # print("y_train:", data["y_train"].shape)
        # print("y_test:", data["y_test"].shape)

        df.to_excel(ORIGINAL_DATA / "dataset_training_pair.xlsx", index=False)
        print("✔ 🗂️ Dataset TrainingPair Guardado.....")
        print("\n")

    finally:
        db.close()


def smina_training_pair():
    # db = SessionLocal()
    db: Session = SessionLocal()

    try:
        query = db.query(
                # Usuario que hizo el cambio
                # User.id,
                # User.username,
                SminaTrainingPair.id,
                SminaTrainingPair.user_id,
                SminaTrainingPair.training_pair_id,
                SminaTrainingPair.voc_id,
                # User.institute,
                SminaTrainingPair.protein_id,
                SminaTrainingPair.feature_set,
                SminaTrainingPair.features,
                SminaTrainingPair.created_it,
                SminaTrainingPair.last_edit,
                # TrainingPair.version_set,
            ).all()
            # .join(VOC, ChangeDataVOC.voc_id == VOC.id)
            # .join(User, ChangeDataVOC.user_id == User.id)
            # # .join(Protein, TrainingPair.protein_id == Protein.id)
            # # .join(VOC, TrainingPair.voc_id == VOC.id)
            # .order_by(User.created_it.desc())
            
        


        df = pd.DataFrame(query, columns=["id", "user_id", "training_pair_id", "voc_id", "protein_id", "feature_set", "features", "created_it", "last_edit"])
        base_cols = ["id", "user_id", "training_pair_id", "voc_id", "protein_id", "feature_set", "created_it", "last_edit"]

        df = pd.concat([
            df.drop(columns="features"),
            df["features"].apply(pd.Series)
        ], axis=1)

        # df = df.apply(pd.to_numeric, errors='coerce')
            # return query

        feature_cols = [c for c in df.columns if c not in base_cols]
        df[feature_cols] = df[feature_cols].apply(pd.to_numeric, errors='coerce')
        #
        # df = pd.DataFrame([row._mapping for row in query])
        print("📦 Dataset SminaTrainingPair crudo:\n", df.shape)
        # print(df)

        # data = preprocess_dataset(df)

        # print("X_train:", data["X_train"].shape)
        # print("X_test:", data["X_test"].shape)
        # print("y_train:", data["y_train"].shape)
        # print("y_test:", data["y_test"].shape)

        df.to_excel(ORIGINAL_DATA / "dataset_smina_training_pair.xlsx", index=False)
        print("✔ 🗂️ Dataset SminaTrainingPair Guardado.....")
        print("\n")

    finally:
        db.close()


def smina_descriptor_pair():
    # db = SessionLocal()
    db: Session = SessionLocal()

    try:
        query = db.query(
                # Usuario que hizo el cambio
                # User.id,
                # User.username,
                SminaDescriptorsPair.id,
                SminaDescriptorsPair.voc_name,
                SminaDescriptorsPair.protein_name,
                SminaDescriptorsPair.feature_set,
                SminaDescriptorsPair.features,
                SminaDescriptorsPair.created_it,
                SminaDescriptorsPair.last_edit,
                # TrainingPair.version_set,
            ).all()
            # .join(VOC, ChangeDataVOC.voc_id == VOC.id)
            # .join(User, ChangeDataVOC.user_id == User.id)
            # # .join(Protein, TrainingPair.protein_id == Protein.id)
            # # .join(VOC, TrainingPair.voc_id == VOC.id)
            # .order_by(User.created_it.desc())
            
        


        df = pd.DataFrame(query, columns=["id", "voc_name", "protein_name", "feature_set", "features", "created_it", "last_edit"])
        base_cols = ["id", "voc_name", "protein_name", "feature_set", "created_it", "last_edit"]

        df = pd.concat([
            df.drop(columns="features"),
            df["features"].apply(pd.Series)
        ], axis=1)

        # df = df.apply(pd.to_numeric, errors='coerce')
            # return query

        feature_cols = [c for c in df.columns if c not in base_cols]
        df[feature_cols] = df[feature_cols].apply(pd.to_numeric, errors='coerce')
        #
        # df = pd.DataFrame([row._mapping for row in query])
        print("📦 Dataset SminaDescriptorsPair crudo:\n", df.shape)
        # print(df)

        # data = preprocess_dataset(df)

        # print("X_train:", data["X_train"].shape)
        # print("X_test:", data["X_test"].shape)
        # print("y_train:", data["y_train"].shape)
        # print("y_test:", data["y_test"].shape)

        df.to_excel(ORIGINAL_DATA / "dataset_smina_descriptor_pair.xlsx", index=False)
        print("✔ 🗂️ Dataset SminaDescriptorsPair Guardado.....")
        print("\n")

    finally:
        db.close()



def cov_iobpdb():
    # db = SessionLocal()
    db: Session = SessionLocal()

    try:
        query = db.query(
                # Usuario que hizo el cambio
                # User.id,
                # User.username,
                VOCiOBPdb.id,
                VOCiOBPdb.user_id,
                VOCiOBPdb.name.label('Compound name'),
                VOCiOBPdb.smile.label('Smiles'),
                VOCiOBPdb.cas_number.label('CAS-number'),
                VOCiOBPdb.obps.label('OBPs'),
                VOCiOBPdb.molecular_formula.label('Molecular formula'),
                VOCiOBPdb.dated_it,
                # VOCiOBPdb.source_pdb.label('ligand_pdb'),
                # VOCiOBPdb.source_mol2.label('ligand_mol2'),
                # VOCiOBPdb.source_pdbqt.label('ligand_pdbqt'),
                # User.institute,
                # VOCFeaturesMordred.protein_id,
                # VOCFeatures.features,
                # TrainingPair.version_set,
            )
            # .join(VOC, VOCFeatures.voc_id == VOC.id).all()
            # .join(User, ChangeDataVOC.user_id == User.id)
            # # .join(Protein, TrainingPair.protein_id == Protein.id)
            # # .join(VOC, TrainingPair.voc_id == VOC.id)
            # .order_by(User.created_it.desc())
            
        


        # base_cols = ["Unnamed: 0","Compound name", "Smiles", "OBPs", "Molecular formula", "compound_id", "ligand_pdb", "ligand_mol2", "ligand_pdbqt"]
        base_cols = ["id", "user_id", "Compound name", "Smiles", "CAS-number", "OBPs", "Molecular formula", "dated_it"]
        # df = pd.DataFrame(query, columns=["voc_id", "features"])
        df = pd.DataFrame(query, columns=base_cols)
        # df = pd.concat([
        #     df.drop(columns="features"),
        #     df["features"].apply(pd.Series)
        # ], axis=1)
        #
        # df = df.apply(pd.to_numeric, errors='coerce')
            # return query
        #
        # df = pd.DataFrame([row._mapping for row in query])
        print("📦 Dataset Covs_iOBPdb crudo:\n", df.shape)
        # print(df)
        # print("\n")

        # data = preprocess_dataset(df)

        # print("X_train:", data["X_train"].shape)
        # print("X_test:", data["X_test"].shape)
        # print("y_train:", data["y_train"].shape)
        # print("y_test:", data["y_test"].shape)

        # df.to_excel("cov_descriptors_normalized11_proccesed.xlsx")
        df.to_excel(ORIGINAL_DATA / "dataset_cov_iobpdb.xlsx", index=False)
        print("✔ 🗂️ Dataset Covs_iOBPdb Guardado.....")
        print("\n")

    finally:
        db.close()



def cov_descriptors():
    # db = SessionLocal()
    db: Session = SessionLocal()

    try:
        query = (
            db.query(
                # Usuario que hizo el cambio
                # User.id,
                # User.username,
                # VOC.id,
                VOC.id,
                VOC.user_id,
                VOC.name.label('Compound name'),
                VOC.smile.label('Smiles'),
                VOC.obps.label('OBPs'),
                VOC.molecular_formula.label('Molecular formula'),
                VOC.source_pdb.label('ligand_pdb'),
                VOC.source_mol2.label('ligand_mol2'),
                VOC.source_pdbqt.label('ligand_pdbqt'),
                VOC.created_it,
                VOC.last_edit,
                # User.institute,
                # VOCFeaturesMordred.protein_id,
                VOCFeatures.created_it.label('created_it_features'),
                VOCFeatures.last_edit.label('last_edit_features'),
                VOCFeatures.feature_set,
                VOCFeatures.features,
                # TrainingPair.version_set,
            )
            .join(VOCFeatures, VOCFeatures.voc_id == VOC.id).all()
        )
            # .join(User, ChangeDataVOC.user_id == User.id)
            # # .join(Protein, TrainingPair.protein_id == Protein.id)
            # # .join(VOC, TrainingPair.voc_id == VOC.id)
            # .order_by(User.created_it.desc())
            
        


        # base_cols = ["Unnamed: 0","Compound name", "Smiles", "OBPs", "Molecular formula", "compound_id", "ligand_pdb", "ligand_mol2", "ligand_pdbqt"]
        # base_cols = ["id", "user_id", "Compound name", "Smiles", "OBPs", "Molecular formula", "ligand_pdb", "ligand_mol2", "ligand_pdbqt", "created_it", "last_edit", "created_it_features", "last_edit_features", "feature_set", "features"]
        # df = pd.DataFrame(query, columns=["voc_id", "features"])
        # df = pd.DataFrame(query, columns=base_cols)

        df = pd.DataFrame([row._mapping for row in query])
        base_cols = [c for c in df.columns if c != "features"]


        df = pd.concat([
            df.drop(columns="features"),
            df["features"].apply(pd.Series)
        ], axis=1)

        # df = df.apply(pd.to_numeric, errors='coerce')
            # return query

        # Solo las columnas de features (descriptores) se convierten a numérico
        feature_cols = [c for c in df.columns if c not in base_cols]
        df[feature_cols] = df[feature_cols].apply(pd.to_numeric, errors='coerce')
        #
        # df = pd.DataFrame([row._mapping for row in query])
        print("📦 Dataset Covs_descriptors crudo:\n", df.shape)
        # print(df)
        # print("\n")

        # data = preprocess_dataset(df)

        # print("X_train:", data["X_train"].shape)
        # print("X_test:", data["X_test"].shape)
        # print("y_train:", data["y_train"].shape)
        # print("y_test:", data["y_test"].shape)

        # df.to_excel("cov_descriptors_normalized11_proccesed.xlsx")
        df.to_excel(ORIGINAL_DATA / "dataset_cov_descriptors.xlsx", index=False)
        print("✔ 🗂️ Dataset Covs_descriptors Guardado.....")
        print("\n")

    finally:
        db.close()



def obp_descriptors():
    # db = SessionLocal()
    db: Session = SessionLocal()

    try:
        query = (
            db.query(
                # Usuario que hizo el cambio
                # User.id,
                # User.username,
                Protein.id,
                Protein.user_id,
                Protein.name.label('Binding Protein Name'),
                Protein.sequence.label('AA Sequence W/O signal peptide'),
                Protein.binding_protein_type.label('Binding Protein Type'),
                Protein.source_paper.label('Source(s)'),
                Protein.binding_assay.label('Binding Assay'),
                Protein.binding_value_units.label('Binding Value: Units'),
                Protein.species.label('Species'),
                Protein.aa_sequence_signal_peptide.label('AA Sequence'),
                Protein.cystine_count.label('Cystine count'),
                Protein.assession_number_id.label('Accession number / ID'),
                Protein.unitprot_id.label('UniProtID'),
                Protein.source_pdb.label('protein_pdb'),
                Protein.source_pdbqt.label('protein_pdbqt'),
                Protein.is_new.label('is_new'),
                Protein.created_it,
                Protein.last_edit,
                # User.institute,
                # VOCFeaturesMordred.protein_id,
                ProteinFeatures.created_it.label('created_it_features'),
                ProteinFeatures.last_edit.label('last_edit_features'),
                ProteinFeatures.feature_set,
                ProteinFeatures.features,
                # TrainingPair.version_set,
            )
            .join(Protein, ProteinFeatures.protein_id == Protein.id).all()
            # .join(User, ChangeDataVOC.user_id == User.id)
            # # .join(Protein, TrainingPair.protein_id == Protein.id)
            # # .join(VOC, TrainingPair.voc_id == VOC.id)
            # .order_by(User.created_it.desc())
        )
        

        # base_cols = ["id", "user_id", "Binding Protein Name", "Binding Protein Type", "Source(s)", "Binding Assay", "Binding Value: Units", "Species", "AA Sequence", "AA Sequence W/O signal peptide", "Cystine count", "Accession number / ID", "UniProtID", "protein_pdb", "protein_pdbqt", "is_new", "created_it", "last_edit", "created_it_features", "last_edit_features", "feature_set", "features"]

        # df = pd.DataFrame(query, columns=["voc_id", "features"])
        # df = pd.DataFrame(query, columns=base_cols)

        df = pd.DataFrame([row._mapping for row in query])
        base_cols = [c for c in df.columns if c != "features"]

        df = pd.concat([
            df.drop(columns="features"),
            df["features"].apply(pd.Series)
        ], axis=1)

        # df = df.apply(pd.to_numeric, errors='coerce')
            # return query

        feature_cols = [c for c in df.columns if c not in base_cols]
        df[feature_cols] = df[feature_cols].apply(pd.to_numeric, errors='coerce')
        
        #
        # df = pd.DataFrame([row._mapping for row in query])
        print("📦 Dataset OBPs_descriptors crudo:\n", df.shape)
        # print(df)

        # data = preprocess_dataset(df)

        # print("X_train:", data["X_train"].shape)
        # print("X_test:", data["X_test"].shape)
        # print("y_train:", data["y_train"].shape)
        # print("y_test:", data["y_test"].shape)

        df.to_excel(ORIGINAL_DATA / "dataset_obps_descriptors.xlsx", index=False)
        print("✔ 🗂️ Dataset OBPs_descriptors Guardado.....")
        print("\n")

    finally:
        db.close()



def mordred_descriptors():
    # db = SessionLocal()
    db: Session = SessionLocal()

    try:
        query = db.query(
                # Usuario que hizo el cambio
                # User.id,
                VOCFeaturesMordred.id,
                VOCFeaturesMordred.user_id,
                VOCFeaturesMordred.voc_id,
                VOCFeaturesMordred.feature_set,
                # VOCFeaturesMordred.protein_id,
                VOCFeaturesMordred.features,
                VOCFeaturesMordred.created_it,
                VOCFeaturesMordred.last_edit,
                # TrainingPair.version_set,
            ).all()
            # .join(VOC, ChangeDataVOC.voc_id == VOC.id)
            # .join(User, ChangeDataVOC.user_id == User.id)
            # # .join(Protein, TrainingPair.protein_id == Protein.id)
            # # .join(VOC, TrainingPair.voc_id == VOC.id)
            # .order_by(User.created_it.desc())
            
        


        df = pd.DataFrame(query, columns=["id", "user_id", "voc_id", "feature_set", "features", "created_it", "last_edit"])
        base_cols = ["id", "user_id", "voc_id", "feature_set", "created_it", "last_edit"]

        df = pd.concat([
            df.drop(columns="features"),
            df["features"].apply(pd.Series)
        ], axis=1)

        # df = df.apply(pd.to_numeric, errors='coerce')
            # return query

        feature_cols = [c for c in df.columns if c not in base_cols]
        df[feature_cols] = df[feature_cols].apply(pd.to_numeric, errors='coerce')
        #
        # df = pd.DataFrame([row._mapping for row in query])
        print("📦 Dataset VOCFeaturesMordred crudo:\n", df.shape)
        # print(df)

        # data = preprocess_dataset(df)

        # print("X_train:", data["X_train"].shape)
        # print("X_test:", data["X_test"].shape)
        # print("y_train:", data["y_train"].shape)
        # print("y_test:", data["y_test"].shape)

        df.to_excel(ORIGINAL_DATA / "dataset_mordred_descriptors.xlsx", index=False)
        print("✔ 🗂️ Dataset VOCFeaturesMordred Guardado.....")
        print("\n")

    finally:
        db.close()


def users():
    # db = SessionLocal()
    db: Session = SessionLocal()

    try:
        query = db.query(
                # Usuario que hizo el cambio
                # User.id,
                # User.username,
                User.id,
                # User.institute,
                # VOCFeaturesMordred.protein_id,
                User.email,
                User.password_hash,
                User.photo_url,
                User.role,
                User.is_verified,
                User.verification_code,
                User.code_expires_at,
                User.created_it,
                User.last_edit,
                # TrainingPair.version_set,
            ).all()
            # .join(VOC, ChangeDataVOC.voc_id == VOC.id)
            # .join(User, ChangeDataVOC.user_id == User.id)
            # # .join(Protein, TrainingPair.protein_id == Protein.id)
            # # .join(VOC, TrainingPair.voc_id == VOC.id)
            # .order_by(User.created_it.desc())
            
        


        df = pd.DataFrame(query, columns=["id", "email", "password_hash", "photo_url", "role", "is_verified", "verification_code", "code_expires_at", "created_it", "last_edit"])
        # df = pd.concat([
        #     df.drop(columns="features"),
        #     df["features"].apply(pd.Series)
        # ], axis=1)
        #
        # df = df.apply(pd.to_numeric, errors='coerce')
            # return query
        #
        # df = pd.DataFrame([row._mapping for row in query])
        print("📦 Dataset users crudo:\n", df.shape)
        # print(df)

        # data = preprocess_dataset(df)

        # print("X_train:", data["X_train"].shape)
        # print("X_test:", data["X_test"].shape)
        # print("y_train:", data["y_train"].shape)
        # print("y_test:", data["y_test"].shape)

        df.to_excel(ORIGINAL_DATA / "dataset_users.xlsx", index=False)
        print("✔ 🗂️ Dataset users Guardado.....")
        print("\n")

    finally:
        db.close()


def sessions():
    # db = SessionLocal()
    db: Session = SessionLocal()

    try:
        query = db.query(
                # Usuario que hizo el cambio
                # User.id,
                # User.username,
                Sessions.id,
                Sessions.user_id,
                Sessions.status,
                Sessions.login_session,
                Sessions.logout_session,
                # TrainingPair.version_set,
            ).all()
            # .join(VOC, ChangeDataVOC.voc_id == VOC.id)
            # .join(User, ChangeDataVOC.user_id == User.id)
            # # .join(Protein, TrainingPair.protein_id == Protein.id)
            # # .join(VOC, TrainingPair.voc_id == VOC.id)
            # .order_by(User.created_it.desc())
            
        


        df = pd.DataFrame(query, columns=["id", "user_id", "status", "login_session", "logout_session"])
        # df = pd.concat([
        #     df.drop(columns="features"),
        #     df["features"].apply(pd.Series)
        # ], axis=1)
        #
        # df = df.apply(pd.to_numeric, errors='coerce')
        #     # return query
        #
        # df = pd.DataFrame([row._mapping for row in query])
        print("📦 Dataset sessions crudo:\n", df.shape)
        # print(df)

        # data = preprocess_dataset(df)

        # print("X_train:", data["X_train"].shape)
        # print("X_test:", data["X_test"].shape)
        # print("y_train:", data["y_train"].shape)
        # print("y_test:", data["y_test"].shape)

        df.to_excel(ORIGINAL_DATA / "dataset_sessions.xlsx", index=False)
        print("✔ 🗂️ Dataset sessions Guardado.....")
        print("\n")

    finally:
        db.close()


def news():
    # db = SessionLocal()
    db: Session = SessionLocal()

    try:
        query = db.query(
                # Usuario que hizo el cambio
                # User.id,
                # User.username,
                News.id,
                News.title,
                News.slug,
                News.summary,
                News.body,
                News.category,
                News.cover_image,
                News.is_published,
                News.is_featured,
                News.created_at,
                News.updated_at,
                News.published_at,

                News.author_id,
                # TrainingPair.version_set,
            ).all()
            # .join(VOC, ChangeDataVOC.voc_id == VOC.id)
            # .join(User, ChangeDataVOC.user_id == User.id)
            # # .join(Protein, TrainingPair.protein_id == Protein.id)
            # # .join(VOC, TrainingPair.voc_id == VOC.id)
            # .order_by(User.created_it.desc())
            
        


        base_cols = ["id", "title", "slug", "summary", "body", "category", "cover_image", "is_published", "is_featured", "created_at", "updated_at", "published_at", "author_id"]
        df = pd.DataFrame(query, columns=base_cols)
        # df = pd.concat([
        #     df.drop(columns="features"),
        #     df["features"].apply(pd.Series)
        # ], axis=1)
        #
        # df = df.apply(pd.to_numeric, errors='coerce')
            # return query

        # 🔹 Convertir el enum a su valor real ("general", "fondecyt", etc.)
        df["category"] = df["category"].apply(lambda c: c.value if hasattr(c, "value") else c)

        #
        # df = pd.DataFrame([row._mapping for row in query])
        print("📦 Dataset news crudo:\n", df.shape)
        # print(df)

        # data = preprocess_dataset(df)

        # print("X_train:", data["X_train"].shape)
        # print("X_test:", data["X_test"].shape)
        # print("y_train:", data["y_train"].shape)
        # print("y_test:", data["y_test"].shape)

        df.to_excel(ORIGINAL_DATA / "dataset_news.xlsx", index=False)
        print("✔ 🗂️ Dataset news Guardado.....")
        print("\n")

    finally:
        db.close()



def change_data_Protein():
    # db = SessionLocal()
    db: Session = SessionLocal()

    try:
        query = db.query(
                # Usuario que hizo el cambio
                # User.id,
                # User.username,
                ChangeDataProtein.id,
                ChangeDataProtein.user_id,
                ChangeDataProtein.protein_id,
                ChangeDataProtein.column_name,
                ChangeDataProtein.old_value,
                ChangeDataProtein.new_value,
                # User.institute,
                # VOCFeaturesMordred.protein_id,
                ChangeDataProtein.date_edit,
                # TrainingPair.version_set,
            ).all()
            # .join(VOC, ChangeDataVOC.voc_id == VOC.id)
            # .join(User, ChangeDataVOC.user_id == User.id)
            # # .join(Protein, TrainingPair.protein_id == Protein.id)
            # # .join(VOC, TrainingPair.voc_id == VOC.id)
            # .order_by(User.created_it.desc())
            
        


        df = pd.DataFrame(query, columns=["id", "user_id", "protein_id", "column_name", "old_value", "new_value", "date_edit"])
        # df = pd.concat([
        #     df.drop(columns=features"),
        #     df["features"].apply(pd.Series)
        # ], axis=1)
        #
        # df = df.apply(pd.to_numeric, errors='coerce')
            # return query
        #
        # df = pd.DataFrame([row._mapping for row in query])
        print("📦 Dataset change_data_Protein crudo:\n", df.shape)
        # print(df)

        # data = preprocess_dataset(df)

        # print("X_train:", data["X_train"].shape)
        # print("X_test:", data["X_test"].shape)
        # print("y_train:", data["y_train"].shape)
        # print("y_test:", data["y_test"].shape)

        df.to_excel(ORIGINAL_DATA / "dataset_change_data_Protein.xlsx", index=False)
        print("✔ 🗂️ Dataset change_data_Protein Guardado.....")
        print("\n")

    finally:
        db.close()



def change_data_VOC():
    # db = SessionLocal()
    db: Session = SessionLocal()

    try:
        query = db.query(
                # Usuario que hizo el cambio
                # User.id,
                # User.username,
                ChangeDataVOC.id,
                ChangeDataVOC.user_id,
                ChangeDataVOC.voc_id,
                ChangeDataVOC.column_name,
                ChangeDataVOC.old_value,
                ChangeDataVOC.new_value,
                # User.institute,
                # VOCFeaturesMordred.protein_id,
                ChangeDataVOC.date_edit,
                # TrainingPair.version_set,
            ).all()
            # .join(VOC, ChangeDataVOC.voc_id == VOC.id)
            # .join(User, ChangeDataVOC.user_id == User.id)
            # # .join(Protein, TrainingPair.protein_id == Protein.id)
            # # .join(VOC, TrainingPair.voc_id == VOC.id)
            # .order_by(User.created_it.desc())
            
        


        df = pd.DataFrame(query, columns=["id", "user_id", "voc_id", "column_name", "old_value", "new_value", "date_edit"])
        # df = pd.concat([
        #     df.drop(columns="features"),
        #     df["features"].apply(pd.Series)
        # ], axis=1)
        #
        # df = df.apply(pd.to_numeric, errors='coerce')
            # return query
        #
        # df = pd.DataFrame([row._mapping for row in query])
        print("📦 Dataset change_data_VOC crudo:\n", df.shape)
        # print(df)

        # data = preprocess_dataset(df)

        # print("X_train:", data["X_train"].shape)
        # print("X_test:", data["X_test"].shape)
        # print("y_train:", data["y_train"].shape)
        # print("y_test:", data["y_test"].shape)

        df.to_excel(ORIGINAL_DATA / "dataset_change_data_VOC.xlsx", index=False)
        print("✔ 🗂️ Dataset change_data_VOC Guardado.....")
        print("\n")

    finally:
        db.close()


def change_data_TrainingPair():
    # db = SessionLocal()
    db: Session = SessionLocal()

    try:
        query = db.query(
                # Usuario que hizo el cambio
                ChangeDataTrainingPairs.id,
                ChangeDataTrainingPairs.user_id,
                ChangeDataTrainingPairs.training_pair_id,
                ChangeDataTrainingPairs.column_name,
                ChangeDataTrainingPairs.old_value,
                ChangeDataTrainingPairs.new_value,
                ChangeDataTrainingPairs.date_edit,
                # TrainingPair.version_set,
            ).all()
            # .join(VOC, ChangeDataVOC.voc_id == VOC.id)
            # .join(User, ChangeDataVOC.user_id == User.id)
            # # .join(Protein, TrainingPair.protein_id == Protein.id)
            # # .join(VOC, TrainingPair.voc_id == VOC.id)
            # .order_by(User.created_it.desc())
            
        


        df = pd.DataFrame(query, columns=["id", "user_id", "training_pair_id", "column_name", "old_value", "new_value", "date_edit"])
        # df = pd.concat([
        #     df.drop(columns="features"),
        #     df["features"].apply(pd.Series)
        # ], axis=1)
        #
        # df = df.apply(pd.to_numeric, errors='coerce')
            # return query
        #
        # df = pd.DataFrame([row._mapping for row in query])
        print("📦 Dataset change_data_TrainingPair crudo:\n", df.shape)
        # print(df)

        # data = preprocess_dataset(df)

        # print("X_train:", data["X_train"].shape)
        # print("X_test:", data["X_test"].shape)
        # print("y_train:", data["y_train"].shape)
        # print("y_test:", data["y_test"].shape)

        df.to_excel(ORIGINAL_DATA / "dataset_change_data_TrainingPair.xlsx", index=False)
        print("✔ 🗂️ Dataset change_data_TrainingPair Guardado.....")
        print("\n")

    finally:
        db.close()



if __name__ == "__main__":
    training_pair()
    smina_training_pair()
    smina_descriptor_pair()
    cov_iobpdb()
    cov_descriptors()
    obp_descriptors()
    mordred_descriptors()

    users()
    sessions()
    news()
    change_data_Protein()
    change_data_VOC()
    change_data_TrainingPair()
