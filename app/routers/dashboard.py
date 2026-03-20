
from fastapi import APIRouter, UploadFile, File, Form, Request, Depends
from fastapi.responses import HTMLResponse, StreamingResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from app.core.templates import templates

from app.core.dependencies import require_role
from app.core.pagination import generate_pagination
from app.db.crud import (
    get_changes_with_training_pairs,
    # get_changes_with_proteins,
    # get_changes_with_vocs,
    get_all_users,
    get_user_info_by_id,
    update_role_user,
    user_cascade_delete,
)

# router = APIRouter()
router = APIRouter(dependencies=[Depends(require_role("admin"))])


@router.get("/", response_class=HTMLResponse)
def dashboard_page(request: Request):
    try:
        
        change_pairs = get_changes_with_training_pairs()
        # result = get_changes_with_training_pairs(page=page, per_page=10)

        # change_proteins = get_changes_with_proteins()
        # change_vocs = get_changes_with_vocs()
        alls_users = get_all_users()

        # print(change_pairs)
        # pages = generate_pagination(page, result["total_pages"])

        return templates.TemplateResponse(
            "dashboard.html",
            {
                "request": request,
                "change_pairs": change_pairs.to_dict(orient="records"),
                # "change_proteins": change_proteins.to_dict(orient="records"),
                # "change_vocs": change_vocs.to_dict(orient="records"),
                "alls_users": alls_users.to_dict(orient="records"),
                "active_tab": "tabla_pair"
            }
        )
        
        # return templates.TemplateResponse("dashboard.html", {
        #     "request": request,
        #     "change_pairs": result["data"],
        #     "page": page,
        #     "total_pages": result["total_pages"],
        #     "total": result["total"],
        #     "pages": pages,        # ← lista generada
        #     "active_tab": "tabla_pair"
        # })
    except Exception as e:
        return templates.TemplateResponse(
            "dashboard.html",
            {
                "request": request,
                "error": str(e),
                "active_tab": "tabla_pair"
            }
        )


@router.get("/user/{user_id}/edit", response_class=HTMLResponse)
def edit_user_page(
    request: Request,
    user_id: str,
):
    user = request.session.get("user")
    user_role = user["role"]
    if user_role == "admin":
    
        # user_id = user["id"]
        result = get_user_info_by_id(user_id)
        
        return templates.TemplateResponse("dashboard/edit_user.html", {
            "request": request,
            # "data_user": result.to_dict(orient="records"),
            "data_user": result,
            "user_id": user_id
        })
    else:
        return RedirectResponse(url=f"/403", status_code=303)

@router.post("/user/{user_id}/edit")
def edit_update_rol_user(
    request: Request,
    user_id: str,
    user_update_role: str = Form(...),
):
    user = request.session.get("user")
    user_role = user["role"]
    if user_role == "admin":
        try:
            # user_id = user["id"]

            # ✅ Verificar usuario
            user_data = update_role_user(user_id, user_update_role)

            return RedirectResponse(url="/dashboard", status_code=303)

        except Exception as e:
            return templates.TemplateResponse(
                "dashboard/edit_user.html",
                {
                    "request": request,
                    "error": str(e),
                    "user_update_role": user_update_role,
                    "user_id": user_id
                }
            )
    else:
        return RedirectResponse(url="/403", status_code=303)



@router.post("/user/{user_id}/delete")
def edit_update_rol_user(
    request: Request,
    user_id: str,
):
    user = request.session.get("user")
    # Verificación de Admin
    if not user or user.get("role") != "admin":
        return RedirectResponse(url="/403", status_code=303)

    try:
        # user_id = user["id"]

        # ✅ Verificar usuario
        user_data = user_cascade_delete(user_id)

            # Redirigir al dashboard
        response = RedirectResponse(url="/dashboard", status_code=303)
        
        # Opcional: Forzar que no se use cache para que los datos sean frescos
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        return response

    except Exception as e:
        return templates.TemplateResponse(
            "dashboard.html",
            {
                "request": request,
                "error": str(e),
                "user_id": user_id
            }
        )

