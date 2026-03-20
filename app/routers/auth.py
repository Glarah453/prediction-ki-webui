
from fastapi import APIRouter, Form, Request, Depends
from fastapi.responses import HTMLResponse, StreamingResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from app.core.templates import templates


from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.db.database import SessionLocal
from app.db.database import get_db
# from app.db.utils import load_excel, normalize_columns, validate_email_format, hash_password
from app.core.mail import send_verification_email, send_reset_email
# from app.db.auth import hash_password, verify_password, generate_code, validate_email_format
# from app.db.actions import (
#     exists_user, 
#     create_user, 
#     update_verify_user, 
#     update_code_user,
#     update_reset_password_user
# )

from app.db.auth import (
    create_session, 
    close_session,
    close_expired_sessions,
    hash_password, 
    verify_password, 
    generate_code, 
    validate_email_format,
    exists_user, 
    create_user, 
    update_verify_user, 
    update_code_user,
    update_reset_password_user
)


from app.db.crud import (
    get_user_info_by_email,
    # get_user_info_by_username_or_email,
)


router = APIRouter()
# templates = Jinja2Templates(directory="app/templates")



# ──────────────────────────────────────────
# PÁGINA PRINCIPAL AUTH
# ──────────────────────────────────────────
@router.get("/", response_class=HTMLResponse)
def auth_page(request: Request, next: str = "/"):
    return templates.TemplateResponse("auth.html", {
        "request": request,
        "next": next
    })


# ──────────────────────────────────────────
# REGISTER
# ──────────────────────────────────────────
@router.post("/register")
async def register(
    request: Request,
    # username: str = Form(...),
    email: str = Form(...),
    # country: str = Form(...),
    # institute: str = Form(...),
    password: str = Form(...),
    confirm: str = Form(...),
    next: str = Form(default="/"),   # ← recibe el next
    # db: Session = Depends(get_db)
):
    # Validar formato email
    email = validate_email_format(email)
    if not email:
        return templates.TemplateResponse("auth.html", {
            "request": request,
            "error": "Email inválido"
        })

    if password != confirm:
        return templates.TemplateResponse("auth.html", {
            "request": request,
            # "step": "new_password",
            "error": "Las contraseñas no coinciden"
        })

    # Verificar si ya existe
    # existing = db.query(User).filter(
    #     (User.email == email) | (User.username == username)
    # ).first()

    # existing = exists_user(email, username)
    existing = exists_user(email)

    if existing:
        return templates.TemplateResponse("auth.html", {
            "request": request,
            "error": "Usuario o email ya existe"
        })

    password_hash = hash_password(password)

    # Crear usuario sin verificar
    code = generate_code()
    expires = datetime.utcnow() + timedelta(minutes=15)

    new_user = create_user(
        # username,
        email,
        password_hash,
        # country,
        # institute,
        code,
        expires
    )

    # Enviar código por correo
    await send_verification_email(email, code)

    # Guardar email en sesión para usarlo en la verificación
    request.session["pending_email"] = email
    request.session["next_url"] = next   # ← lo guarda para verify
    return RedirectResponse(url="/auth/verify", status_code=302)


# ── SOLO DESARROLLO - eliminar en producción ──────────
# @router.get("/preview/verify")
# def preview_verify(request: Request):
#     return templates.TemplateResponse("auth/verify.html", {
#         "request": request,
#         "email": "test@correo.com"
#     })
#
# @router.get("/preview/reset-request")
# def preview_reset_request(request: Request):
#     return templates.TemplateResponse("auth/reset_password.html", {
#         "request": request,
#         "step": "request"
#     })
#
# @router.get("/preview/reset-verify")
# def preview_reset_verify(request: Request):
#     return templates.TemplateResponse("auth/reset_password.html", {
#         "request": request,
#         "step": "verify",
#         "email": "test@correo.com"
#     })
#
# @router.get("/preview/reset-newpass")
# def preview_reset_newpass(request: Request):
#     return templates.TemplateResponse("auth/reset_password.html", {
#         "request": request,
#         "step": "new_password"
#     })


# ──────────────────────────────────────────
# VERIFICAR CÓDIGO (registro)
# ──────────────────────────────────────────
@router.get("/verify", response_class=HTMLResponse)
def verify_page(request: Request):
    email = request.session.get("pending_email")
    if not email:
        return RedirectResponse(url="/auth", status_code=302)
    return templates.TemplateResponse("auth/verify.html", {
        "request": request,
        "email": email
    })


@router.post("/verify")
def verify_code(
    request: Request,
    code: str = Form(...),
    # db: Session = Depends(get_db)
):
    email = request.session.get("pending_email")
    if not email:
        return RedirectResponse(url="/auth", status_code=302)

    # user = db.query(User).filter(User.email == email).first()
    user = get_user_info_by_email(email)

    if not user:
        return templates.TemplateResponse("auth/verify.html", {
            "request": request,
            "error": "Usuario no encontrado"
        })

    if user.verification_code != code:
        return templates.TemplateResponse("auth/verify.html", {
            "request": request,
            "email": email,
            "error": "Código incorrecto"
        })

    if datetime.utcnow() > user.code_expires_at:
        return templates.TemplateResponse("auth/verify.html", {
            "request": request,
            "email": email,
            "error": "Código expirado, solicita uno nuevo"
        })

    # ✅ Verificar usuario
    user = update_verify_user(user.id)
    # user.is_verified = True
    # user.verify_code = None
    # user.code_expires_at = None
    # db.commit()
    db_session = create_session(user.id)

    request.session.pop("pending_email", None)
    next_url = request.session.pop("next_url", "/")
    request.session["user"] = {
        "id": user.id,
        # "username": user.username,
        "email": user.email,
        "role": user.role,
        "photo": user.photo_url,
        "session_id": db_session.id
    }

    # return RedirectResponse(url="/dataset", status_code=302)

    # Al final, redirigir al next guardado
    # request.session["user"] = { ... }
    return RedirectResponse(url=next_url, status_code=302)


# ──────────────────────────────────────────
# REENVIAR CÓDIGO
# ──────────────────────────────────────────
@router.post("/resend-code")
async def resend_code(
    request: Request,
    # db: Session = Depends(get_db)
):
    email = request.session.get("pending_email")
    if not email:
        return RedirectResponse(url="/auth", status_code=302)

    # user = db.query(User).filter(User.email == email).first()
    user = get_user_info_by_email(email)
    if not user:
        return RedirectResponse(url="/auth", status_code=302)

    code = generate_code()
    user = update_code_user(user.id, code)
    # user.verify_code = code
    # user.code_expires_at = datetime.utcnow() + timedelta(minutes=15)
    # db.commit()

    await send_verification_email(email, code)

    return templates.TemplateResponse("auth/verify.html", {
        "request": request,
        "email": email,
        "message": "Código reenviado"
    })



# ──────────────────────────────────────────
# LOGIN
# ──────────────────────────────────────────
@router.post("/login")
def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    next: str = Form(default="/"),   # ← recibe el next del form
    # db: Session = Depends(get_db)
):
    # user = db.query(User).filter(User.email == email).first()
    # user = get_user_info_by_username_or_email(username_email)
    user = get_user_info_by_email(email)

    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse("auth.html", {
            "request": request,
            "error": "Credenciales incorrectas",
            "next": next
        })

    if not user.is_verified:
        request.session["pending_email"] = user.email
        request.session["next_url"] = next   # ← guarda también para verify
        return RedirectResponse(url="/auth/verify", status_code=302)
        
    db_session = create_session(user.id)

    request.session["user"] = {
        "id": user.id,
        # "username": user.username,
        "email": user.email,
        "role": user.role,
        "photo": user.photo_url,
        "session_id": db_session.id
    }

    # return RedirectResponse(url="/dataset", status_code=302)

    # Redirige al next o a / si no hay
    safe_next = next if next.startswith("/") else "/"
    return RedirectResponse(url=safe_next, status_code=302)


# ──────────────────────────────────────────
# FORGOT PASSWORD
# ──────────────────────────────────────────
@router.get("/forgot-password", response_class=HTMLResponse)
def forgot_page(request: Request):
    return templates.TemplateResponse("auth/reset_password.html", {
        "request": request,
        "step": "request"   # paso 1: pedir email
    })

@router.post("/forgot-password")
async def forgot_password(
    request: Request,
    email: str = Form(...),
    # db: Session = Depends(get_db)
):
    # user = db.query(User).filter(User.email == email).first()
    user = get_user_info_by_email(email)

    # Aunque no exista, no revelamos si el email está registrado
    if user:
        code = generate_code()
        user = update_code_user(user.id, code)
        # user.verify_code = code
        # user.code_expires_at = datetime.utcnow() + timedelta(minutes=15)
        # db.commit()
        await send_reset_email(email, code)

    request.session["reset_email"] = email

    return templates.TemplateResponse("auth/reset_password.html", {
        "request": request,
        "step": "verify",   # paso 2: ingresar código
        "email": email,
        "message": "Si el correo existe, recibirás un código"
    })


@router.post("/reset-verify")
def reset_verify(
    request: Request,
    code: str = Form(...),
    # db: Session = Depends(get_db)
):
    email = request.session.get("reset_email")
    if not email:
        return RedirectResponse(url="/auth/forgot-password", status_code=302)

    # user = db.query(User).filter(User.email == email).first()
    user = get_user_info_by_email(email)

    if not user or user.verification_code != code:
        return templates.TemplateResponse("auth/reset_password.html", {
            "request": request,
            "step": "verify",
            "email": email,
            "error": "Código incorrecto"
        })

    if datetime.utcnow() > user.code_expires_at:
        return templates.TemplateResponse("auth/reset_password.html", {
            "request": request,
            "step": "verify",
            "email": email,
            "error": "Código expirado"
        })

    # ✅ Código válido, permitir nueva password
    request.session["reset_verified"] = True

    return templates.TemplateResponse("auth/reset_password.html", {
        "request": request,
        "step": "new_password"   # paso 3: nueva contraseña
    })

@router.post("/reset-password")
def reset_password(
    request: Request,
    password: str = Form(...),
    confirm: str = Form(...),
    # db: Session = Depends(get_db)
):
    if not request.session.get("reset_verified"):
        return RedirectResponse(url="/auth/forgot-password", status_code=302)

    if password != confirm:
        return templates.TemplateResponse("auth/reset_password.html", {
            "request": request,
            "step": "new_password",
            "error": "Las contraseñas no coinciden"
        })

    email = request.session.get("reset_email")
    # user = db.query(User).filter(User.email == email).first()
    user = get_user_info_by_email(email)

    password_hash = hash_password(password)

    user = update_reset_password_user(user.id, password_hash)
    # user.password_hash = password_hash
    # user.verify_code = None
    # user.code_expires_at = None
    # db.commit()

    # Limpiar sesión temporal
    request.session.pop("reset_email", None)
    request.session.pop("reset_verified", None)

    return templates.TemplateResponse("auth.html", {
        "request": request,
        "message": "Contraseña actualizada, ya puedes iniciar sesión"
    })


# ──────────────────────────────────────────
# LOGOUT
# ──────────────────────────────────────────
@router.get("/logout")
def logout(request: Request):
    user = request.session.get("user")
    if user:
        # ✅ Cerrar sesión en BD
        close_session(user["id"])
    next_url = request.session.pop("next_url", "/")
    request.session.clear()

    return RedirectResponse(url=next_url, status_code=302)
    # return RedirectResponse(url="/auth", status_code=302)

