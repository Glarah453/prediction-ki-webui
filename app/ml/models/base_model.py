
from abc import ABC, abstractmethod
import joblib
from pathlib import Path


class BaseRegressionModel(ABC):

    def __init__(self, model_name: str, version: str):
        self.model_name = model_name
        self.version = version
        self.model = None
        self.scaler = None
        self.feature_names = None

    @abstractmethod
    def build_model(self, **kwargs):
        pass

    def train(self, X_train, y_train):
        self.model.fit(X_train, y_train)

    def predict(self, X):
        return self.model.predict(X)

    def save(self, base_path: Path):
        base_path.mkdir(parents=True, exist_ok=True)

        joblib.dump(self.model, base_path / f"{self.model_name}_{self.version}.joblib")
        joblib.dump(self.scaler, base_path / f"scaler_{self.version}.joblib")

    def load(self, base_path: Path):
        self.model = joblib.load(base_path / f"{self.model_name}_{self.version}.joblib")
        self.scaler = joblib.load(base_path / f"scaler_{self.version}.joblib")
