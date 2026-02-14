from datetime import datetime
import uuid
import time
from threading import Event
from typing import Dict, List
# import optuna

TASKS = {}
# TASK_LOGS: Dict[str, List[str]] = {}
TASK_CANCEL_FLAGS: Dict[str, Event] = {}
# TASK_CANCEL_FLAGS: dict[str, Event] = {}
# TASK_LOGS: dict[str, list[str]] = {}


def create_task():
    task_id = str(uuid.uuid4())
    TASKS[task_id] = {
        "status": "running",
        "progress": 0,
        "message": "Iniciando...",
        # "messages": [],
        "result": None,
        "error": None,
        "updated_at": time.time()
        # "created_at": datetime.utcnow().isoformat()
    }
    return task_id

# def create_task_list():
#     task_id = str(uuid.uuid4())
#     TASKS[task_id] = {
#         "status": "running",
#         "progress": 0,
#         # "message": "Iniciando...",
#         "messages": [],
#         "result": None,
#         "error": None,
#         # "updated_at": time.time()
#         "created_at": datetime.utcnow().isoformat()
#     }
#     return task_id

def update_task(
        task_id, 
        message=None,
        progress=None,
        times=None,
        alert=None,
        end=None,
        result=None,
        status=None
):
    task = TASKS.get(task_id)
    if not task:
        return

    if message is not None:
        task["message"] = message

    if progress is not None:
        task["progress"] = progress

    if times is not None:
        task["times"] = times

    if alert is not None:
        task["alert"] = alert

    if end is not None:
        task["end"] = end

    if result is not None:
        task["result"] = result

    if status is not None:
        task["status"] = status

    task["updated_at"] = time.time()

def append_task_message(task_id: str, text: str):
    task = TASKS.get(task_id)
    if not task:
        return

    task.setdefault("messages", []).append({
        "ts": datetime.utcnow().isoformat(),
        "text": text
    })


def fail_task(task_id, error):
    task = TASKS.get(task_id)
    if not task:
        return

    task.update({
        "status": "error",
        "error": str(error),
        "progress": 100,
        "updated_at": time.time()
    })

def get_task(task_id):
    return TASKS.get(task_id)


def get_task_public(task_id: str):
    task = TASKS.get(task_id)
    if not task:
        return None

    # 👇 SOLO info serializable
    return {
        "id": task_id,
        "status": task["status"],
        "progress": task.get("progress", 0),
        "message": task.get("message", "")
    }


def create_task_list():

    task_id = str(uuid.uuid4())

    TASKS[task_id] = {
        "status": "running",
        "progress": 0,
        "alert": None,
        "end": None,
        "times": "⏳ Calculando.... ",
        "message": "🔍 Iniciando...",
        "messages": [],
        "result": None,
        "error": None,
        "updated_at": time.time()
    }

    TASK_CANCEL_FLAGS[task_id] = Event()
    # TASK_LOGS[task_id] = []

    return task_id


def cancel_task(task_id: str):
    if task_id in TASK_CANCEL_FLAGS:
        TASK_CANCEL_FLAGS[task_id].set()


def is_task_cancelled(task_id: str) -> bool:
    # raise optuna.TrialPruned("Cancelado por el usuario")
    return TASK_CANCEL_FLAGS.get(task_id, Event()).is_set()


# def log_task(task_id: str, message: str):
#     if task_id in TASK_LOGS:
#         TASK_LOGS[task_id].append(message)
#


