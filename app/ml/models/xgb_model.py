
from xgboost import XGBRegressor
from app.ml.models.base_model import BaseRegressionModel


class XGBKiModel(BaseRegressionModel):

    def __init__(self, version="v1", **params):
        super().__init__("xgb", version)
        self.params = params

    def build_model(self):
        self.model = XGBRegressor(
            n_estimators=self.params.get("n_estimators", 500),
            max_depth=self.params.get("max_depth", 6),
            learning_rate=self.params.get("learning_rate", 0.05),
            subsample=self.params.get("subsample", 0.8),
            colsample_bytree=self.params.get("colsample_bytree", 0.8),
            random_state=42
        )
