# app/core/dependencies.py
from fastapi import Request
from fastapi.responses import RedirectResponse
from app.core.permissions import has_permission
from app.db.crud_sessions import close_expired_sessions
# from app.db.database import SessionLocal
import random

def require_auth(request: Request):
    user = request.session.get("user")
    if not user:
        # Guarda la ruta actual para volver después del login
        next_url = str(request.url.path)
        raise RedirectResponse(url=f"/auth?next={next_url}", status_code=302)

    if random.random() < 0.01:
        # db = SessionLocal()
        # try:
        close_expired_sessions()
        # finally:
            # db.close()

    return user


def require_role(*roles: str):
    """Uso: Depends(require_role('admin', 'trainer'))"""
    def checker(request: Request):
        user = require_auth(request)
        if user["role"] not in roles:
            raise RedirectResponse(url="/403", status_code=302)
        return user
    return checker
