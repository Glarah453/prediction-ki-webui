from fastapi import APIRouter, HTTPException
from app.core.task_cache import get_task, get_task_public

router = APIRouter()

# @router.get("/tasks/{task_id}")
@router.get("/{task_id}")
def task_status(task_id: str):
    #task = get_task(task_id)
    
    task = get_task_public(task_id)

    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return task
