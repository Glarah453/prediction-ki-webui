# app/core/dependencies.py
from fastapi import Request, HTTPException, status
from fastapi.responses import RedirectResponse
from app.core.permissions import has_permission
from app.db.auth import close_expired_sessions
# from app.db.database import SessionLocal
from urllib.parse import quote
import random

def require_auth(request: Request):
    user = request.session.get("user")
    if not user:
        # Guarda la ruta actual para volver después del login
        path = request.url.path
        safe_next = quote(path)
        next_url = str(safe_next)
        # raise RedirectResponse(url=f"/auth?next={next_url}", status_code=302)
        raise HTTPException(
            status_code=status.HTTP_303_SEE_OTHER,
            detail="Redirecting to login",
            headers={"Location": f"/auth?next={next_url}"}
        )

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
