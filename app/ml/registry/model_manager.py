from app.ml.registry.model_registry import ModelRegistry
from threading import Lock


class ModelManager:
    """
    Maneja cache dinámico de modelos en memoria.
    Carga solo cuando se necesitan (lazy loading).
    """

    def __init__(self):
        self.registry = ModelRegistry()
        self._cache = {}
        self._lock = Lock()  # thread-safe

    def get_model(self, model_name: str):
        """
        Devuelve (model, scaler, feature_config).
        Si no está en cache, lo carga una vez.
        """

        # Ya cargado
        if model_name in self._cache:
            return self._cache[model_name]

        # Evita race condition si llegan 2 requests al mismo tiempo
        with self._lock:
            if model_name in self._cache:
                return self._cache[model_name]

            model, scaler, feature_config = self.registry.get(model_name)

            self._cache[model_name] = {
                "model": model,
                "scaler": scaler,
                "feature_config": feature_config
            }

            return self._cache[model_name]

    def list_loaded_models(self):
        return list(self._cache.keys())

    def clear_cache(self):
        self._cache.clear()

    def reload(self):
        """
        Recarga el registry desde model_metadata.json y limpia el cache.
        Llamar después de cambiar blocked en el registry.
        """
        with self._lock:
            self.registry = ModelRegistry()
            self._cache.clear()
