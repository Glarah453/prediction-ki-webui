
import optuna
from sklearn.model_selection import KFold, cross_val_score, cross_validate
# from sklearn.model_selection import KFold, cross_val_score, cross_validate, train_test_split
import time
import numpy as np
# from hyperopt import fmin, tpe, hp, Trials, STATUS_OK
# from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
# from sklearn.model_selection import train_test_split
from app.core.task_cache import append_task_message, is_task_cancelled, update_task
from app.ml.optimization.metrics import regression_metrics
from app.ml.optimization.base_optimizer import BaseOptunaOptimizer
# from app.ml.optimization.base_optimizer import BaseBayesOptimizer




class OptunaNoCV(BaseOptunaOptimizer):
    
    def __init__(self, *args, param_space: dict, task_id: str, scoring: str, **kwargs):
        super().__init__(*args, **kwargs)
        self.param_space = param_space
        self.task_id = task_id
        self.scoring = scoring
   
    def objective(self, trial, **data):

        # ⛔ CHECK GLOBAL ANTES DE EMPEZAR EL TRIAL
        if is_task_cancelled(self.task_id):
            # append_task_message(self.task_id, "⛔ Cancelación detectada (antes del trial)")
            update_task(self.task_id, status="cancelled", progress=100)
            raise optuna.TrialPruned("Cancelado por el usuario")


        X_train = data["X_train"]
        X_test = data["X_test"]
        y_train = data["y_train"]
        y_test = data["y_test"]

        params = {
            k: v(trial) for k, v in self.param_space.items()
        }

        current_trial = trial.number + 1
        progress = int((current_trial / self.n_trials) * 100)

        

        append_task_message(
            self.task_id,
            f"▶️ Trial {current_trial} iniciado con params: {params}"
        )


        model_wrapper = self.model_class(version="optuna")
        model_wrapper.build_model(**params)

        start_time = time.time() 
        model_wrapper.train(X_train, y_train)


        # ⛔ CHECK DESPUÉS DEL FIT
        if is_task_cancelled(self.task_id):
            append_task_message(self.task_id, f"⛔ Trial {current_trial} cancelado tras fit")
            update_task(self.task_id, status="cancelled", progress=100)
            raise optuna.TrialPruned("Cancelado por el usuario")

        preds = model_wrapper.model.predict(X_test)
        end_time = time.time()


        metrics = regression_metrics(y_test, preds)

        self.update(end_time - start_time)
        time_train = self.seconds_to_hms_clean(end_time - start_time)
        promedio_time = self.seconds_to_hms_clean(self.avg_time)
        time_estimed = self.seconds_to_hms_clean(self.estimated_total_time())
        time_restard = self.seconds_to_hms_clean(self.estimated_remaining_time())
        
        # print("Promedio:",  promedio_time)
        # print("Tiempo estimado total:",time_estimed)
        # print("Tiempo restante:",  time_restard)

        if self.scoring == "r2":
            trial.set_user_attr("rmse", metrics["rmse"])
            trial.set_user_attr("mae", metrics["mae"])
            
            update_task(
                self.task_id,
                progress=progress,
                times=f"⌛⏱️ Tiempo Promedio = {promedio_time}  |  Tiempo Estimado = {time_estimed}  |  Tiempo Restante = {time_restard}⏱️⌛",
                # message=f"🔍 Trial {current_trial}/{self.n_trials}🔍 - Score: {metrics['r2']:.4f}"
            )
            append_task_message(
                self.task_id,
                f"✅ Trial {current_trial} terminado — score = {metrics['r2']:.4f} - Time = {time_train}"
            )
            

            return metrics["r2"]

        elif self.scoring == "rmse":
            trial.set_user_attr("rmse", metrics["r2"])
            trial.set_user_attr("mae", metrics["mae"])

            update_task(
                self.task_id,
                progress=progress,
                times=f"⌛⏱️ Tiempo Promedio = {promedio_time}  |  Tiempo Estimado = {time_estimed}  |  Tiempo Restante = {time_restard}⏱️⌛",
                # message=f"🔍 Trial {current_trial}/{self.n_trials}🔍 - Score: {metrics['rmse']:.4f}"
            )
            append_task_message(
                self.task_id,
                f"✅ Trial {current_trial} terminado — score = {metrics['rmse']:.4f} - Time = {time_train}"
            )

            return -metrics["rmse"]
                
        elif self.scoring == "mae":
            trial.set_user_attr("rmse", metrics["rmse"])
            trial.set_user_attr("mae", metrics["r2"])

            update_task(
                self.task_id,
                progress=progress,
                times=f"⌛⏱️ Tiempo Promedio = {promedio_time}  |  Tiempo Estimado = {time_estimed}  |  Tiempo Restante = {time_restard}⏱️⌛",
                # message=f"🔍 Trial {current_trial}/{self.n_trials}🔍 - Score: {metrics['mae']:.4f}"
            )
            append_task_message(
                self.task_id,
                f"✅ Trial {current_trial} terminado — score = {metrics['mae']:.4f} - Time = {time_train}"
            )

            return -metrics["mae"]


class OptunaCV(BaseOptunaOptimizer):

    def __init__(
            self, 
            *args,
            param_space: dict,
            cv: int = 5,
            seed=42,
            task_id: str,
            scoring: str,
            **kwargs
    ):
        super().__init__(*args, **kwargs)
        self.param_space = param_space
        self.cv = cv
        self.seed = seed
        self.task_id = task_id
        self.scoring = scoring


    def objective(self, trial, **data):

        if is_task_cancelled(self.task_id):
            # append_task_message(self.task_id, "⛔ Cancelación detectada (antes del trial)")
            update_task(self.task_id, status="cancelled", progress=100)
            raise optuna.TrialPruned("Cancelado por el usuario")

        X = data["X"]
        y = data["y"]

        params = {
            k: v(trial) for k, v in self.param_space.items()
        }

        current_trial = trial.number + 1
        progress = int((current_trial / self.n_trials) * 100)
        
        append_task_message(
            self.task_id,
            f"▶️ Trial {current_trial} con CV iniciado con params: {params}"
        )


        kf = KFold(n_splits=self.cv, shuffle=True, random_state=self.seed)
        r2_scores = []
        rmse_scores = []
        mae_scores = []

        start_time = time.time() 
        # for train_idx, test_idx in kf.split(X):
        for fold_num, (train_idx, test_idx) in enumerate(kf.split(X), 1):

            if is_task_cancelled(self.task_id):
                append_task_message(
                    self.task_id,
                    #f"⛔ Cancelado en fold {kf}, trial {current_trial}"
                    f"⛔ Cancelado en fold {fold_num}/{self.cv}, trial {current_trial}"
                )
                update_task(self.task_id, status="cancelled", progress=100)
                raise optuna.TrialPruned("Cancelado por el usuario")    

            model_wrapper = self.model_class(version="optuna")
            model_wrapper.build_model(**params)

            # start_time_train = time.time() 

            model_wrapper.train(X[train_idx], y[train_idx])
            preds = model_wrapper.model.predict(X[test_idx])

            # end_time_train = time.time()
            
            metrics = regression_metrics(y[test_idx], preds)
            r2_scores.append(metrics["r2"])
            rmse_scores.append(-metrics["rmse"])
            mae_scores.append(-metrics["mae"])

        end_time = time.time()

        self.update(end_time - start_time)
        time_train = self.seconds_to_hms_clean(end_time - start_time)
        promedio_time = self.seconds_to_hms_clean(self.avg_time)
        time_estimed = self.seconds_to_hms_clean(self.estimated_total_time())
        time_restard = self.seconds_to_hms_clean(self.estimated_remaining_time())

        if self.scoring == "r2":
            update_task(
                self.task_id,
                progress=progress,
                times=f"⌛⏱️ Tiempo Promedio = {promedio_time}  |  Tiempo Estimado = {time_estimed}  |  Tiempo Restante = {time_restard}⏱️⌛",
                message=f"🔍 Trial {current_trial}/{self.n_trials}🔍 con CV - Scores: {float(np.mean(r2_scores)):.4f}"
            )
            append_task_message(
                self.task_id,
                f"✅ Trial {current_trial} CV terminado — score = {float(np.mean(r2_scores)):.4f} - Time = {time_train}"
            )

            return float(np.mean(r2_scores))

        elif self.scoring == "rmse":
            update_task(
                self.task_id,
                progress=progress,
                times=f"⌛⏱️ Tiempo Promedio = {promedio_time}  |  Tiempo Estimado = {time_estimed}  |  Tiempo Restante = {time_restard}⏱️⌛",
                message=f"🔍 Trial {current_trial}/{self.n_trials}🔍 con CV - Scores: {float(np.mean(rmse_scores)):.4f}"
            )
            append_task_message(
                self.task_id,
                f"✅ Trial {current_trial} CV terminado — score = {float(np.mean(rmse_scores)):.4f} - Time = {time_train}"
            )

            return float(-np.mean(rmse_scores))

        elif self.socring == "mae":
            update_task(
                self.task_id,
                progress=progress,
                times=f"⌛⏱️ Tiempo Promedio = {promedio_time}  |  Tiempo Estimado = {time_estimed}  |  Tiempo Restante = {time_restard}⏱️⌛",
                message=f"🔍 Trial {current_trial}/{self.n_trials}🔍 con CV - Scores: {float(np.mean(mae_scores)):.4f}"
            )
            append_task_message(
                self.task_id,
                f"✅ Trial {current_trial} CV terminado — score = {float(np.mean(mae_scores)):.4f} - Time= {time_train}"
            )

            return float(-np.mean(mae_scores))

