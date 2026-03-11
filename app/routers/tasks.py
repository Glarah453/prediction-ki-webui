from fastapi import APIRouter, HTTPException
from app.core.task_cache import (
    get_task,
    get_task_public,
    create_task_list,
    append_task_message,
    update_task,
    is_task_cancelled,
    fail_task,
    # TASK_LOGS,
    TASK_CANCEL_FLAGS
)
import optuna

router = APIRouter()

# @router.get("/tasks/{task_id}")
@router.get("/{task_id}")
def task_status(task_id: str):
    #task = get_task(task_id)
    
    task = get_task_public(task_id)

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return task


@router.get("/tasks_list/{task_id}")
def get_task_status(task_id: str):
    task = get_task(task_id)
    if not task:
        raise HTTPException(status_code=404)

    return {
        "status": task["status"],
        "progress": task.get("progress", 0),
        "times": task["times"],
        "message": task["message"],
        "alert": task["alert"],
        "end": task["end"],
        "messages": task.get("messages", []),
    }


@router.post("/cancel/{task_id}")
def cancel_training(task_id: str):
    if task_id in TASK_CANCEL_FLAGS:
        TASK_CANCEL_FLAGS[task_id].set()
        # TASK_LOGS[task_id].append("⛔ Entrenamiento cancelado por el usuario")
        update_task(
            task_id, 
            alert="⛔⛔⛔ Entrenamiento cancelado por el usuario, deteniendo la optimización... ⛔⛔⛔"
        )
        append_task_message(
            task_id,
            "⛔⛔⛔ Entrenamiento cancelado por el usuario, deteniendo la optimización... ⛔⛔⛔"
        )
        # if is_task_cancelled(task_id):
        #     raise optuna.TrialPruned("Cancelado por el usuario")
        # optuna.TrialPruned("Cancelado por el usuario")
        return {"status": "cancelled"}
    return {"error": "task_id no encontrado"}

@router.post("/cancel_excel/{task_id}")
def cancel_upload_dataset(task_id: str):
    if task_id in TASK_CANCEL_FLAGS:
        TASK_CANCEL_FLAGS[task_id].set()
        # TASK_LOGS[task_id].append("⛔ Entrenamiento cancelado por el usuario")
        update_task(
            task_id, 
            alert="⛔⛔⛔ Proceso cancelado por el usuario, deteniendo la operación... ⛔⛔⛔"
        )
        append_task_message(
            task_id,
            "⛔⛔⛔ Proceso cancelado por el usuario, deteniendo la operación... ⛔⛔⛔"
        )
        # if is_task_cancelled(task_id):
        #     raise optuna.TrialPruned("Cancelado por el usuario")
        # optuna.TrialPruned("Cancelado por el usuario")
        return {"status": "cancelled"}
    return {"error": "task_id no encontrado"}

# @router.get("/logs/{task_id}")
# def get_logs(task_id: str):
#     return TASK_LOGS.get(task_id, [])
