
import optuna
from sklearn.model_selection import cross_val_score
from app.ml.models.xgb_model import XGBKiModel


class XGBBayesOptimizer:

    def optimize(self, X, y, n_trials=50):

        def objective(trial):
            params = {
                "n_estimators": trial.suggest_int("n_estimators", 200, 800),
                "max_depth": trial.suggest_int("max_depth", 3, 10),
                "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.1),
                "subsample": trial.suggest_float("subsample", 0.6, 1.0),
                "colsample_bytree": trial.suggest_float("colsample_bytree", 0.6, 1.0),
            }

            model = XGBKiModel(**params)
            model.build_model()

            score = cross_val_score(
                model.model,
                X,
                y,
                cv=5,
                scoring="neg_mean_squared_error"
            ).mean()

            return -score

        study = optuna.create_study(direction="minimize")
        study.optimize(objective, n_trials=n_trials)

        return study.best_params
