
from abc import ABC, abstractmethod
from pathlib import Path
from datetime import datetime
import joblib
import json

class BaseRegressionModel(ABC):
    """
    Base con comportamiento reutilizable:
    - build_model: abstract (cada subclase implementa cómo crear el estimator)
    - train, predict, save, load (implementadas aquí)
    """

    def __init__(self, model_name: str, version: str = "v0"):
        self.model_name = model_name
        self.version = version
        self.model = None
        self.scaler = None
        self.feature_names = None

    @abstractmethod
    def build_model(self, params: dict):
        """Construye e asigna self.model usando params"""
        raise NotImplementedError

    def save(
        self,
        base_path: Path,
        metadata: dict
    ):
        """
        Guarda:
        - model.pkl
        - scaler.pkl (opcional)
        - feature_config.json (obligatorio)
        """

        base_path.mkdir(parents=True, exist_ok=True)

        # 1️⃣ Guardar modelo
        joblib.dump(self.model, base_path / "model.pkl")

        # 2️⃣ Guardar scaler (si existe)
        if self.scaler is not None:
            joblib.dump(self.scaler, base_path / "scaler.pkl")

        # 3️⃣ Agregar información automática
        # metadata["saved_at"] = datetime.utcnow().isoformat()

        # 4️⃣ Guardar feature_config.json
        with open(base_path / "feature_config.json", "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2)



    def train(self, X_train, y_train, **fit_kwargs):
        if self.model is None:
            raise RuntimeError("Modelo no construido. Llamar build_model primero.")
        return self.model.fit(X_train, y_train, **fit_kwargs)

    def predict(self, X):
        if self.model is None:
            raise RuntimeError("Modelo no cargado/creado.")
        return self.model.predict(X)


    # def save(self, base_path: Path):
    #     base_path.mkdir(parents=True, exist_ok=True)
    #     joblib.dump(self.model, base_path / f"{self.model_name}_{self.version}.pkl")
    #     if self.scaler is not None:
    #         joblib.dump(self.scaler, base_path / f"scaler.pkl")

    # def load(self, base_path: Path):
    #     self.model = joblib.load(base_path / f"{self.model_name}_{self.version}.joblib")
    #     scaler_path = base_path / f"scaler_{self.version}.joblib"
    #     if scaler_path.exists():
    #         self.scaler = joblib.load(scaler_path)
