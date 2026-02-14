
from xgboost import XGBRegressor
from app.ml.models.base_model import BaseRegressionModel


class XGBModel(BaseRegressionModel):
    def __init__(self, version="v1", seed: int = 42):
        super().__init__("xgb", version)
        self.seed = seed
        self.model = None

    def build_model(self, **params):
        params = dict(params)  # copy
        # convertir ints seguros si vienen como floats de hyperopt
        if "n_estimators" in params:
            params["n_estimators"] = int(params["n_estimators"])
        if "max_depth" in params:
            params["max_depth"] = int(params["max_depth"])
        if "min_child_weight" in params:
            params["min_child_weight"] = int(params["min_child_weight"])

        params.setdefault("booster", "gbtree")
        params.setdefault("objective", "reg:squarederror")
        params.setdefault("eval_metric", "rmse")
        params.setdefault("tree_method", "hist")
        params.setdefault("random_state", self.seed)
        params.setdefault("n_jobs", -1)

        self.model = XGBRegressor(**params)
        return self.model
