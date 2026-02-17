# app/ml/prediction/predictor.py

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.db.models import VOC, Protein, VOCFeatures, ProteinFeatures
from app.ml.registry.model_registry import ModelRegistry
from app.ml.features.protein_features import generate_protein_features
from app.ml.features.voc_features import generate_voc_features


class KiPredictor:

    # def __init__(self, db: Session, model_name: str = None):
    #     self.db = db
    #     self.registry = ModelRegistry()
    #     # self.model, self.scaler, self.feature_config = self.registry.load_model(model_name)
    #
    #     if model_name:
    #         self.model, self.scaler, self.feature_config = (
    #             self.registry.load_model(model_name)
    #         )
    #     else:
    #         self.model, self.scaler, self.feature_config = (
    #             self.registry.load_model()
    #         )
    #
    #     self.voc_feature_set = self.feature_config["voc_feature_set"]
    #     self.protein_feature_set = self.feature_config["protein_feature_set"]
    #     self.expected_features = self.feature_config["features"]
        
    def __init__(self,  db: Session, model_name: str = None):
        self.db = db
        self.registry = ModelRegistry()

        # self.model = model_bundle["model"]
        # self.scaler = model_bundle["scaler"]
        # self.feature_config = model_bundle["feature_config"]
        # print(model_name)

        if model_name:
            # model_bundle = registry.get(model_name)
            self.model, self.scaler, self.feature_config = (
                self.registry.get(model_name)
            )
        else:
            self.model, self.scaler, self.feature_config = (
                self.registry.get_default()
            )

        self.voc_feature_set = self.feature_config["voc_feature_set"]
        self.protein_feature_set = self.feature_config["protein_feature_set"]
        self.n_data_set = self.feature_config['n_data']
        self.expected_features = self.feature_config["features"]

    def _get_voc_features(self, voc_id: int) -> dict:
        rec = (
            self.db.query(VOCFeatures)
            .filter_by(voc_id=voc_id, feature_set=self.voc_feature_set)
            # .one_or_none()
            .first()
        )
        if not rec:
            raise ValueError("VOC features not found")
        return rec.features

    def _get_protein_features(self, protein_id: int) -> dict:
        rec = (
            self.db.query(ProteinFeatures)
            .filter_by(
                protein_id=protein_id,
                feature_set=self.protein_feature_set
            )
            .first()
        )
        if not rec:
            raise ValueError("Protein features not found")
        return rec.features

    def build_feature_vector(self, voc_id: int, protein_id: int) -> pd.DataFrame:
        voc_feat = self._get_voc_features(voc_id)
        prot_feat = self._get_protein_features(protein_id)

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

    # def build_feature_vector_evaluation(self) -> pd.DataFrame:
    #     pairs = self.db.query(TrainingPair).all()
    #     voc_feat = self._get_voc_features(voc_id)
    #     prot_feat = self._get_protein_features(protein_id)
    #
    #     row = {}
    #
    #     for k, v in voc_feat.items():
    #         # row[f"voc_{k}"] = v
    #         row[k] = v
    #     for k, v in prot_feat.items():
    #         # row[f"prot_{k}"] = v
    #         row[k] = v
    #
    #     df = pd.DataFrame([row])
    #
    #     # Alinear con features del modelo
    #     df = df.reindex(columns=self.expected_features, fill_value=0)
    #
    #     return df
    #

    def build_smina_feature_vector(self, voc_name: str, protein_name: str) -> pd.DataFrame:
        # voc_feat = self._get_voc_features(voc_id)
        # prot_feat = self._get_protein_features(protein_id)
        try:

            self.df_smina = pd.read_excel("original_data/dataset_smina - 1458x3057.xlsx")
            df_smina = self.df_smina

            filtro = (
                (df_smina['Compound name'] == voc_name) &
                (df_smina['proteina'] == protein_name)
            )

            resultado = df_smina[filtro]

            if resultado.empty:
                # return "La combinación no existe"
                raise ValueError("No existe la combinación compuesto–proteína para el Modelo LightGBM, Pruebe con Xgboost")

            dataset_predictivo = resultado.drop(['Compound name', 'proteina', 'Binding_Affinity'], axis=1)

            dataset_predictivo = dataset_predictivo.reindex(
                columns=self.expected_features,
                fill_value=0
            )

            return dataset_predictivo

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
        
        exists = (
            self.db.query(Protein)
            .filter_by(
                name=protein_name,
                sequence=protein_sequence
            )
            .first()
        )
        if exists:
            raise ValueError(f"La Proteina {protein_name} ya se encuentra en la base de datos!!!")
            # continue


        # proteína UNA VEZ
        prot_feat = generate_protein_features(protein_sequence)

        rows = []
        voc_names = []

        for voc in vocs:
            voc_feat = self._get_voc_features(voc.id)

            row = {}

            # VOC descriptors
            for k, v in voc_feat.items():
                row[k] = v

            # Protein descriptors (sin prefijo)
            for k, v in prot_feat.items():
                row[k] = v

            rows.append(row)
            voc_names.append(voc.name)

        df = pd.DataFrame(rows)

        # alineación estricta (CLAVE)
        df = df.reindex(
            columns=self.expected_features,
            fill_value=0
        )

        return df, voc_names


    def rank_new_protein(
        self,
        protein_name: str,
        protein_sequence: str,
        vocs: list,
        top_k: int
    ) -> pd.DataFrame:

        X, voc_names = self.build_batch_features_new_protein(
            vocs=vocs,
            protein_name=protein_name,
            protein_sequence=protein_sequence
        )

        # escalar UNA VEZ
        X_scaled = self.scaler.transform(X)

        # predecir UNA VEZ
        y_pred = self.model.predict(X_scaled)

        df = pd.DataFrame({
            "Protein": protein_name,
            "VOC": voc_names,
            "Affinity_log": y_pred,
            "Ki_nM": 10 ** (-y_pred) * 1e9,
            "Ki_uM": 10 ** (-y_pred) * 1e6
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

        exists = (
            self.db.query(VOC)
            .filter_by(
                # name=protein_name,
                smile=voc_smile
            )
            .first()
        )
        if exists:
            raise ValueError(f"El VOC {voc_name} con SMILE '{voc_smile}' ya se encuentra en la base de datos!!!")
            # continue

        # print("smile: ", voc_smile)

        # VOC UNA VEZ
        voc_feat = generate_voc_features(voc_smile)

        rows = []
        prot_names = []

        for prot in proteins:
            prot_feat = self._get_protein_features(prot.id)

            row = {}

            # Protein descriptors
            for k, v in prot_feat.items():
                row[k] = v

            # VOC descriptors (sin prefijo)
            for k, v in voc_feat.items():
                row[k] = v

            rows.append(row)
            prot_names.append(prot.name)

        df = pd.DataFrame(rows)

        # alineación estricta (CLAVE)
        df = df.reindex(
            columns=self.expected_features,
            fill_value=0
        )

        return df, prot_names


    def rank_new_voc(
        self,
        voc_name: str,
        voc_smile: str,
        proteins: list,
        top_k: int
    ) -> pd.DataFrame:

        X, protein_names = self.build_batch_features_new_voc(
            proteins=proteins,
            voc_name=voc_name,
            voc_smile=voc_smile
        )

        # escalar UNA VEZ
        X_scaled = self.scaler.transform(X)

        # predecir UNA VEZ
        y_pred = self.model.predict(X_scaled)

        df = pd.DataFrame({
            "VOC": voc_name,
            "Protein": protein_names,
            "Affinity_log": y_pred,
            "Ki_nM": 10 ** (-y_pred) * 1e9,
            "Ki_uM": 10 ** (-y_pred) * 1e6
        })

        return df.sort_values(
            "Affinity_log",
            ascending=False
        ).head(top_k)


    def predict(self, voc_id: int, protein_id: int):
        X = self.build_feature_vector(voc_id, protein_id)
        X_scaled = self.scaler.transform(X)

        # print("Non-zero features:", (X != 0).sum().sum())
        # print("Total features:", X.shape[1])


        y_pred = self.model.predict(X_scaled)

        # inversa del log si quieres Ki real
        ki_nM = 10 ** (-y_pred) * 1e9
        ki_uM = 10 ** (-y_pred) * 1e6
        # ki_nM = 10**(9 - y_pred)

        return {
            "Affinity_log": float(y_pred[0]),
            "Ki_nM": float(ki_nM[0]),
            "Ki_uM": float(ki_uM[0])
        }

    def predict_smina(self, voc_name: str, protein_name: str):
        X = self.build_smina_feature_vector(voc_name, protein_name)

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
        # ki_nM = 10**(9 - y_pred)

        return {
            "affinity_log": float(y_pred[0]),
            "ki_nM": float(ki_nM[0]),
            "ki_uM": float(ki_uM[0])
        }



    def predict_evaluation(self, df):
        pass
