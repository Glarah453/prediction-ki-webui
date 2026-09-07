import json
from pathlib import Path
from datetime import datetime
import joblib
import shutil
import re
import os


class ModelRegistry:
    """
    Registry de modelos estilo MLflow-lite.
    Carga modelo, scaler y configuración desde un directorio por modelo.
    """

    def __init__(self, metadata_path: str = "app/ml/registry/model_metadata.json"):
        self.metadata_path = Path(metadata_path)

        if not self.metadata_path.exists():
            raise FileNotFoundError(f"No existe metadata: {self.metadata_path}")

        try:
            with open(self.metadata_path, "r", encoding="utf-8") as f:
                self.metadata = json.load(f)
        except json.JSONDecodeError as e:
            raise RuntimeError(
                f"model_metadata.json inválido: {e.msg} (línea {e.lineno}, columna {e.colno})"
            )

        # 👇 referencia directa (esto es clave)
        self.models = self.metadata["models"]


    #     return models[model_name]
    def get_model_info(self, model_name: str) -> dict:
        models = self.metadata["models"]

        for framework, versions in models.items():
            if model_name in versions:
                return versions[model_name]

        raise ValueError(f"Model '{model_name}' not registered")


    def get(self, model_id: str):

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

        # print("MODEL TYPE:", type(model))
        # print("HAS booster:", hasattr(model, "get_booster"))

        with open(features_path, "r") as f:
            feature_config = json.load(f)

        
        return model, scaler, feature_config


    def get_all_info_model(self, model_id: str):

        model_info = self.get_model_info(model_id)
        model_dir = Path(model_info["path"])
        # model_dir = Path(self.metadata[model_id]["path"])

        # model_path = model_dir / "model.pkl"
        # scaler_path = model_dir / "scaler.pkl"
        features_path = model_dir / "feature_config.json"

        # if not model_path.exists():
        #     raise FileNotFoundError(model_path)
        # if not scaler_path.exists():
        #     raise FileNotFoundError(scaler_path)
        if not features_path.exists():
            raise FileNotFoundError(features_path)

        # model = joblib.load(model_path)
        # scaler = joblib.load(scaler_path)

        # print("MODEL TYPE:", type(model))
        # print("HAS booster:", hasattr(model, "get_booster"))

        with open(features_path, "r") as f:
            feature_config = json.load(f)

               
        # return model, scaler, feature_config
        all_info_model = model_info | feature_config

        # Eliminar la clave 'features'
        all_info_model.pop('features', None)

        return all_info_model




    def list_all_models(self) -> list[dict]:
        all_models = []

        for framework, versions in self.metadata["models"].items():
            for version_name, info in versions.items():
                model_info = self.get_model_info(version_name)
                model_dir = Path(model_info["path"])

                features_path = model_dir / "feature_config.json"
                
                with open(features_path, "r") as f:
                    feature_config = json.load(f)

                all_models.append({
                    "framework": framework,
                    "name": version_name,
                    "metric": feature_config["metric"],
                    "score": feature_config["score"],
                    "n_data": feature_config["n_data"],
                    "n_features": feature_config["n_features"],
                    **info
                })


        # print(all_models)

        return all_models


    def list_all_models_no_blocked(self) -> list[dict]:
        all_models = []

        for framework, versions in self.metadata["models"].items():
            # print(versions)
            for version_name, info in versions.items():
                # print(info["blocked"])

                if info["blocked"] != True:
                    # print(info["blocked"])

                    model_info = self.get_model_info(version_name)
                    # print(model_info)
                    model_dir = Path(model_info["path"])

                    features_path = model_dir / "feature_config.json"
                    
                    with open(features_path, "r") as f:
                        feature_config = json.load(f)

                    all_models.append({
                        "framework": framework,
                        "name": version_name,
                        "metric": feature_config["metric"],
                        "score": feature_config["score"],
                        "n_data": feature_config["n_data"],
                        "n_features": feature_config["n_features"],
                        **info
                    })


        # print(all_models)

        return all_models




    def list_by_framework(self, framework: str) -> list[dict]:
        models = self.metadata["models"].get(framework, {})
        # print("dentro de registry: ", models)
        #
        # all_models = []
        #
        # return [
        #     {"name": version_name}
        #     for version_name in models.keys()
        # ]

        all_models = []

        for version_name, info in models.items():
            model_info = self.get_model_info(version_name)
            model_dir = Path(model_info["path"])

            features_path = model_dir / "feature_config.json"
            
            with open(features_path, "r") as f:
                feature_config = json.load(f)

            all_models.append({
                "framework": framework,
                "name": version_name,
                "metric": feature_config["metric"],
                "score": feature_config["score"],
                "n_data": feature_config["n_data"],
                "n_features": feature_config["n_features"],
                **info
            })


        # print(all_models)
        return all_models


    def list_by_framework_no_blocked(self, framework: str) -> list[dict]:
        models = self.metadata["models"].get(framework, {})
        # print("dentro de registry: ", models)
        #
        # all_models = []
        #
        # return [
        #     {"name": version_name}
        #     for version_name in models.keys()
        # ]

        all_models = []

        for version_name, info in models.items():

            if info["blocked"] != True:

                model_info = self.get_model_info(version_name)
                model_dir = Path(model_info["path"])

                features_path = model_dir / "feature_config.json"
                
                with open(features_path, "r") as f:
                    feature_config = json.load(f)

                all_models.append({
                    "framework": framework,
                    "name": version_name,
                    "metric": feature_config["metric"],
                    "score": feature_config["score"],
                    "n_data": feature_config["n_data"],
                    "n_features": feature_config["n_features"],
                    **info
                })


        # print(all_models)
        return all_models


    def count_server_models(self) -> list[dict]:
        # Si los datos vienen como string (JSON), los convertimos a dict
        # if isinstance(data, str):
        #     data = json.loads(data)
        
        data = self.metadata
        
        total_models = 0
        
        # Accedemos a la raíz "models"
        models_root = data.get("models", {})
        
        # Recorremos cada categoría (xgb, lgbm, etc.)
        for framework in models_root.values():
            # Sumamos la cantidad de llaves (versiones) que tiene cada framework
            total_models += len(framework)
            
        return total_models


    def get_models_summary(self) -> list[dict]:
        data = self.metadata

        models_root = data.get("models", {})
        summary = {fw: len(versions) for fw, versions in models_root.items()}
        total = sum(summary.values())
        return total, summary



    

    # --------------------------------------------------
    # UTILIDADES
    # --------------------------------------------------

    def _save_metadata(self):
        with open(self.metadata_path, "w") as f:
            json.dump(self.metadata, f, indent=2)


    def get_latest(self, framework: str):
        versions = self.metadata["models"].get(framework, {})
        if not versions:
            raise ValueError(f"No models for {framework}")

        latest = sorted(versions.keys())[-1]
        return self.get(latest)

    def get_latest_version_name(self, framework: str) -> str:
        versions = self.metadata["models"].get(framework, {})

        if not versions:
            raise ValueError(f"No models for {framework}")

        def extract_version_number(name):
            match = re.search(r"_v(\d+)", name)
            return int(match.group(1)) if match else -1

        latest_name = max(
            versions.keys(),
            key=extract_version_number
        )

        return latest_name


    def get_next_version_name(self, framework: str) -> str:
        versions = self.metadata["models"].get(framework, {})

        if not versions:
            # si no existe ninguna versión aún
            return f"{framework}_v0"

        def extract_version_number(name):
            match = re.search(r"_v(\d+)", name)
            return int(match.group(1)) if match else -1

        latest_name = max(
            versions.keys(),
            key=extract_version_number
        )

        latest_number = extract_version_number(latest_name)

        return f"{framework}_v{latest_number + 1}"


    def register_new_version(
        self,
        framework: str,
        task: str,
        base_artifacts_path: str = "app/ml/artifacts/models"
    ) -> dict:
        """
        Crea nueva versión de modelo:
        - Calcula next version
        - Crea carpeta física
        - Actualiza metadata
        - Guarda metadata.json
        """

        # 1️⃣ Obtener siguiente versión
        next_version = self.get_next_version_name(framework)

        # 2️⃣ Crear carpeta física
        model_dir = Path(base_artifacts_path) / framework / next_version
        model_dir.mkdir(parents=True, exist_ok=False)

        # 3️⃣ Asegurar que el framework exista en metadata
        if framework not in self.metadata["models"]:
            self.metadata["models"][framework] = {}

        # 4️⃣ Agregar nueva entrada
        self.metadata["models"][framework][next_version] = {
            "framework": framework,
            "task": task,
            "blocked": True,
            "saved_at": datetime.utcnow().isoformat(),
            "lasted_at": datetime.utcnow().isoformat(),
            "path": str(model_dir).replace("\\", "/")
        }

        # 5️⃣ Guardar metadata
        self._save_metadata()

        return {
            "framework": framework,
            "version": next_version,
            # "path": str(model_dir)
            "path": str(model_dir).replace("\\", "/")
            
        }

        # 🔹 modelo por defecto (primer modelo del json)
    def get_default(self):
        default_id = next(iter(self.metadata.keys()))
        return self.get(default_id)


    def set_blocked(self, model_name: str, blocked: bool) -> None:
        """
        Cambia el estado blocked de un modelo en el metadata.
        model_name: ej. "xgb_v1"
        blocked: True o False
        """
        for framework, versions in self.metadata["models"].items():
            if model_name in versions:
                self.metadata["models"][framework][model_name]["blocked"] = blocked
                self.metadata["models"][framework][model_name]["lasted_at"] = datetime.utcnow().isoformat()
                self._save_metadata()
                return

        raise ValueError(f"Model '{model_name}' not found in registry")


    def obtener_excluidos(self) -> list:
        """Retorna la lista actual de modelos excluidos."""
        return self.metadata.get("excluded_models", [])

    def agregar_excluido(self, nombre: str):
        """Añade un modelo a los excluidos si no existe ya y guarda."""
        excluidos = self.metadata.setdefault("excluded_models", [])
        
        if nombre not in excluidos:
            excluidos.append(nombre)
            self._save_metadata()

    def eliminar_excluido(self, nombre: str):
        """Remueve un modelo de los excluidos si está presente y guarda."""
        excluidos = self.metadata.get("excluded_models", [])
        
        if nombre in excluidos:
            excluidos.remove(nombre)
            self._save_metadata()


    def delete_model(self, model_name: str, delete_files: bool = False) -> None:
        for framework, versions in self.metadata["models"].items():
            if model_name in versions:
                model_info = versions[model_name]
                del self.metadata["models"][framework][model_name]
                self._save_metadata()
                if delete_files:
                    model_dir = Path(model_info["path"])
                    if model_dir.exists():
                        shutil.rmtree(model_dir)
                return

        raise ValueError(f"Model '{model_name}' not found in registry")


    def rename_model(self, old_name: str, new_name: str) -> None:
        """
        Cambia el nombre de un modelo en el metadata y renombra su carpeta física.
        old_name: ej. "xgb_v1"
        new_name: ej. "xgb_v2_custom"
        """
        for framework, versions in self.metadata["models"].items():
            if old_name in versions:
                model_info = versions[old_name]

                # 1️⃣ Renombrar carpeta física
                old_dir = Path(model_info["path"])
                new_dir = old_dir.parent / new_name

                if new_dir.exists():
                    raise ValueError(f"Ya existe una carpeta con el nombre '{new_name}'")

                if old_dir.exists():
                    old_dir.rename(new_dir)

                # 2️⃣ Actualizar path y lasted_at en el info
                model_info["path"] = str(new_dir).replace("\\", "/")
                model_info["lasted_at"] = datetime.utcnow().isoformat()

                # 3️⃣ Insertar con nueva key y eliminar la antigua
                self.metadata["models"][framework][new_name] = model_info
                del self.metadata["models"][framework][old_name]

                # 4️⃣ Guardar
                self._save_metadata()
                return

        raise ValueError(f"Model '{old_name}' not found in registry")
