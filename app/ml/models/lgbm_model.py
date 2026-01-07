
from lightgbm import LGBMRegressor
from app.ml.models.base_model import BaseRegressionModel


class LGBMKiModel(BaseRegressionModel):

    def __init__(self, version="v1", **params):
        super().__init__("lgbm", version)
        self.params = params

    def build_model(self):
        self.model = LGBMRegressor(
            n_estimators=self.params.get("n_estimators", 500),
            learning_rate=self.params.get("learning_rate", 0.05),
            num_leaves=self.params.get("num_leaves", 31),
            random_state=42
        )
