import json
from pathlib import Path
import joblib


class ModelRegistry:
    """
    Registry de modelos estilo MLflow-lite.
    Carga modelo, scaler y configuración desde un directorio por modelo.
    """

    def __init__(self, metadata_path: str = "app/ml/registry/model_metadata.json"):
        self.metadata_path = Path(metadata_path)

        if not self.metadata_path.exists():
            raise FileNotFoundError(f"No existe metadata: {self.metadata_path}")

        with open(self.metadata_path, "r", encoding="utf-8") as f:
            self.metadata = json.load(f)

        # 👇 referencia directa (esto es clave)
        self.models = self.metadata["models"]

    # def __init__(self, metadata_path="app/ml/registry/model_metadata.json"):
    #     self.metadata_path = Path(metadata_path)
    #     self._load_metadata()
    #
    # def _load_metadata(self):
    #     if not self.metadata_path.exists():
    #         raise FileNotFoundError(
    #             f"Model metadata not found: {self.metadata_path}"
    #         )
    #
    #     with open(self.metadata_path, "r") as f:
    #         self.metadata = json.load(f)

    # --------------------------------------------------
    # MODELOS
    # --------------------------------------------------

    # def get_active_model_name(self) -> str:
    #     return self.metadata["active_model"]

    def get_model_info(self, model_name: str) -> dict:
        models = self.metadata["models"]
        if model_name not in models:
            raise ValueError(f"Model '{model_name}' not registered")
        return models[model_name]

    # def list_models(self) -> dict:
    #     return self.metadata["models"]
    
    def list_models(self) -> list[dict]:
        models = []
        # active = self.metadata["active_model"]

        for name, info in self.metadata["models"].items():
            models.append({
                "name": name,
                # "active": name == active,
                **info
            })

        return models

    

    def get(self, model_id: str):
        # if model_id not in self.metadata:
        #     raise ValueError(f"Modelo '{model_id}' no registrado")

        # print(self.metadata)

        model_info = self.get_model_info(model_id)
        model_dir = Path(model_info["path"])
        # model_dir = Path(self.metadata[model_id]["path"])

        model_path = model_dir / "model.pkl"
        scaler_path = model_dir / "scaler.pkl"
        features_path = model_dir / "feature_config.json"

        if not model_path.exists():
            raise FileNotFoundError(model_path)
        if not scaler_path.exists():
            raise FileNotFoundError(scaler_path)
        if not features_path.exists():
            raise FileNotFoundError(features_path)

        model = joblib.load(model_path)
        scaler = joblib.load(scaler_path)

        print("MODEL TYPE:", type(model))
        print("HAS booster:", hasattr(model, "get_booster"))

        with open(features_path, "r") as f:
            feature_config = json.load(f)

        
        return model, scaler, feature_config

    # --------------------------------------------------
    # UTILIDADES
    # --------------------------------------------------

    def _save_metadata(self):
        with open(self.metadata_path, "w") as f:
            json.dump(self.metadata, f, indent=2)


        # 🔹 modelo por defecto (primer modelo del json)
    def get_default(self):
        default_id = next(iter(self.metadata.keys()))
        return self.get(default_id)


