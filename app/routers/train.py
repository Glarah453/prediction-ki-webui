from fastapi import APIRouter, Request, Depends, Form, BackgroundTasks, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from app.core.templates import templates

# from app.db.database import SessionLocal
# from app.db.models import (
#     TrainingPair,
#     SminaTrainingPair,
# )

# from sqlalchemy.orm import Session
# from sqlalchemy import func
from app.core.config import config
from app.core.dependencies import require_role
from app.core.task_cache import (
    create_task_list,
    get_task,
    append_task_message,
    update_task,
    fail_task,
    # TASK_LOGS,
    TASK_CANCEL_FLAGS
)
from app.db.crud import count_data
from app.ml.optimization.run_bayes_opt import run_training_opt_with_task
# from app.db.database import SessionLocal
# from sqlalchemy.orm import Session
# from app.ml.datasets.dataset_builder import build_raw_dataset_train, build_raw_dataset_smina_train
from app.ml.datasets.dataset_builder import get_pairs_for_selection, get_pairs_for_selection_smina

# from app.ml.models.xgb_model import XGBModel
# from app.ml.models.lgbm_model import LGBMModel
# from app.ml.optimization.bayes_types_opt import (
#     OptunaNoCV,
#     OptunaCV
# )
# from app.ml.optimization.lgbm_bayes_opt import (
#     LGBMOptunaNoCV,
#     LGBMOptunaCV
# )
# from app.ml.optimization.metrics import regression_metrics
# from app.ml.preprocessing.preprocess import preprocess_dataset_train

# if not config.ENABLE_TRAINING:
#     raise HTTPException(status_code=403, detail="Training disabled in production")

# router = APIRouter()
router = APIRouter(dependencies=[Depends(require_role("trainer", "admin"))])
# templates = Jinja2Templates(directory="app/templates")

@router.get("/", response_class=HTMLResponse)
def train_page(request: Request):
        
    # db: Session = SessionLocal()

    # count_1d_2d = db.query(func.count()).select_from(TrainingPair).scalar()

    # count_3d = db.query(func.count()).select_from(SminaTrainingPair).scalar()
    if not config.ENABLE_TRAINING:
        raise HTTPException(status_code=403, detail="Training disabled in production")

    count_1d_2d, count_3d = count_data()
    # dataset_original = build_raw_dataset_train(db, n_data=int(form["cant_data"]))
    dataset_original = get_pairs_for_selection()
    dataset_original_smina = get_pairs_for_selection_smina()
    # print(len(dataset_original))
    # print(len(dataset_original_smina))
    

    return templates.TemplateResponse(
        "train.html",
        {
            "request": request,
            "count_1d_2d": count_1d_2d,
            "count_3d": count_3d,
            "pairs": dataset_original,
            "pairs2": dataset_original_smina
        }
    )

@router.post("/run")
async def run_training(
    request: Request,
    background_tasks: BackgroundTasks,
    model_type: str = Form(...),
    cv_folds: int = Form(...),
    n_trials: int = Form(...),
    scoring: str = Form(...),
    test_size: float = Form(...),
    random_state: int = Form(...),
    selected_pairs: list[int] = Form(...), 
    # xgb_cant_data: int = Form(...),
    # lgbm_cant_data: int = Form(...),
    # xgb_params: str = Form(None),
    # lgbm_params: str = Form(None),
):
    # db: Session = SessionLocal()
    # db: Session = SessionLocal()

    # count_1d_2d = db.query(func.count()).select_from(TrainingPair).scalar()

    # count_3d = db.query(func.count()).select_from(SminaTrainingPair).scalar()
    count_1d_2d, count_3d = count_data()
    dataset_original = get_pairs_for_selection()
    dataset_original_smina = get_pairs_for_selection_smina()

    # =========================
    # Crear task con mensajes
    # =========================
    task_id = create_task_list()

    # print(selected_pairs)

    try:
        form = await request.form()

        # ✅ luego background
        background_tasks.add_task(
            run_training_opt_with_task,
            model_type,
            cv_folds,
            n_trials,
            scoring,
            test_size,
            random_state,
            task_id,
            selected_pairs,
            # xgb_cant_data,
            # lgbm_cant_data,
            form
        )

        

        return templates.TemplateResponse(
            "train.html",
            {
                "request": request,
                # "models": models,
                # "model_1": model_1,
                # "model_2": model_2,
                "task_id": task_id,
                "count_1d_2d": count_1d_2d,
                "count_3d": count_3d,
                "pairs": dataset_original,       # 👈 Agregado para arreglar el JSON serializable
                "pairs2": dataset_original_smina, # 👈 Agregado para arreglar el JSON serializable
                "loading": True
            }
        )
    
        # return {
        #     # "request": request,
        #     # "models": models,
        #     # "model_1": model_1,
        #     # "model_2": model_2,
        #     "task_id": task_id,
        #     "count_1d_2d": count_1d_2d,
        #     "count_3d": count_3d,
        #     "pairs": dataset_original,       # 👈 Agregado para arreglar el JSON serializable
        #     "pairs2": dataset_original_smina, # 👈 Agregado para arreglar el JSON serializable
        #     "loading": True
        # }

    except Exception as e:
        fail_task(task_id, str(e))
        raise

    # return JSONResponse({"task_id": task_id})


@router.get("/result/{task_id}", response_class=HTMLResponse)
def training_result(request: Request, task_id: str):
    # registry = ModelRegistry()
    # models = registry.list_models()
    # db: Session = SessionLocal()

    # count_1d_2d = db.query(func.count()).select_from(TrainingPair).scalar()

    # count_3d = db.query(func.count()).select_from(SminaTrainingPair).scalar()

    count_1d_2d, count_3d = count_data()
    dataset_original = get_pairs_for_selection()
    dataset_original_smina = get_pairs_for_selection_smina()

    task = get_task(task_id)

    if not task or task["status"] != "done":
        return templates.TemplateResponse(
            "models.html",
            {
                "request": request,
                # "models": models,
                "error": "Resultado no disponible"
            }
        )

    data = task["result"]

    return templates.TemplateResponse(
        "train.html",
        {
            "request": request,
            # "models": models,
            "loading": True,
            "best_params": data["best_params"],
            "best_value": data["best_value"],
            "n_trials": data["n_trials"],
            "count_1d_2d": count_1d_2d,
            "count_3d": count_3d,
            "pairs": dataset_original,       # 👈 Agregado para arreglar el JSON serializable
            "pairs2": dataset_original_smina  # 👈 Agregado para arreglar el JSON serializable
        }
    )



