
from lightgbm import LGBMRegressor
from app.ml.models.base_model import BaseRegressionModel


class LGBMModel(BaseRegressionModel):
    def __init__(self, version="v1", seed: int = 42):
        super().__init__("lgbm", version)
        self.seed = seed
        self.model = None

    def build_model(self, **params):
        params = dict(params)
        if "n_estimators" in params:
            params["n_estimators"] = int(params["n_estimators"])
        if "max_depth" in params:
            params["max_depth"] = int(params["max_depth"])
        if "num_leaves" in params:
            params["num_leaves"] = int(params["num_leaves"])
        if "min_child_samples" in params:
            params["min_child_samples"] = int(params["min_child_samples"])
        if "min_child_weight" in params:
            params["min_child_weight"] = int(params["min_child_weight"])

        params.setdefault("boosting_type", "gbdt")
        params.setdefault("objective", "regression")
        params.setdefault("metric", "rmse")
        params.setdefault("random_state", self.seed)
        params.setdefault("n_jobs", -1)
        params.setdefault("verbosity", -1)

        self.model = LGBMRegressor(**params)
        return self.model
