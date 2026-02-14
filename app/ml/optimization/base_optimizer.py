
import time
from abc import ABC, abstractmethod
from app.core.task_cache import append_task_message, update_task
import optuna
# from hyperopt import Trials
from typing import Callable


class BaseOptunaOptimizer(ABC):
    """
    Optimizador base con soporte para:
    - progreso
    - callbacks
    - CV / no-CV
    """

    def __init__(
        self,
        model_class,
        n_trials: int,
        task_id: str | None = None,
        scoring: str | None = None,
        direction: str = "maximize",
        **optimizer_kwargs
    ):
        self.model_class = model_class
        self.n_trials = n_trials
        self.task_id = task_id
        self.scoring = scoring
        self.direction = direction
        self.optimizer_kwargs = optimizer_kwargs  # cv, seed, etc.
        #self.estimator = OptunaTimeEstimator(total_trials=n_trials)
        #self.total_trials = total_trials
        self.completed_trials = 0
        self.avg_time = 0.0

    @abstractmethod
    def objective(self, trial, **data):
    # def objective(self, trial, X, y):
        """
        Cada modelo implementa su lógica
        """
        pass

    def _callback(self, study, trial):
        """
        Callback común → progreso + mensajes
        """
        if not self.task_id:
            return

        # duration = trial.duration.total_seconds()
        # self.estimator.update(duration)
        
        # progress = int(((trial.number + 1) / self.n_trials) * 100)
        current_trial = trial.number + 1
        progress = int((current_trial / self.n_trials) * 100)

        if self.scoring == "r2":
            update_task(
                self.task_id,
                # message=f"Trial {trial.number + 1}/{self.n_trials} | value={trial.value:.5f}",
                message=f"🔍 Trial {current_trial}/{self.n_trials}🔍 | best R² = {study.best_value:.4f}",
                progress=progress
            )

        elif self.scoring == "rmse":
            update_task(
                self.task_id,
                # message=f"Trial {trial.number + 1}/{self.n_trials} | value={trial.value:.5f}",
                message=f"🔍 Trial {current_trial}/{self.n_trials}🔍 | best RMSE = {study.best_value:.4f}",
                progress=progress
            )

        elif self.scoring == "mae":
            update_task(
                self.task_id,
                # message=f"Trial {trial.number + 1}/{self.n_trials} | value={trial.value:.5f}",
                message=f"🔍 Trial {current_trial}/{self.n_trials}🔍 | best MAE = {study.best_value:.4f}",
                progress=progress
            )

    # def optimize(self, X, y): 
    def optimize(self, **data):
        study = optuna.create_study(direction=self.direction)

        try:
            study.optimize(
                # lambda trial: self.objective(trial, X, y),
                lambda trial: self.objective(trial, **data),
                n_trials=self.n_trials,
                callbacks=[self._callback]
            )
        
            best_params = study.best_params
            best_value = study.best_value
            n_trials = len(study.trials)

        except ValueError:
            best_params = {"error": "cancelado"}
            best_value = 0.0
            n_trials = 0

        return {
            "best_params": best_params,
            "best_value": best_value,
            "n_trials": n_trials
        }

    def update(self, trial_time: float):
        """
        trial_time: tiempo que tardó el trial (en segundos)
        """
        self.completed_trials += 1

        # promedio incremental
        self.avg_time += (trial_time - self.avg_time) / self.completed_trials

    def estimated_total_time(self):
        return self.avg_time * self.n_trials

    def estimated_remaining_time(self):
        remaining = self.n_trials - self.completed_trials
        return self.avg_time * remaining

    def seconds_to_hms(self, seconds):
        seconds = int(seconds)

        h = seconds // 3600
        m = (seconds % 3600) // 60
        s = seconds % 60

        return f"{h}h {m}m {s}s"

    def seconds_to_hms_clean(self, seconds):
        seconds = int(seconds)

        h = seconds // 3600
        m = (seconds % 3600) // 60
        s = seconds % 60

        parts = []
        if h > 0:
            parts.append(f"{h}h")
        if m > 0 or h > 0:
            parts.append(f"{m}m")
        parts.append(f"{s}s")

        return " ".join(parts)



# class OptunaTimeEstimator:
#     def __init__(self, total_trials: int):
#         self.total_trials = total_trials
#         self.completed_trials = 0
#         self.avg_time = 0.0
#
#     def update(self, trial_time: float):
#         """
#         trial_time: tiempo que tardó el trial (en segundos)
#         """
#         self.completed_trials += 1
#
#         # promedio incremental
#         self.avg_time += (trial_time - self.avg_time) / self.completed_trials
#
#     def estimated_total_time(self):
#         return self.avg_time * self.total_trials
#
#     def estimated_remaining_time(self):
#         remaining = self.total_trials - self.completed_trials
#         return self.avg_time * remaining
#
#     def seconds_to_hms(self, seconds):
#         seconds = int(seconds)
#
#         h = seconds // 3600
#         m = (seconds % 3600) // 60
#         s = seconds % 60
#
#         return f"{h}h {m}m {s}s"
#
#     def seconds_to_hms_clean(self, seconds):
#         seconds = int(seconds)
#
#         h = seconds // 3600
#         m = (seconds % 3600) // 60
#         s = seconds % 60
#
#         parts = []
#         if h > 0:
#             parts.append(f"{h}h")
#         if m > 0 or h > 0:
#             parts.append(f"{m}m")
#         parts.append(f"{s}s")
#
#         return " ".join(parts)


# # intentar importar utilidades de task cache; si no existen, definimos no-op
# try:
#     from app.core.task_cache import append_task_message, update_task
# except Exception:
#     def append_task_message(task_id, message): pass
#     def update_task(task_id, **kwargs): pass
#
#
# class BaseBayesOptimizer(ABC):
#     """
#     Base con utilidades comunes:
#      - model_class: la clase del modelo (ej. XGBKiModel)
#      - param_space: espacio hyperopt
#      - cv: n_splits para CV (si aplica)
#     """
#
#     def __init__(self, model_class, param_space: dict, cv: int = 5):
#         self.model_class = model_class
#         self.param_space = param_space
#         self.cv = cv
#
#     @abstractmethod
#     def optimize(self, X, y, task_id: str | None = None, max_evals: int = 100):
#         raise NotImplementedError
#
#     def _report(self, task_id: str | None, msg: str):
#         if task_id:
#             append_task_message(task_id, msg)
#
#     def _cast_best(self, best: dict):
#         """
#         Convierte valores devueltos por hyperopt (ej. quniform floats) a tipos esperados.
#         Subclases pueden sobreescribir si necesitan casts específicos.
#         """
#         clean = {}
#         for k, v in best.items():
#             try:
#                 # valores de quniform vienen como float; convertir a int si parecen enteros
#                 if isinstance(v, float) and abs(v - round(v)) < 1e-6:
#                     clean[k] = int(round(v))
#                 else:
#                     clean[k] = v
#             except Exception:
#                 clean[k] = v
#         return clean
