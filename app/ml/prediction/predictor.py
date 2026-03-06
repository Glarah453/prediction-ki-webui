# app/ml/prediction/predictor.py

import numpy as np
import pandas as pd
# from sqlalchemy.orm import Session
from app.db.crud import (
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
)
# from app.db.models import VOC, Protein, VOCFeatures, ProteinFeatures
from app.ml.registry.model_registry import ModelRegistry
from app.ml.features.protein_features import generate_protein_features
from app.ml.features.voc_features import generate_voc_features


class KiPredictor:
        
    # def __init__(self,  db: Session, model_name: str = None):
    # def __init__(self, model_name: str = None):
    def __init__(self, model_bundle):
        # self.db = db
        # self.registry = ModelRegistry()

        # self.model = model_bundle["model"]
        # self.scaler = model_bundle["scaler"]
        # self.feature_config = model_bundle["feature_config"]
        # print(model_name)

        # if model_name:
        #     # model_bundle = registry.get(model_name)
        #     self.model, self.scaler, self.feature_config = (
        #         self.registry.get(model_name)
        #     )
        # else:
        #     self.model, self.scaler, self.feature_config = (
        #         self.registry.get_default()
        #     )

        self.model = model_bundle["model"]
        self.scaler = model_bundle["scaler"]
        self.feature_config = model_bundle["feature_config"]

        self.voc_feature_set = self.feature_config["voc_feature_set"]
        self.protein_feature_set = self.feature_config["protein_feature_set"]
        self.voc_feature_mordred_set = "mordred_v1"
        self.n_data_set = self.feature_config['n_data']
        self.expected_features = self.feature_config["features"]



    def build_feature_vector(self, voc_id: int, protein_id: int) -> pd.DataFrame:
        # voc_feat = self._get_voc_features(voc_id)
        # prot_feat = self._get_protein_features(protein_id)
        voc_feat = get_voc_features(voc_id)
        prot_feat = get_protein_features(protein_id)

        row = {}

        for k, v in voc_feat.items():
            # row[f"voc_{k}"] = v
            row[k] = v
        for k, v in prot_feat.items():
            # row[f"prot_{k}"] = v
            row[k] = v

        df = pd.DataFrame([row])

        # Alinear con features del modelo
        df = df.reindex(columns=self.expected_features, fill_value=0)

        return df


    # def build_smina_feature_vector(self, voc_name: str, protein_name: str) -> pd.DataFrame:
    def build_smina_feature_vector(self, voc_id: int, protein_id: int) -> pd.DataFrame:
        # voc_feat = self._get_voc_features(voc_id)
        # prot_feat = self._get_protein_features(protein_id)
        try:
            voc_mordred_feat = get_mordred_features(voc_id)
            prot_feat = get_protein_features(protein_id)
            smina_feat = get_smina_features(voc_id, protein_id)

            row = {}

            for k, v in voc_mordred_feat.items():
                # row[f"voc_{k}"] = v
                row[k] = v
            for k, v in prot_feat.items():
                # row[f"prot_{k}"] = v
                row[k] = v
            for k, v in smina_feat.items():
                # row[f"prot_{k}"] = v
                row[k] = v

            df = pd.DataFrame([row])

            df = df.reindex(
                columns=self.expected_features,
                fill_value=0
            )

            return df

        except Exception as e:
            error = str(e)



    def build_batch_features_new_protein(
        self,
        vocs: list,
        protein_name: str,
        protein_sequence: str
    ) -> tuple[pd.DataFrame, list]:
        """
        Construye el dataset batch:
        proteína nueva × todos los VOCs
        """
        
        # exists = (
        #     self.db.query(Protein)
        #     .filter_by(
        #         name=protein_name,
        #         sequence=protein_sequence
        #     )
        #     .first()
        # )
        exists = protein_exists(protein_name, protein_sequence)

        if exists:
            raise ValueError(f"La Proteina {protein_name} ya se encuentra en la base de datos!!!")
            # continue


        # proteína features UNA VEZ
        prot_feat = generate_protein_features(protein_sequence)

        # Todos los features de VOCs
        voc_rows = get_all_voc_features(self.voc_feature_set)

        rows = []
        voc_ids = []
        voc_names = []

        # for voc in vocs:
        for voc_id, voc_name, voc_feat in voc_rows:
            # voc_feat = self._get_voc_features(voc.id)
            # voc_feat = get_voc_features(voc.id)

            row = {}

            # VOC descriptors
            for k, v in voc_feat.items():
                row[k] = v

            # Protein descriptors (sin prefijo)
            for k, v in prot_feat.items():
                row[k] = v

            # row["voc_id"] = voc_id
            # row["voc_name"] = voc_name
            rows.append(row)
            voc_ids.append(voc_id)
            voc_names.append(voc_name)

        df = pd.DataFrame(rows)
        # df = pd.DataFrame(rows).set_index(["voc_id", "voc_name"])

        # alineación estricta (CLAVE)
        df = df.reindex(
            columns=self.expected_features,
            fill_value=0
        )

        return df, voc_ids, voc_names


    def rank_new_protein(
        self,
        protein_name: str,
        protein_sequence: str,
        vocs: list,
        kd: float | None = None,
        npn: float | None = None,
        top_k: int | None = None
    ) -> pd.DataFrame:

        X, voc_ids, voc_names = self.build_batch_features_new_protein(
            vocs=vocs,
            protein_name=protein_name,
            protein_sequence=protein_sequence
        )

        # escalar UNA VEZ
        X_scaled = self.scaler.transform(X)

        # predecir UNA VEZ
        y_pred = self.model.predict(X_scaled)

        ki_nM = 10 ** (-y_pred) * 1e9
        ki_uM = 10 ** (-y_pred) * 1e6

        # reemplazar None por 0
        kd = kd or 0
        npn = npn or 0

        # evitar división por 0
        if kd == 0:
            ic50_uM = ki_uM
        else:
            ic50_uM = ki_uM * (1 + (npn / kd))
        # ki_nM = 10**(9 - y_pred)


        df = pd.DataFrame({
            "Protein": protein_name,
            "voc_id": voc_ids,
            "VOC": voc_names,
            "Affinity_log": y_pred,
            "Ki_nM": ki_nM,
            "Ki_uM": ki_uM,
            "ic50_uM": ic50_uM
        })

        return df.sort_values(
            "Affinity_log",
            ascending=False
        ).head(top_k)


    def build_batch_features_new_voc(
        self,
        proteins: list,
        voc_name: str,
        voc_smile: str
    ) -> tuple[pd.DataFrame, list]:
        """
        Construye el dataset batch:
        VOC nuevo × todas las proteínas
        """

        # exists = (
        #     self.db.query(VOC)
        #     .filter_by(
        #         # name=protein_name,
        #         smile=voc_smile
        #     )
        #     .first()
        # )
        
        exists = voc_exists(voc_smile)

        if exists:
            raise ValueError(f"El VOC {voc_name} con SMILE '{voc_smile}' ya se encuentra en la base de datos!!!")
            # continue

        # print("smile: ", voc_smile)

        # VOC Features UNA VEZ
        voc_feat = generate_voc_features(voc_smile)

        # todos los features de proteins
        protein_rows = get_all_protein_features(self.protein_feature_set)

        rows = []
        prot_ids = []
        prot_names = []
        prot_kds = []

        # for prot in proteins:
        for prot_id, prot_name, prot_kd, prot_feat in protein_rows:
            # prot_feat = self._get_protein_features(prot.id)
            # prot_feat = get_protein_features(prot.id)

            row = {}

            # Protein descriptors
            for k, v in prot_feat.items():
                row[k] = v

            # VOC descriptors (sin prefijo)
            for k, v in voc_feat.items():
                row[k] = v

            rows.append(row)
            prot_ids.append(prot_id)
            prot_names.append(prot_name)
            prot_kds.append(prot_kd)

        df = pd.DataFrame(rows)
        # df = pd.DataFrame(rows).set_index(["obp_id", "obp_name"])

        # alineación estricta (CLAVE)
        df = df.reindex(
            columns=self.expected_features,
            fill_value=0
        )

        return df, prot_ids, prot_names, prot_kds


    def rank_new_voc(
        self,
        voc_name: str,
        voc_smile: str,
        proteins: list,
        npn: float | None = None,
        top_k: int | None = None
    ) -> pd.DataFrame:

        X, protein_ids, protein_names, protein_kds = self.build_batch_features_new_voc(
            proteins=proteins,
            voc_name=voc_name,
            voc_smile=voc_smile
        )

        # escalar UNA VEZ
        X_scaled = self.scaler.transform(X)

        # predecir UNA VEZ
        y_pred = self.model.predict(X_scaled)

        ki_nM = 10 ** (-y_pred) * 1e9
        ki_uM = 10 ** (-y_pred) * 1e6

        # reemplazar None por 0
        # kd = kd or 0
        npn = npn or 0

        # protein_kds = np.array(protein_kds)  # 🔑 convertir lista a array
        protein_kds = np.array([kd if kd is not None else 0 for kd in protein_kds])

        # evitar división por 0
        if npn == 0:
            ic50_uM = ki_uM
        else:
            # ic50_uM = ki_uM * (1 + (npn / protein_kds))
            ic50_uM = ki_uM * (1 + np.divide(npn, protein_kds, out=np.zeros_like(protein_kds, dtype=float), where=protein_kds!=0))
        # ki_nM = 10**(9 - y_pred)


        df = pd.DataFrame({
            "VOC": voc_name,
            "protein_id": protein_ids,
            "Protein": protein_names,
            "Affinity_log": y_pred,
            "Ki_nM": ki_nM,
            "Ki_uM": ki_uM,
            "ic50_uM": ic50_uM
        })

        return df.sort_values(
            "Affinity_log",
            ascending=False
        ).head(top_k)


    def predict(
        self,
        voc_id: int,
        protein_id: int,
        kd: float | None = None,
        npn: float | None = None
    ):
        X = self.build_feature_vector(voc_id, protein_id)
        X_scaled = self.scaler.transform(X)

        # print("Non-zero features:", (X != 0).sum().sum())
        # print("Total features:", X.shape[1])


        y_pred = self.model.predict(X_scaled)

        # inversa del log si quieres Ki real
        ki_nM = 10 ** (-y_pred) * 1e9
        ki_uM = 10 ** (-y_pred) * 1e6

        # reemplazar None por 0
        kd = kd or 0
        npn = npn or 0

        # evitar división por 0
        if kd == 0:
            ic50_uM = ki_uM
        else:
            ic50_uM = ki_uM * (1 + (npn / kd))
        # ki_nM = 10**(9 - y_pred)

        return {
            "Affinity_log": float(y_pred[0]),
            "Ki_nM": float(ki_nM[0]),
            "ic50_uM": float(ic50_uM[0]),
            "Ki_uM": float(ki_uM[0])
        }

    # def predict_smina(self, voc_name: str, protein_name: str):
    def predict_smina(
        self,
        voc_id: int,
        protein_id: int,
        kd: float | None = None,
        npn: float | None = None
    ):
        # X = self.build_smina_feature_vector(voc_name, protein_name)
        X = self.build_smina_feature_vector(voc_id, protein_id)

        if X is None or X.empty:
            raise ValueError("Feature vector SMINA vacío, No existe la combinación compuesto–proteína para el Modelo LightGBM, Pruebe con Xgboost.")

        # print("SMINA features:", X.shape)
        # print("Expected features:", len(self.expected_features))
        # print("Non-zero:", (X != 0).sum().sum())
        #
        X_scaled = self.scaler.transform(X)

        # print("Non-zero features:", (X != 0).sum().sum())
        # print("Total features:", X.shape[1])


        y_pred = self.model.predict(X_scaled)

        # inversa del log si quieres Ki real
        ki_nM = 10 ** (-y_pred) * 1e9
        ki_uM = 10 ** (-y_pred) * 1e6

        # reemplazar None por 0
        kd = kd or 0
        npn = npn or 0

        # evitar división por 0
        if kd == 0:
            ic50_uM = ki_uM
        else:
            ic50_uM = ki_uM * (1 + (npn / kd))
        # ki_nM = 10**(9 - y_pred)

        return {
            "Affinity_log": float(y_pred[0]),
            "Ki_nM": float(ki_nM[0]),
            "ic50_uM": float(ic50_uM[0]),
            "Ki_uM": float(ki_uM[0])
        }



    # def predict_evaluation(self, df):
    #     pass
