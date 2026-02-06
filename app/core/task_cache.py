import uuid
import time

TASKS = {}

# def create_task():
#     task_id = str(uuid.uuid4())
#     TASKS[task_id] = {
#         "status": "pending",
#         "progress": 0,
#         "message": "Inicializando",
#         "result": None,
#         "error": None
#     }
#     return task_id
#
# def update_task(task_id, *, status=None, progress=None, message=None, result=None):
#     task = TASKS.get(task_id)
#     if not task:
#         return
#     if status is not None:
#         task["status"] = status
#     if progress is not None:
#         task["progress"] = progress
#     if message is not None:
#         task["message"] = message
#     if result is not None:
#         task["result"] = result


# def create_task():
#     task_id = str(uuid.uuid4())
#     TASKS[task_id] = {
#         "status": "running",
#         "progress": 0,
#         "message": "Iniciando...",
#         "result": None,
#         "created_at": time.time()
#     }
#     return task_id
#
# def update_task(task_id, **kwargs):
#     if task_id in TASKS:
#         TASKS[task_id].update(kwargs)
#
#
# def fail_task(task_id, error: str):
#     update_task(task_id, status="error", message=error)



def create_task():
    task_id = str(uuid.uuid4())
    TASKS[task_id] = {
        "status": "running",
        "progress": 0,
        "message": "Iniciando...",
        "result": None,
        "error": None,
        "updated_at": time.time()
    }
    return task_id

# def update_task(task_id, **kwargs):
#     if task_id not in TASKS:
#         return  # ← CLAVE: no explota, pero tampoco miente
#
#     TASKS[task_id].update(kwargs)
#     TASKS[task_id]["updated_at"] = time.time()
#
# def fail_task(task_id, error):
#     if task_id not in TASKS:
#         return
#
#     TASKS[task_id].update({
#         "status": "error",
#         "error": error,
#         "progress": 100
#     })
#

def update_task(task_id, message=None, progress=None, result=None, status=None):
    task = TASKS.get(task_id)
    if not task:
        return

    if message is not None:
        task["message"] = message
    if progress is not None:
        task["progress"] = progress
    if result is not None:
        task["result"] = result
    if status is not None:
        task["status"] = status

    task["updated_at"] = time.time()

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
