
from fastapi import APIRouter, UploadFile, File, Form, Request, Depends
from fastapi.responses import HTMLResponse, StreamingResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from app.core.templates import templates
from app.core.config import config

from app.core.dependencies import require_role
from app.core.cloudinary_upload import upload_news_image, delete_news_image   # ajusta el import
# from app.core.pagination import generate_pagination
from app.db.crud import (
    get_changes_with_training_pairs,
    get_changes_with_proteins,
    get_changes_with_vocs,
    get_all_users,
    get_user_info_by_id,
    update_role_user,
    user_cascade_delete,
    pair_cascade_delete,
    pair_cascade_delete_bulk,
    protein_cascade_delete,
    voc_cascade_delete,
    get_pairs_dataframe,
)
from app.db.news import (
    admin_news_list, admin_news_get,
    admin_news_create, admin_news_update, admin_news_delete,
)
from app.db.models import NewsCategory
from typing import Optional

# router = APIRouter()
router = APIRouter(dependencies=[Depends(require_role("admin"))])

# ══════════════════════════════════════════════════════════════════
#  HELPER — verifica sesión admin
# ══════════════════════════════════════════════════════════════════
 
def _admin_or_403(request: Request):
    user = request.session.get("user")
    if not user or user.get("role") != "admin":
        return None
    return user
 

def _is_protected_user(user_id: str) -> bool:
    """Retorna True si el user_id corresponde al user zero (no editable)."""
    result = get_user_info_by_id(user_id)
    if not result:
        return False
    return result.email == config.MAIL_USERNAME

 
# ══════════════════════════════════════════════════════════════════
#  DASHBOARD PRINCIPAL
# ══════════════════════════════════════════════════════════════════
 
@router.get("/", response_class=HTMLResponse)
def dashboard_page(request: Request, tab: str = "tabla_pair"):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)

    try:
        change_pairs = get_changes_with_training_pairs()
        change_proteins = get_changes_with_proteins()
        change_vocs = get_changes_with_vocs()
        alls_users   = get_all_users()
        news_items   = admin_news_list()

        # Convertir NaT a None real de Python
        alls_users['last_edit'] = alls_users['last_edit'].astype(object).where(
            alls_users['last_edit'].notna(), other=None
        )
        # print(change_pairs)
        # print(change_pairs["training_pair_id"])
        # print(change_proteins)
        # print(change_vocs)
        # print(alls_users)
        # print(news_items)
 
        return templates.TemplateResponse("dashboard.html", {
            "request":      request,
            "change_pairs": change_pairs.to_dict(orient="records"),
            "change_proteins": change_proteins.to_dict(orient="records"),
            "change_vocs": change_vocs.to_dict(orient="records"),
            "alls_users":   alls_users.to_dict(orient="records"),
            "news_items":   news_items.to_dict(orient="records"),
            "user_zero":   config.MAIL_USERNAME,
            "active_tab":   tab,
        })
    except Exception as e:
        return templates.TemplateResponse("dashboard.html", {
            "request": request, "error": str(e), "active_tab": tab,
        })
 


# ══════════════════════════════════════════════════════════════════
#  Tabla PAIR
# ══════════════════════════════════════════════════════════════════
 
# @router.get("/interaction/{pair_id}/edit", response_class=HTMLResponse)
# def edit_user_page(request: Request, pair_id: str):
#     if not _admin_or_403(request):
#         return RedirectResponse(url="/403", status_code=303)
#     # if _is_protected_user(pair_id):
#     #     return RedirectResponse(url="/403", status_code=303)
#     result = get_user_info_by_id(pair_id)
#     return templates.TemplateResponse("dashboard/edit_user.html", {
#         "request": request, "data_user": result, "pair_id": pair_id,
#     })
#
#
# @router.post("/interaction/{pair_id}/edit")
# def edit_update_rol_user(request: Request, pair_id: str, user_update_role: str = Form(...)):
#     if not _admin_or_403(request):
#         return RedirectResponse(url="/403", status_code=303)
#     # if _is_protected_user(pair_id):
#     #     return RedirectResponse(url="/403", status_code=303)
#     try:
#         update_role_user(pair_id, user_update_role)
#         return RedirectResponse(url="/dashboard?tab=tabla_pair", status_code=303)
#     except Exception as e:
#         return templates.TemplateResponse("dashboard/edit_user.html", {
#             "request": request, "error": str(e),
#             "user_update_role": user_update_role, "pair_id": pair_id,
#         })


@router.get("/interaction/export")
def export_results_in_excel(ranking_id: str):
    cached = get_ranking(ranking_id)
    if not cached:
        return {"error": "There is no ranking to export. Please run the prediction again."}
 
    df     = cached["df"]
    title  = cached["title"]
    output = io.BytesIO()
 
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Ranking", index=False)
    output.seek(0)
 
    filename = f"{title.replace(' ', '_')}.xlsx"
 
    # ── NO llamar delete_ranking aquí ──────────────────────────
    # El cache se mantiene hasta que:
    #   a) Expira el TTL (1 semana)
    #   b) El usuario hace una nueva predicción (sobrescribe el ranking_id)
    #   c) Se llama a /export/clear manualmente
    # ────────────────────────────────────────────────────────────
 
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
 
 
@router.post("/interaction/{pair_id}/delete")
def delete_interaction(request: Request, pair_id: int):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)
    # if _is_protected_user(pair_id):
    #     return RedirectResponse(url="/403", status_code=303)
    # print(pair_id)

    try:
        result = pair_cascade_delete(pair_id)
        response = RedirectResponse(url="/dashboard?tab=tabla_pair", status_code=303)
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        return response
    except Exception as e:
        return templates.TemplateResponse("dashboard.html", {
            "request": request, "error": str(e), "active_tab": "tabla_pair",
        })


@router.post("/interaction/bulk-delete")
def bulk_delete_interactions(
    request: Request,
    pair_ids: list[int] = Form(...)
):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)
    try:
        print(pair_ids)
        result = pair_cascade_delete_bulk(pair_ids)
        return RedirectResponse(url="/dashboard/?tab=tabla_pair", status_code=303)
    except Exception as e:
        return templates.TemplateResponse("dashboard.html", {
            "request": request, "error": str(e), "active_tab": "tabla_pair",
        })



# ══════════════════════════════════════════════════════════════════
#  Proteina
# ══════════════════════════════════════════════════════════════════
 
@router.post("/protein/{protein_id}/delete")
def delete_protein(request: Request, protein_id: int):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)
    # if _is_protected_user(user_id):
    #     return RedirectResponse(url="/403", status_code=303)

    # print(protein_id)

    try:
        protein_cascade_delete(protein_id)
        response = RedirectResponse(url="/dashboard?tab=tabla_protein", status_code=303)
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        return response
    except Exception as e:
        return templates.TemplateResponse("dashboard.html", {
            "request": request, "error": str(e), "active_tab": "tabla_protein",
        })




# ══════════════════════════════════════════════════════════════════
#  Vocs
# ══════════════════════════════════════════════════════════════════
 
@router.post("/voc/{voc_id}/delete")
def delete_voc(request: Request, voc_id: int):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)
    # if _is_protected_user(user_id):
    #     return RedirectResponse(url="/403", status_code=303)

    print(voc_id)
    try:
        voc_cascade_delete(voc_id)
        response = RedirectResponse(url="/dashboard?tab=tabla_voc", status_code=303)
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        return response
    except Exception as e:
        return templates.TemplateResponse("dashboard.html", {
            "request": request, "error": str(e), "active_tab": "tabla_voc",
        })



 
# ══════════════════════════════════════════════════════════════════
#  USUARIOS
# ══════════════════════════════════════════════════════════════════
 
@router.get("/user/{user_id}/edit", response_class=HTMLResponse)
def edit_user_page(request: Request, user_id: str):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)
    if _is_protected_user(user_id):
        return RedirectResponse(url="/403", status_code=303)
    result = get_user_info_by_id(user_id)
    return templates.TemplateResponse("dashboard/edit_user.html", {
        "request": request, "data_user": result, "user_id": user_id,
    })
 
 
@router.post("/user/{user_id}/edit")
def edit_update_rol_user(request: Request, user_id: str, user_update_role: str = Form(...)):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)
    if _is_protected_user(user_id):
        return RedirectResponse(url="/403", status_code=303)
    try:
        update_role_user(user_id, user_update_role)
        return RedirectResponse(url="/dashboard?tab=tabla_user", status_code=303)
    except Exception as e:
        return templates.TemplateResponse("dashboard/edit_user.html", {
            "request": request, "error": str(e),
            "user_update_role": user_update_role, "user_id": user_id,
        })
 
 
@router.post("/user/{user_id}/delete")
def delete_user(request: Request, user_id: str):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)
    if _is_protected_user(user_id):
        return RedirectResponse(url="/403", status_code=303)

    try:
        user_cascade_delete(user_id)
        response = RedirectResponse(url="/dashboard?tab=tabla_user", status_code=303)
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        return response
    except Exception as e:
        return templates.TemplateResponse("dashboard.html", {
            "request": request, "error": str(e), "active_tab": "tabla_user",
        })
 


# ══════════════════════════════════════════════════════════════════
#  NEWS — UPLOAD IMAGEN
#  Debe ir ANTES de /news/{news_id}/edit para que FastAPI no
#  confunda "upload-image" con un news_id entero.
# ══════════════════════════════════════════════════════════════════
 
@router.post("/news/delete-image")
async def news_delete_image(request: Request, payload: dict):
    """
    Elimina una imagen huérfana de Cloudinary.
    Llamado por JS cuando el usuario cancela sin guardar
    o cuando reemplaza una imagen recién subida.
    Acepta: { "url": "https://res.cloudinary.com/..." }
    """
    if not _admin_or_403(request):
        return JSONResponse({"error": "No autorizado"}, status_code=403)
    url = payload.get("url", "")
    if url:
        delete_news_image(url)   # falla silenciosamente si no existe
    return JSONResponse({"ok": True})
 
 
@router.post("/news/upload-image")
async def news_upload_image(request: Request, file: UploadFile = File(...)):
    """
    Llamado por fetch() desde el formulario JS.
    Sube a Cloudinary y devuelve { "url": "https://..." }.
    """
    if not _admin_or_403(request):
        return JSONResponse({"error": "No autorizado"}, status_code=403)
    url = await upload_news_image(file)
    return JSONResponse({"url": url})
 

 
# ══════════════════════════════════════════════════════════════════
#  NEWS — CREAR
# ══════════════════════════════════════════════════════════════════
 
@router.get("/news/create", response_class=HTMLResponse)
def news_create_get(request: Request):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)
    return templates.TemplateResponse("dashboard/news_form.html", {
        "request": request, "article": None, "categories": list(NewsCategory),
    })
 
 
@router.post("/news/create")
def news_create_post(
    request:      Request,
    title:        str = Form(...),
    body:         str = Form(...),
    summary:      str = Form(""),
    category:     str = Form("general"),
    cover_image:  str = Form(""),
    # Los toggles JS envían "true"/"false" como string via hidden input
    is_published: str = Form("false"),
    is_featured:  str = Form("false"),
):
    user = _admin_or_403(request)
    if not user:
        return RedirectResponse(url="/403", status_code=303)
    try:
        admin_news_create(
            author_id    = user["id"],
            title        = title,
            body         = body,
            summary      = summary or None,
            category     = category,
            cover_image  = cover_image or None,
            is_published = is_published == "true",
            is_featured  = is_featured  == "true",
        )
        return RedirectResponse(url="/dashboard?tab=tabla_news", status_code=303)
    except Exception as e:
        return templates.TemplateResponse("dashboard/news_form.html", {
            "request": request, "error": str(e),
            "article": None, "categories": list(NewsCategory),
        })
 
 
# ══════════════════════════════════════════════════════════════════
#  NEWS — EDITAR
#  Si el admin cambia la imagen → elimina la anterior de Cloudinary
# ══════════════════════════════════════════════════════════════════
 
@router.get("/news/{news_id}/edit", response_class=HTMLResponse)
def news_edit_get(request: Request, news_id: int):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)
    article = admin_news_get(news_id)
    if not article:
        return RedirectResponse(url="/dashboard?tab=tabla_news", status_code=303)
    return templates.TemplateResponse("dashboard/news_form.html", {
        "request": request, "article": article, "categories": list(NewsCategory),
    })
 
 
@router.post("/news/{news_id}/edit")
def news_edit_post(
    request:      Request,
    news_id:      int,
    title:        str = Form(...),
    body:         str = Form(...),
    summary:      str = Form(""),
    category:     str = Form("general"),
    cover_image:  str = Form(""),
    is_published: str = Form("false"),
    is_featured:  str = Form("false"),
):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)
    try:
        old_article = admin_news_get(news_id)
        old_url     = old_article.cover_image if old_article else None
        new_url     = cover_image or None
 
        # Si la imagen cambió, eliminar la anterior de Cloudinary
        if old_url and old_url != new_url:
            delete_news_image(old_url)
 
        admin_news_update(
            news_id,
            title        = title,
            body         = body,
            summary      = summary or None,
            category     = category,
            cover_image  = new_url,
            is_published = is_published == "true",
            is_featured  = is_featured  == "true",
        )
        return RedirectResponse(url="/dashboard?tab=tabla_news", status_code=303)
    except Exception as e:
        article = admin_news_get(news_id)
        return templates.TemplateResponse("dashboard/news_form.html", {
            "request": request, "error": str(e),
            "article": article, "categories": list(NewsCategory),
        })
 
 
# ══════════════════════════════════════════════════════════════════
#  NEWS — ELIMINAR
#  Borra la imagen de Cloudinary antes de eliminar el registro
# ══════════════════════════════════════════════════════════════════
 
@router.post("/news/{news_id}/delete")
def news_delete(request: Request, news_id: int):
    if not _admin_or_403(request):
        return RedirectResponse(url="/403", status_code=303)
    try:
        article = admin_news_get(news_id)
        if article and article.cover_image:
            delete_news_image(article.cover_image)   # primero Cloudinary
        admin_news_delete(news_id)                   # luego la BD
    except Exception:
        pass
    return RedirectResponse(url="/dashboard?tab=tabla_news", status_code=303) 



# ══════════════════════════════════════════════════════════════════
#  HELPER
# ══════════════════════════════════════════════════════════════════
 
def _parse_category(value: Optional[str]) -> Optional[NewsCategory]:
    """Convierte string a NewsCategory; retorna None si inválido."""
    if not value:
        return None
    try:
        return NewsCategory(value)
    except ValueError:
        return None

