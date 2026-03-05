# app/core/permissions.py

ROLE_PERMISSIONS = {
    "user": [
        "/dataset",
        "/data",        # /data/protein/{id} y /data/compound/{id}
    ],
    "trainer": [
        "/dataset",
        "/data",
        "/models",
        "/train",
    ],
    "admin": [
        "/dataset",
        "/data",
        "/models",
        "/train",
        "/dashboard",
    ]
}

def has_permission(role: str, path: str) -> bool:
    allowed = ROLE_PERMISSIONS.get(role, [])
    return any(path.startswith(p) for p in allowed)
