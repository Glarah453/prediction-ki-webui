from app.db.database import engine
from app.db.models import Base

import pandas as pd
from sqlalchemy.orm import Session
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
    NewsCategory,
    TrainingPair,
    SminaTrainingPair,
    SminaDescriptorsPair,
    ChangeDataTrainingPairs,
    ChangeDataProtein,
    ChangeDataVOC

)
from app.db.database import SessionLocal
import time
import os
from pathlib import Path

pd.set_option('future.no_silent_downcasting', True)

# Definir una vez
BASE_DIR = Path(__file__).parent.parent.parent
ORIGINAL_DATA_XLSX = BASE_DIR / "original_data" / "XLSX data"



VOC_FEATURE_SET = "padelpy_v1"
PROTEIN_FEATURE_SET = "pypro3_v1"
SMINA_FEATURE_SET = "smina_v1"
VOC_FEATURE_MORDRED_SET = "mordred_v1"

# SMINA_EXCEL = "original_data/dataset_smina - 1458x3057.xlsx"
# VOC_EXCEL = "original_data/cov_descriptors_normalized1.xlsx"
# VOC_EXCEL = "original_data/cov_descriptors_normalized11.xlsx"
USERS_EXCEL = ORIGINAL_DATA_XLSX / "dataset_users.xlsx"

SESSIONS_EXCEL = ORIGINAL_DATA_XLSX / "dataset_sessions.xlsx"

VOC_EXCEL = ORIGINAL_DATA_XLSX / "dataset_cov_descriptors.xlsx"

VOC_IOBPDB_EXCEL = ORIGINAL_DATA_XLSX / "dataset_cov_iobpdb.xlsx"

PROTEIN_EXCEL = ORIGINAL_DATA_XLSX / "dataset_obps_descriptors.xlsx"

VOC_MORDRED_EXCEL = ORIGINAL_DATA_XLSX / "dataset_mordred_descriptors.xlsx"

NEWS_EXCEL = ORIGINAL_DATA_XLSX / "dataset_news.xlsx"

TRAIN_PAIR_EXCEL = ORIGINAL_DATA_XLSX / "dataset_training_pair.xlsx"

SMINA_PAIR_EXCEL = ORIGINAL_DATA_XLSX / "dataset_smina_training_pair.xlsx"

SMINA_DESCRIPTOR_EXCEL = ORIGINAL_DATA_XLSX / "dataset_smina_descriptor_pair.xlsx"

CHANGE_PROTEIN_EXCEL = ORIGINAL_DATA_XLSX / "dataset_change_data_Protein.xlsx"

CHANGE_VOC_EXCEL = ORIGINAL_DATA_XLSX / "dataset_change_data_VOC.xlsx"

CHANGE_TRAIN_PAIR_EXCEL = ORIGINAL_DATA_XLSX / "dataset_change_data_TrainingPair.xlsx"

# VOC_IOBPDB_EXCEL = "original_data/df_obps_covs_info_all_filtrered_recorted.xlsx"
# # PROTEIN_EXCEL = "original_data/pbp_gobp_descriptors11.xlsx"
# PROTEIN_EXCEL = "original_data/pbp_gobp_descriptors111.xlsx"
# TRAIN_EXCEL = "original_data/dataset_original_44_normalized.xlsx"
# TRAIN_EXCEL = "original_data/dataset_trainingpair_proccesed.xlsx"
# SMINA_EXCEL = "original_data/dataset_smina_normalized_renamed.xlsx"
# SMINA_EXCEL = "original_data/dataset_sminatrainingpair_proccesed.xlsx"
# SMINA_DESCRIPTOR_EXCEL = "original_data/dataset_smina_descriptors.xlsx"
# SMINA_EXCEL = "original_data/dataset_smina_normalized_renamed2.xlsx"
# VOC_MORDRED_EXCEL = "original_data/dataset_mordred_ordered.xlsx"
# VOC_MORDRED_EXCEL = "original_data/dataset_mordred_proccesed.xlsx"
# VOC_MORDRED_EXCEL = "original_data/dataset_mordred_ordered2.xlsx"



def read_excel_clean(path, date_cols=None):
    df = pd.read_excel(path)

    if date_cols:
        for col in date_cols:
            if col in df.columns:
                if pd.api.types.is_numeric_dtype(df[col]):
                    # Fallback por si algún Excel viejo aún trae nanosegundos crudos
                    df[col] = pd.to_datetime(df[col], unit="ns", errors="coerce")
                else:
                    df[col] = pd.to_datetime(df[col], errors="coerce")

    # NaN/NaT -> None real (compatible con NULL en SQL)
    df = df.astype(object).where(pd.notnull(df), None)
    return df



# ==============================
# CREATE TABLES
# ==============================
def create_tables():
    Base.metadata.create_all(bind=engine)
    print("✔ Tablas creadas correctamente")


def insert_user_zero(db: Session) -> User:
    user = User(
        # username="user_zero", 
        email=os.getenv("MAIL_USERNAME"), 
        password_hash=os.getenv("PASSWORD_HASH"), 
        photo_url="https://ui-avatars.com/api/?name=user_zero&size=128&background=64748b&color=fff", 
        # country="Chile",
        # institute="UCM",
        role="admin",
        is_verified=True,
    )
    db.add(user)
    user2 = User(
        # username="user_zero", 
        email=os.getenv("MAIL_USERNAME2"), 
        password_hash=os.getenv("PASSWORD_HASH2"), 
        photo_url="https://ui-avatars.com/api/?name=GL&size=128&background=64748b&color=eee", 
        # country="Chile",
        # institute="UCM",
        role="user",
        is_verified=True,
    )
    db.add(user2)
    db.commit()
    print(f"✔  Usuario Insertado!!!")



def load_users(db: Session):
    # df = pd.read_excel(USERS_EXCEL)
    df = read_excel_clean(USERS_EXCEL, date_cols=["code_expires_at", "created_it", "last_edit"])   # antes: pd.read_excel(USERS_EXCEL)

    # base_cols = ["Unnamed: 0","Compound name", "Smiles", "OBPs", "Molecular formula", "compound_id", "ligand_pdb", "ligand_mol2", "ligand_pdbqt"]
    # descriptor_cols = [c for c in df.columns if c not in base_cols]
    # df[descriptor_cols] = df[descriptor_cols].fillna(0).infer_objects(copy=False)
    #
    count = 0
    for _, row in df.iterrows():
        # voc = db.query(VOC).filter_by(name=row["Compound name"]).first()
        # if not voc:
        user = User(
            id=row["id"],
            email=row["email"],
            password_hash=row["password_hash"],
            photo_url=row["photo_url"], 
            role=row["role"],
            is_verified=row["is_verified"],
            verification_code=row["verification_code"],
            code_expires_at=row["code_expires_at"],
            created_it=row["created_it"],
            last_edit=row["last_edit"]
        )
        db.add(user)
        # db.commit()
        db.flush()   # ⬅ NO commit aquí
        # db.refresh(voc)
        # voc = get_or_create_voc(
        #     db, 
        #     row["Compound name"], 
        #     row["Smiles"], 
        #     row["ligand_pdb"], 
        #     row["ligand_mol2"], 
        #     row["ligand_pdbqt"]
        # )

        # exists = (
        #     db.query(VOCFeatures)
        #     .filter_by(voc_id=voc.id, feature_set=VOC_FEATURE_SET)
        #     .first()
        # )
        # if exists:
        #     continue

        # features = row[descriptor_cols].dropna().to_dict()
        # features = row[descriptor_cols].fillna(0).to_dict()
        # features = row[descriptor_cols].to_dict()
        #
        # record = VOCFeatures(
        #     voc_id=voc.id,
        #     feature_set=VOC_FEATURE_SET,
        #     features=features
        # )
        # db.add(record)
        count += 1

    db.commit()
    print(f"✔  {count} Users cargados")


def load_sessions(db: Session):
    # df = pd.read_excel(SESSIONS_EXCEL)
    df = read_excel_clean(SESSIONS_EXCEL, date_cols=["login_session", "logout_session"])   # antes: pd.read_excel(USERS_EXCEL)

    # base_cols = ["Unnamed: 0","Compound name", "Smiles", "OBPs", "Molecular formula", "compound_id", "ligand_pdb", "ligand_mol2", "ligand_pdbqt"]
    # descriptor_cols = [c for c in df.columns if c not in base_cols]
    # df[descriptor_cols] = df[descriptor_cols].fillna(0).infer_objects(copy=False)
    #
    count = 0
    for _, row in df.iterrows():
        # voc = db.query(VOC).filter_by(name=row["Compound name"]).first()
        # if not voc:
        session = Sessions(
            id=row["id"],
            user_id=row["user_id"],
            status=row["status"],
            login_session=row["login_session"], 
            logout_session=row["logout_session"]
        )
        db.add(session)
        # db.commit()
        # db.flush()   # ⬅ NO commit aquí
        # db.refresh(voc)
        # voc = get_or_create_voc(
        #     db, 
        #     row["Compound name"], 
        #     row["Smiles"], 
        #     row["ligand_pdb"], 
        #     row["ligand_mol2"], 
        #     row["ligand_pdbqt"]
        # )

        # exists = (
        #     db.query(VOCFeatures)
        #     .filter_by(voc_id=voc.id, feature_set=VOC_FEATURE_SET)
        #     .first()
        # )
        # if exists:
        #     continue

        # features = row[descriptor_cols].dropna().to_dict()
        # features = row[descriptor_cols].fillna(0).to_dict()
        # features = row[descriptor_cols].to_dict()
        #
        # record = VOCFeatures(
        #     voc_id=voc.id,
        #     feature_set=VOC_FEATURE_SET,
        #     features=features
        # )
        # db.add(record)
        count += 1

    db.commit()
    print(f"✔  {count} Sessions cargados")




# ==============================
# LOAD VOCs + FEATURES
# ==============================
def load_vocs(db: Session):
    # df = pd.read_excel(VOC_EXCEL)
    df = read_excel_clean(VOC_EXCEL, date_cols=["created_it", "last_edit", "created_it_features", "last_edit_features"])   # antes: pd.read_excel(USERS_EXCEL)

    # base_cols = ["Unnamed: 0","Compound name", "Smiles", "compound_id", "ligand_pdb", "ligand_mol2", "ligand_pdbqt"]
    # base_cols = ["id", "user_id","Compound name", "Smiles", "OBPs", "Molecular formula", "compound_id", "ligand_pdb", "ligand_mol2", "ligand_pdbqt"]
    # base_cols = ["id", "user_id", "Compound name", "Smiles", "OBPs", "Molecular formula", "ligand_pdb", "ligand_mol2", "ligand_pdbqt", "created_it", "last_edit", "created_it_features", "last_edit_features", "feature_set", "features"]
    base_cols = ["id", "user_id", "Compound name", "Smiles", "OBPs", "Molecular formula", "ligand_pdb", "ligand_mol2", "ligand_pdbqt", "created_it", "last_edit", "created_it_features", "last_edit_features", "feature_set"]

    descriptor_cols = [c for c in df.columns if c not in base_cols]
    # df[descriptor_cols] = df[descriptor_cols].fillna(0).infer_objects(copy=False)
    df[descriptor_cols] = df[descriptor_cols].fillna(0).apply(pd.to_numeric, errors="coerce").fillna(0)

    count = 0
    for _, row in df.iterrows():
        # voc = db.query(VOC).filter_by(name=row["Compound name"]).first()
        # if not voc:
        voc = VOC(
            id=row["id"],
            user_id=row["user_id"],
            name=row["Compound name"],
            smile=row["Smiles"], 
            obps=row["OBPs"],
            molecular_formula=row["Molecular formula"],
            source_pdb=row["ligand_pdb"],
            source_mol2=row["ligand_mol2"],
            source_pdbqt=row["ligand_pdbqt"],
            created_it=row["created_it"],
            last_edit=row["last_edit"]
        )
        db.add(voc)
        # db.commit()
        db.flush()   # ⬅ NO commit aquí
        # db.refresh(voc)
        # voc = get_or_create_voc(
        #     db, 
        #     row["Compound name"], 
        #     row["Smiles"], 
        #     row["ligand_pdb"], 
        #     row["ligand_mol2"], 
        #     row["ligand_pdbqt"]
        # )

        # exists = (
        #     db.query(VOCFeatures)
        #     .filter_by(voc_id=voc.id, feature_set=VOC_FEATURE_SET)
        #     .first()
        # )
        # if exists:
        #     continue

        # features = row[descriptor_cols].dropna().to_dict()
        # features = row[descriptor_cols].fillna(0).to_dict()
        features = row[descriptor_cols].to_dict()

        record = VOCFeatures(
            user_id=row["user_id"],
            voc_id=voc.id,
            feature_set=row["feature_set"],
            features=features,
            created_it=row["created_it_features"],
            last_edit=row["last_edit_features"],
        )
        db.add(record)
        count += 1

    db.commit()
    print(f"✔  {count} VOCs y descriptores cargados")


def load_vocs_iobpdb(db: Session):
    # df = pd.read_excel(VOC_IOBPDB_EXCEL)
    df = read_excel_clean(VOC_IOBPDB_EXCEL, date_cols=["dated_it"])   # antes: pd.read_excel(USERS_EXCEL)

    # base_cols = ["Unnamed: 0","Compound name", "Smiles", "OBPs", "Molecular formula", "compound_id", "ligand_pdb", "ligand_mol2", "ligand_pdbqt"]
    # descriptor_cols = [c for c in df.columns if c not in base_cols]
    # df[descriptor_cols] = df[descriptor_cols].fillna(0).infer_objects(copy=False)
    #
    count = 0
    for _, row in df.iterrows():
        # voc = db.query(VOC).filter_by(name=row["Compound name"]).first()
        # if not voc:
        voc = VOCiOBPdb(
            id=row["id"],
            user_id=row["user_id"],
            name=row["Compound name"],
            smile=row["Smiles"], 
            cas_number=row["CAS-number"],
            obps=row["OBPs"],
            molecular_formula=row["Molecular formula"],
            dated_it=row["dated_it"]
        )
        db.add(voc)
        # db.commit()
        # db.flush()   # ⬅ NO commit aquí
        # db.refresh(voc)
        # voc = get_or_create_voc(
        #     db, 
        #     row["Compound name"], 
        #     row["Smiles"], 
        #     row["ligand_pdb"], 
        #     row["ligand_mol2"], 
        #     row["ligand_pdbqt"]
        # )

        # exists = (
        #     db.query(VOCFeatures)
        #     .filter_by(voc_id=voc.id, feature_set=VOC_FEATURE_SET)
        #     .first()
        # )
        # if exists:
        #     continue

        # features = row[descriptor_cols].dropna().to_dict()
        # features = row[descriptor_cols].fillna(0).to_dict()
        # features = row[descriptor_cols].to_dict()
        #
        # record = VOCFeatures(
        #     voc_id=voc.id,
        #     feature_set=VOC_FEATURE_SET,
        #     features=features
        # )
        # db.add(record)
        count += 1

    db.commit()
    print(f"✔  {count} VOCs iOBPdb cargados")


# ==============================
# LOAD PROTEINS + FEATURES
# ==============================
def load_proteins(db: Session):
    # df = pd.read_excel(PROTEIN_EXCEL)
    df = read_excel_clean(PROTEIN_EXCEL, date_cols=["created_it", "last_edit", "created_it_features", "last_edit_features"])   # antes: pd.read_excel(USERS_EXCEL)

    # base_cols = ["Binding Protein Name", "AA Sequence W/O signal peptide", "protein_pdb", "protein_pdbqt"]
    # base_cols = ["Binding Protein Name", "Binding Protein Type", "Source(s)", "Binding Assay", "Binding Value: Units", "Species", "AA Sequence", "AA Sequence W/O signal peptide", "Cystine count", "Accession number / ID", "UniProtID", "protein_pdb", "protein_pdbqt"]

    # base_cols = ["id", "user_id", "Binding Protein Name", "Binding Protein Type", "Source(s)", "Binding Assay", "Binding Value: Units", "Species", "AA Sequence", "AA Sequence W/O signal peptide", "Cystine count", "Accession number / ID", "UniProtID", "protein_pdb", "protein_pdbqt", "is_new", "created_it", "last_edit", "created_it_features", "last_edit_features", "feature_set", "features"]
    base_cols = ["id", "user_id", "Binding Protein Name", "Binding Protein Type", "Source(s)", "Binding Assay", "Binding Value: Units", "Species", "AA Sequence", "AA Sequence W/O signal peptide", "Cystine count", "Accession number / ID", "UniProtID", "protein_pdb", "protein_pdbqt", "is_new", "created_it", "last_edit", "created_it_features", "last_edit_features", "feature_set"]


    descriptor_cols = [c for c in df.columns if c not in base_cols]
    # df[descriptor_cols] = df[descriptor_cols].fillna(0).infer_objects(copy=False)
    df[descriptor_cols] = df[descriptor_cols].fillna(0).apply(pd.to_numeric, errors="coerce").fillna(0)

    count = 0
    for _, row in df.iterrows():
        # protein = get_or_create_protein(
        #     db,
        #     row["Binding Protein Name"],
        #     row["AA Sequence W/O signal peptide"],
        #     row["protein_pdb"],
        #     row["protein_pdbqt"]
        # )
        #
        # protein = db.query(Protein).filter_by(name=row["Binding Protein Name"]).first()
        # if not protein:
            # protein = Protein(name=name, sequence=sequence, is_new=False)
        protein = Protein(
            id=row["id"],
            user_id=row["user_id"],
            name=row["Binding Protein Name"],
            sequence=row["AA Sequence W/O signal peptide"],
            binding_protein_type=row["Binding Protein Type"],
            source_paper=row["Source(s)"],
            binding_assay=row["Binding Assay"],
            binding_value_units=row["Binding Value: Units"],
            species=row["Species"],
            aa_sequence_signal_peptide=row["AA Sequence"],
            cystine_count=row["Cystine count"],
            assession_number_id=row["Accession number / ID"],
            unitprot_id=row["UniProtID"],
            source_pdb=row["protein_pdb"],
            source_pdbqt=row["protein_pdbqt"],
            is_new=row["is_new"],
            created_it=row["created_it"],
            last_edit=row["last_edit"]
        )
        db.add(protein)
        # db.commit()
        db.flush()   # ⬅ NO commit aquí
        # db.refresh(protein)

    # exists = (
    #     db.query(ProteinFeatures)
    #     .filter_by(
    #         protein_id=protein.id,
    #         feature_set=PROTEIN_FEATURE_SET
    #     )
    #     .first()
    # )
    # if exists:
    #     continue

    # features = row[descriptor_cols].dropna().to_dict()
    # features = row[descriptor_cols].fillna(0).to_dict()
        features = row[descriptor_cols].to_dict()

        record = ProteinFeatures(
            user_id=row["user_id"],
            protein_id=protein.id,
            feature_set=row["feature_set"],
            features=features,
            created_it=row["created_it_features"],
            last_edit=row["last_edit_features"],
        )
        db.add(record)
        count += 1

    db.commit()
    print(f"✔  {count} Proteínas y descriptores cargados")


def load_vocs_features_mordred(db: Session):
    # df = pd.read_excel(VOC_MORDRED_EXCEL)
    df = read_excel_clean(VOC_MORDRED_EXCEL, date_cols=["created_it", "last_edit"])   # antes: pd.read_excel(USERS_EXCEL)

    # base_cols = ["Compound name"]
    # base_cols = ["id", "user_id", "voc_id", "feature_set", "features", "created_it", "last_edit"]
    base_cols = ["id", "user_id", "voc_id", "feature_set", "created_it", "last_edit"]
    descriptor_cols = [c for c in df.columns if c not in base_cols]
    # df[descriptor_cols] = df[descriptor_cols].fillna(0).infer_objects(copy=False)
    df[descriptor_cols] = df[descriptor_cols].fillna(0).apply(pd.to_numeric, errors="coerce").fillna(0)

    count = 0
    for _, row in df.iterrows():
        # voc = get_or_create_voc(db, row["Compound name"])
        # voc = db.query(VOC).filter_by(name=row["Compound name"]).first()

        # exists = (
        #     db.query(VOCFeaturesMordred)
        #     .filter_by(voc_id=voc.id, feature_set=VOC_FEATURE_MORDRED_SET)
        #     .first()
        # )
        # if exists:
        #     continue

        # features = row[descriptor_cols].dropna().to_dict()
        # features = row[descriptor_cols].fillna(0).to_dict()
        features = row[descriptor_cols].to_dict()

        record = VOCFeaturesMordred(
            id=row["id"],
            user_id=row["user_id"],
            voc_id=row["voc_id"],
            feature_set=row["feature_set"],
            created_it=row["created_it"],
            last_edit=row["last_edit"],
            features=features
        )
        db.add(record)
        count += 1

    db.commit()
    print(f"✔  {count} Descriptores de Mordred cargados")




def load_news(db: Session):
    # df = pd.read_excel(NEWS_EXCEL)
    df = read_excel_clean(NEWS_EXCEL, date_cols=["created_at", "updated_at", "published_at"])   # antes: pd.read_excel(USERS_EXCEL)

    count = 0
    for _, row in df.iterrows():
        # voc = db.query(VOC).filter_by(name=row["Compound name"]).first()
        # protein = db.query(Protein).filter_by(name=row["protein_name"]).first()
        #
        # if not voc or not protein:
        #     print(f"No se encuentra este VOC {row['Compound name']} o Proteina {row['protein_name']}")
        #     continue

        # exists = (
        #     db.query(TrainingPair)
        #     .filter_by(voc_id=voc.id, protein_id=protein.id)
        #     .first()
        # )
        # if exists:
        #     continue

        new = News(
            id=row["id"],
            title=row["title"],
            slug=row["slug"],
            summary=row["summary"],
            body=row["body"],
            # category=row["category"],
            category=NewsCategory(row["category"]),  # 🔹 reconstruye el enum desde el valor
            cover_image=row["cover_image"],
            is_published=row["is_published"],
            is_featured=row["is_featured"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            published_at=row["published_at"],
            author_id=row["author_id"]
        )
        db.add(new)
        count += 1

    db.commit()
    print(f"✔  {count} News cargados")



# ==============================
# LOAD TRAINING PAIRS
# ==============================
def load_training_pairs(db: Session):
    # df = pd.read_excel(TRAIN_PAIR_EXCEL)
    df = read_excel_clean(TRAIN_PAIR_EXCEL, date_cols=["created_it", "last_edit"])   # antes: pd.read_excel(USERS_EXCEL)

    count = 0
    for _, row in df.iterrows():
        # voc = db.query(VOC).filter_by(name=row["Compound name"]).first()
        # protein = db.query(Protein).filter_by(name=row["protein_name"]).first()
        #
        # if not voc or not protein:
        #     print(f"No se encuentra este VOC {row['Compound name']} o Proteina {row['protein_name']}")
        #     continue

        # exists = (
        #     db.query(TrainingPair)
        #     .filter_by(voc_id=voc.id, protein_id=protein.id)
        #     .first()
        # )
        # if exists:
        #     continue

        pair = TrainingPair(
            id=row["id"],
            user_id=row["user_id"],
            voc_id=row["voc_id"],
            protein_id=row["protein_id"],
            ic50=row["ic50"],
            affinity=row["affinity"],
            version_set=row["version_set"],
            created_it=row["created_it"],
            last_edit=row["last_edit"]
        )
        db.add(pair)
        count += 1

    db.commit()
    print(f"✔  {count} Pairs de entrenamiento cargados")


# ==============================
# LOAD SMINA TRAINING PAIRS
# ==============================

def load_smina_training_pairs(db: Session):
    # df = pd.read_excel(SMINA_PAIR_EXCEL)
    df = read_excel_clean(SMINA_PAIR_EXCEL, date_cols=["created_it", "last_edit"])   # antes: pd.read_excel(USERS_EXCEL)

    # base_cols = ["Compound name", "protein_name", "affinity"]
    # base_cols = ["user_id","training_pair_id","voc_id", "protein_id"]
    # base_cols = ["id", "user_id", "training_pair_id", "voc_id", "protein_id", "feature_set", "features", "created_it", "last_edit"]
    base_cols = ["id", "user_id", "training_pair_id", "voc_id", "protein_id", "feature_set", "created_it", "last_edit"]
    descriptor_cols = [c for c in df.columns if c not in base_cols]
    # df[descriptor_cols] = df[descriptor_cols].fillna(0).infer_objects(copy=False)
    df[descriptor_cols] = df[descriptor_cols].fillna(0).apply(pd.to_numeric, errors="coerce").fillna(0)
    
    count = 0
    for _, row in df.iterrows():
        # voc = db.query(VOC).filter_by(id=row["voc_id"]).first()
        #
        # # protein_name = row["protein_name"].replace("_", " ")
        # protein = db.query(Protein).filter_by(id=row["protein_id"]).first()
        #
        # if not voc or not protein:
        #     print(f"No se encuentra este VOC {row['Compound name']} o Proteina {protein_name}")
        #     continue

        # 🔹 buscar el training pair correspondiente
        # training_pair = (
        #     db.query(TrainingPair)
        #     .filter_by(voc_id=voc.id, protein_id=protein.id)
        #     .first()
        # )

        # if not training_pair:
        #     print(f"No existe TrainingPair para {row['Compound name']} - {protein_name}")
        #     continue

        features = row[descriptor_cols].to_dict()

        pair = SminaTrainingPair(
            id=row["id"],   # 🔹 relación directa
            user_id=row["user_id"],   # 🔹 relación directa
            training_pair_id=row["training_pair_id"],   # 🔹 relación directa
            voc_id=row["voc_id"],
            protein_id=row["protein_id"],
            feature_set=row["feature_set"],
            features=features,
            created_it=row["created_it"],
            last_edit=row["last_edit"]
        )

        db.add(pair)
        count += 1

    db.commit()
    print(f"✔  {count} SminaPairs de entrenamiento cargados")


# ==============================
# LOAD SMINA DESCRIPTORS PAIRS
# ==============================
def load_smina_descriptors_pairs(db: Session):
    start_time = time.time()
    # df = pd.read_excel(SMINA_DESCRIPTOR_EXCEL)
    df = read_excel_clean(SMINA_DESCRIPTOR_EXCEL, date_cols=["created_it", "last_edit"])   # antes: pd.read_excel(USERS_EXCEL)

    # base_cols = ["Compound Name", "protein_name", "affinity"]
    # base_cols = ["id", "voc_name", "protein_name", "feature_set", "features", "created_it", "last_edit"]
    base_cols = ["id", "voc_name", "protein_name", "feature_set", "created_it", "last_edit"]
    descriptor_cols = [c for c in df.columns if c not in base_cols]
    # df[descriptor_cols] = df[descriptor_cols].fillna(0).infer_objects(copy=False)
    df[descriptor_cols] = df[descriptor_cols].fillna(0).apply(pd.to_numeric, errors="coerce").fillna(0)
    
    count = 0
    for _, row in df.iterrows():
        # if count % 1000 == 0: # Mostramos cada 10 filas o al final
        #     print("filas ingresadas: ", count)
        # voc = db.query(VOC).filter_by(name=row["Compound name"]).first()

        protein_name = row["protein_name"].replace("_", " ")
        # protein = db.query(Protein).filter_by(name=protein_name).first()

        # if not voc or not protein:
        #     print(f"No se encuentra este VOC {row['Compound name']} o Proteina {protein_name}")
        #     continue

        # 🔹 buscar el training pair correspondiente
        # training_pair = (
        #     db.query(TrainingPair)
        #     .filter_by(voc_id=voc.id, protein_id=protein.id)
        #     .first()
        # )
        #
        # if not training_pair:
        #     print(f"No existe TrainingPair para {row['Compound name']} - {protein_name}")
        #     continue

        features = row[descriptor_cols].to_dict()

        pair = SminaDescriptorsPair(
            id=row['id'],
            voc_name=row['voc_name'],
            protein_name=protein_name,
            feature_set=row['feature_set'],
            features=features,
            created_it=row['created_it'],
            last_edit=row['last_edit']
        )

        db.add(pair)
        count += 1

    db.commit()
    end_time  = time.time()
    print("Tiempo: ", end_time - start_time)
    print(f"✔  {count} SminaDescriptorsPair de entrenamiento cargados")




def load_change_data_Protein(db: Session):
    # df = pd.read_excel(CHANGE_PROTEIN_EXCEL)
    df = read_excel_clean(CHANGE_PROTEIN_EXCEL, date_cols=["date_edit"])   # antes: pd.read_excel(USERS_EXCEL)

    count = 0
    for _, row in df.iterrows():
        # voc = db.query(VOC).filter_by(name=row["Compound name"]).first()
        # protein = db.query(Protein).filter_by(name=row["protein_name"]).first()
        #
        # if not voc or not protein:
        #     print(f"No se encuentra este VOC {row['Compound name']} o Proteina {row['protein_name']}")
        #     continue

        # exists = (
        #     db.query(TrainingPair)
        #     .filter_by(voc_id=voc.id, protein_id=protein.id)
        #     .first()
        # )
        # if exists:
        #     continue

        pair = ChangeDataProtein(
            id=row["id"],
            user_id=row["user_id"],
            protein_id=row["protein_id"],
            column_name=row["column_name"],
            old_value=row["old_value"],
            new_value=row["new_value"],
            date_edit=row["date_edit"]
        )
        db.add(pair)
        count += 1

    db.commit()
    print(f"✔  {count} ChangeDataProtein cargados")



def load_change_data_VOC(db: Session):
    # df = pd.read_excel(CHANGE_VOC_EXCEL)
    df = read_excel_clean(CHANGE_VOC_EXCEL, date_cols=["date_edit"])   # antes: pd.read_excel(USERS_EXCEL)

    count = 0
    for _, row in df.iterrows():
        # voc = db.query(VOC).filter_by(name=row["Compound name"]).first()
        # protein = db.query(Protein).filter_by(name=row["protein_name"]).first()
        #
        # if not voc or not protein:
        #     print(f"No se encuentra este VOC {row['Compound name']} o Proteina {row['protein_name']}")
        #     continue

        # exists = (
        #     db.query(TrainingPair)
        #     .filter_by(voc_id=voc.id, protein_id=protein.id)
        #     .first()
        # )
        # if exists:
        #     continue

        pair = ChangeDataVOC(
            id=row["id"],
            user_id=row["user_id"],
            voc_id=row["voc_id"],
            column_name=row["column_name"],
            old_value=row["old_value"],
            new_value=row["new_value"],
            date_edit=row["date_edit"]
        )
        db.add(pair)
        count += 1

    db.commit()
    print(f"✔  {count} ChangeDataVOC cargados")    



def load_change_data_TrainingPair(db: Session):
    # df = pd.read_excel(CHANGE_TRAIN_PAIR_EXCEL)
    df = read_excel_clean(CHANGE_TRAIN_PAIR_EXCEL, date_cols=["date_edit"])   # antes: pd.read_excel(USERS_EXCEL)

    count = 0
    for _, row in df.iterrows():
        # voc = db.query(VOC).filter_by(name=row["Compound name"]).first()
        # protein = db.query(Protein).filter_by(name=row["protein_name"]).first()
        #
        # if not voc or not protein:
        #     print(f"No se encuentra este VOC {row['Compound name']} o Proteina {row['protein_name']}")
        #     continue

        # exists = (
        #     db.query(TrainingPair)
        #     .filter_by(voc_id=voc.id, protein_id=protein.id)
        #     .first()
        # )
        # if exists:
        #     continue

        pair = ChangeDataTrainingPairs(
            id=row["id"],
            user_id=row["user_id"],
            training_pair_id=row["training_pair_id"],
            column_name=row["column_name"],
            old_value=row["old_value"],
            new_value=row["new_value"],
            date_edit=row["date_edit"]
        )
        db.add(pair)
        count += 1

    db.commit()
    print(f"✔  {count} ChangeDataTrainingPairs cargados")


# ==============================
# MAIN
# ==============================
def main():
    # Base.metadata.create_all(bind=engine)
    # print("✔ Tablas creadas correctamente")

    db = SessionLocal()
    try:
        start_time = time.time()
        create_tables()
        # insert_user_zero(db)
        load_users(db)
        load_sessions(db)
        load_vocs(db)
        load_vocs_iobpdb(db)
        load_proteins(db)
        load_vocs_features_mordred(db)
        load_training_pairs(db)
        load_smina_training_pairs(db)
        # create_smina_pairs()
        load_smina_descriptors_pairs(db)

        load_change_data_Protein(db)
        load_change_data_VOC(db)
        load_change_data_TrainingPair(db)
        load_news(db)

        end_time = time.time()
        print("Time total: ", end_time - start_time)
    finally:
        db.close()

if __name__ == "__main__":
    main()
