
from sqlalchemy import func, literal, distinct, desc, select, cast, Integer
from sqlalchemy.orm import Session
from app.db.database import SessionLocal
from app.db.models import VOCFeatures, ProteinFeatures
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
    SminaDescriptorsPair,
    ChangeDataTrainingPairs,
    ChangeDataProtein,
    ChangeDataVOC

)
from app.db.crud import (
    count_total_vocs,
    count_total_obps,
    protein_exists,
    voc_exists,
    voc_alls,
    voc_info_by_id,
    voc_info_by_name, 
    vocs_ki_interactions, 
    obp_alls,
    obp_info_by_id,
    obp_info_by_name,
    proteins_ki_interactions, 
    get_voc_features,
    get_mordred_features,
    get_protein_features,
    get_smina_features,
    get_all_voc_features,
    get_all_protein_features,
    get_all_voc_mordred_features,
)
from datetime import datetime, timedelta
import pandas as pd
import pytz

chile_tz = pytz.timezone('America/Santiago')

def voc_features_exist(db: Session, voc_id: int, feature_set: str) -> bool:
    return (
        db.query(VOCFeatures)
        .filter_by(voc_id=voc_id, feature_set=feature_set)
        .first()
        is not None
    )


def save_voc_features(db: Session, voc_id: int, feature_set: str, features: dict):
    record = VOCFeatures(
        voc_id=voc_id,
        feature_set=feature_set,
        features=features
    )
    db.add(record)
    db.commit()


def protein_features_exist(db: Session, protein_id: int, feature_set: str) -> bool:
    return (
        db.query(ProteinFeatures)
        .filter_by(protein_id=protein_id, feature_set=feature_set)
        .first()
        is not None
    )


def save_protein_features(db: Session, protein_id: int, feature_set: str, features: dict):
    record = ProteinFeatures(
        protein_id=protein_id,
        feature_set=feature_set,
        features=features
    )
    db.add(record)
    db.commit()



def get_smina_dataset_filtered(voc_id=None, protein_id=None):
    """
    Retorna dataset combinado:
    1. TrainingPairs filtrados (última versión) con sus SminaTrainingPair features
    2. SminaDescriptorsPair filtrados por nombre, excluyendo los ya presentes en (1)
    """

    db: Session = SessionLocal()
    
    try:
        # =====================
        # CONSULTA 1: TrainingPairs (con prioridad)
        # =====================
        version_num = cast(func.substring(TrainingPair.version_set, 2), Integer)

        subq_pairs = (
            select(
                TrainingPair.id,
                TrainingPair.voc_id,
                TrainingPair.protein_id,
                TrainingPair.affinity,
                TrainingPair.version_set,
                func.row_number().over(
                    partition_by=[TrainingPair.protein_id, TrainingPair.voc_id],
                    order_by=desc(version_num)
                ).label("rn")
            )
            .subquery()
        )

        query1 = (
            select(
                subq_pairs.c.id,
                subq_pairs.c.voc_id,
                subq_pairs.c.protein_id,
                subq_pairs.c.affinity,
                SminaTrainingPair.features,
                subq_pairs.c.version_set,
                VOC.name.label("voc_name"),
                Protein.name.label("protein_name"),
            )
            .join(SminaTrainingPair, SminaTrainingPair.training_pair_id == subq_pairs.c.id)
            .join(VOC, VOC.id == subq_pairs.c.voc_id)
            .join(Protein, Protein.id == subq_pairs.c.protein_id)
            .where(subq_pairs.c.rn == 1)
        )

        # Aplicar filtro por voc_id o protein_id
        if voc_id is not None:
            query1 = query1.where(subq_pairs.c.voc_id == voc_id)
        elif protein_id is not None:
            query1 = query1.where(subq_pairs.c.protein_id == protein_id)

        pairs1 = db.execute(query1).all()
        # print(pairs1)

        df1 = pd.DataFrame(
            pairs1,
            columns=["pair_id", "voc_id", "protein_id", "affinity", "features", "version_set", "voc_name", "protein_name"]
        )

        # Expandir features
        if not df1.empty:
            df1 = pd.concat([
                df1.drop(columns=["features","pair_id", "affinity", "version_set"]),
                df1["features"].apply(pd.Series)
            ], axis=1)

        # Guardar pares ya cubiertos (voc_name, protein_name) para excluirlos de query2
        covered_pairs = set(zip(df1["voc_name"], df1["protein_name"])) if not df1.empty else set()

        # =====================
        # CONSULTA 2: SminaDescriptorsPair
        # =====================
        # query2 = select(SminaDescriptorsPair)

        query2 = select(
            SminaDescriptorsPair.id,
            SminaDescriptorsPair.voc_name,
            SminaDescriptorsPair.protein_name,
            # SminaDescriptorsPair.feature_set,
            SminaDescriptorsPair.features,
            # SminaDescriptorsPair.created_it,
            # SminaDescriptorsPair.last_edit
        )

        if voc_id is not None:
            # Obtener nombre del voc para filtrar por nombre en SminaDescriptorsPair
            voc_name = db.execute(select(VOC.name).where(VOC.id == voc_id)).scalar()
            if voc_name:
                query2 = query2.where(SminaDescriptorsPair.voc_name == voc_name)
        elif protein_id is not None:
            protein_name = db.execute(select(Protein.name).where(Protein.id == protein_id)).scalar()
            if protein_name:
                query2 = query2.where(SminaDescriptorsPair.protein_name == protein_name)

        pairs2 = db.execute(query2).all()

        df2 = pd.DataFrame(
            pairs2,
            columns=["id", "voc_name", "protein_name","features"]
        )

        # Expandir features
        if not df2.empty:
            df2 = pd.concat([
                df2.drop(columns=["features", "id"]),
                df2["features"].apply(pd.Series)
            ], axis=1)

            # ✅ Excluir pares que ya están en df1 (prioridad a TrainingPairs)
            df2 = df2[
                ~df2.apply(lambda row: (row["voc_name"], row["protein_name"]) in covered_pairs, axis=1)
            ]

            # Agregar columnas faltantes que tiene df1 pero no df2
            # for col in ["voc_id", "protein_id"]:
            #     if col not in df2.columns:
            #         df2[col] = None

        # =====================
        # COMBINAR
        # =====================
        if df1.empty and df2.empty:
            return pd.DataFrame()

        df_final = pd.concat([df1, df2], ignore_index=True)
        # df_final = df_final.drop(columns=["Binding_Affinity"])

        return df_final

    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)

    finally:
        db.close()


def build_smina_prediction_dataset(voc_id=None, protein_id=None):
    db: Session = SessionLocal()
    try:
        if voc_id is not None:
            # =====================
            # 1 VOC x N PROTEÍNAS
            # =====================
            smina_voc = get_smina_dataset_filtered(voc_id=voc_id)
            if smina_voc.empty:
                return pd.DataFrame()

            # Features mordred del VOC (dict)
            voc_mordred = get_mordred_features(voc_id)  

            # Todas las proteínas
            all_proteins = get_all_protein_features()  # [(pid, pname, feat_dict)]
            protein_lookup = {pname: feat for pid, pname, feat in all_proteins}
            protein_id_lookup = {pname: pid for pid, pname, feat in all_proteins}  # ← nuevo

            rows = []
            for _, smina_row in smina_voc.iterrows():
                pname = smina_row["protein_name"]
                prot_feat = protein_lookup.get(pname, {})

                row = {}
                # 1. Features mordred del VOC primero
                for k, v in voc_mordred.items():
                    row[k] = v
                # 2. Features de la proteína encima
                for k, v in prot_feat.items():
                    row[k] = v
                # 3. Features smina AL FINAL — sobreescriben cualquier colisión
                for col in smina_voc.columns:
                    row[col] = smina_row[col]

                # ✅ Agregar protein_id desde el lookup si no existe
                if "protein_id" not in row or pd.isna(row.get("protein_id")):
                    row["protein_id"] = protein_id_lookup.get(pname)

                rows.append(row)

            df = pd.DataFrame(rows)
            # df = df.loc[:, (df != 0).any(axis=0)]
            df = df.set_index(["protein_id", "protein_name"])
            return df

        elif protein_id is not None:
            # =====================
            # 1 PROTEÍNA x N VOCS
            # =====================
            smina_obp = get_smina_dataset_filtered(protein_id=protein_id)
            if smina_obp.empty:
                return pd.DataFrame()

            # Features de la proteína (dict)
            protein_feat = get_protein_features(protein_id)

            # Todos los vocs mordred
            all_vocs = get_all_voc_mordred_features()  # [(vid, vname, feat_dict)]
            voc_lookup = {vname: feat for vid, vname, feat in all_vocs}

            rows = []
            for _, smina_row in smina_obp.iterrows():
                vname = smina_row["voc_name"]
                voc_feat = voc_lookup.get(vname, {})

                row = {}
                # 1. Features de la proteína primero
                for k, v in protein_feat.items():
                    row[k] = v
                # 2. Features mordred del VOC encima
                for k, v in voc_feat.items():
                    row[k] = v
                # 3. Features smina AL FINAL — sobreescriben cualquier colisión
                for col in smina_obp.columns:
                    row[col] = smina_row[col]

                rows.append(row)
                # if idx < 3:
                #     print(f"DEBUG fila {idx}: voc_name={vname}, keys={len(row)}")

            # print(f"DEBUG total rows antes de DataFrame: {len(rows)}")  # ← debe ser 253
            df = pd.DataFrame(rows)
            # df = df.loc[:, (df != 0).any(axis=0)]
            # print(f"DEBUG shape DataFrame: {df.shape}")  # ← debe ser 253 x N
            df = df.set_index(["voc_id", "voc_name"])
            return df

        return pd.DataFrame()

    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)

    finally:
        db.close()




def build_prediction_dataset(voc_id=None, protein_id=None):
    db: Session = SessionLocal()
    try:
        if voc_id is not None:
            # =====================
            # 1 VOC x N PROTEÍNAS
            # =====================
            vocs_features = get_voc_features(voc_id)
        # vocs_features_mordred = get_mordred_features(voc.id)


        # protein_rows = get_all_protein_features(predictor.protein_feature_set)
            protein_rows = get_all_protein_features()

            rows = []

            for prot_id, prot_name, prot_feat in protein_rows:
                row = {}

                for k, v in prot_feat.items():
                    # row[f"voc_{k}"] = v
                    row[k] = v
                for k, v in vocs_features.items():
                    # row[f"prot_{k}"] = v
                    row[k] = v

                row["protein_id"] = prot_id
                row["protein_name"] = prot_name
                # row["obp_kd"] = prot_kd
                rows.append(row)

            df = pd.DataFrame(rows).set_index(["protein_id", "protein_name"])
            # df = df.loc[:, (df != 0).any(axis=0)]
            # df = df.set_index(["voc_name", "protein_name"])
            return df

        elif protein_id is not None:
            # =====================
            # 1 PROTEÍNA x N VOCS
            # =====================
            # print(protein_id)
            protein_features = get_protein_features(protein_id)

            # print(f"Features obtenidas: {protein_features}")

            # voc_rows = get_all_voc_features(predictor.voc_feature_set)
            voc_rows = get_all_voc_features()
            # voc_rows_mordred = get_all_voc_mordred_features(predictor.voc_feature_mordred_set)

            rows = []

            for voc_id, voc_name, voc_feat in voc_rows:
                row = {}

                for k, v in voc_feat.items():
                    # row[f"voc_{k}"] = v
                    row[k] = v
                for k, v in protein_features.items():
                    # row[f"prot_{k}"] = v
                    row[k] = v

                row["voc_id"] = voc_id
                row["voc_name"] = voc_name
                rows.append(row)

            df = pd.DataFrame(rows).set_index(["voc_id", "voc_name"])
            # df = df.loc[:, (df != 0).any(axis=0)]
            # print(f"DEBUG shape DataFrame: {df.shape}")  # ← debe ser 253 x N
                    # df = df.set_index(["voc_name", "protein_name"])
            return df

        return pd.DataFrame()

    except Exception as e:
        raise ValueError("No se puede obtener los datos de la db...", e)

    finally:
        db.close()
