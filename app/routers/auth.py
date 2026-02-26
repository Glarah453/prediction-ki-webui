
from fastapi import APIRouter, UploadFile, File, Form, Request, Depends
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Template


# from app.db.utils import load_excel, normalize_columns, validate_email_format, hash_password
from app.db.crud import (
    voc_alls,
    voc_info_by_name, 
    vocs_ki_interactions, 
    obp_alls,
    obp_info_by_name,
    proteins_ki_interactions, 
)


router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
def auth_page(request: Request):
    # db: Session = SessionLocal()
    
    try:
        # vocs = db.query(VOC).order_by(VOC.name).all()
        # proteins = db.query(Protein).order_by(Protein.name).all()
        vocs = voc_alls()
        proteins = obp_alls()

        return templates.TemplateResponse(
            "dataset.html",
            {
                "request": request,
                "vocs": vocs,
                "proteins": proteins,
                "active_tab": "subir_excel_1D_2D"
            }
        )

    except Exception as e:
        return templates.TemplateResponse(
            "dataset.html",
            {
                "request": request,
                "error": str(e),
                "active_tab": "subir_excel_1D_2D"
            }
        )



# @router.post("/register")
# def register(
#     username: str,
#     email: str,
#     password: str,
#     db: Session = Depends(get_db)
# ):
#
#     # validar email formato
#     email = validate_email_format(email)
#
#     if not email:
#         raise HTTPException(400, "Email inválido")
#
#     # verificar si existe
#     existing = db.query(User).filter(
#         (User.email == email) | (User.username == username)
#     ).first()
#
#     if existing:
#         raise HTTPException(400, "Usuario o email ya existe")
#
#     # hash password
#     password_hash = hash_password(password)
#
#     new_user = User(
#         username=username,
#         email=email,
#         password_hash=password_hash,
#         role="user"
#     )
#
#     db.add(new_user)
#     db.commit()
#
#     return {"message": "Usuario creado"}
#
#
# @router.post("/login")
# def login(
#     request: Request,
#     email: str,
#     password: str,
#     db: Session = Depends(get_db)
# ):
#
#     user = db.query(User).filter(User.email == email).first()
#
#     if not user:
#         raise HTTPException(401, "Usuario no existe")
#
#     if not verify_password(password, user.password_hash):
#         raise HTTPException(401, "Password incorrecta")
#
#     request.session["user_id"] = user.id
#
#     return {"message": "Login exitoso"}



@router.get("/logout")
def logout(request: Request):

    request.session.clear()

    return {"message": "Logout exitoso"}
