from typing import Optional
from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from app.core.templates import templates
from sqlalchemy.orm import Session
 
# ── ajusta estos imports a tu proyecto ──────────────────
from app.db.database import get_db
# from app.db.auth import get_current_user, require_admin   # tus dependencias de auth
from app.db.models import News, User, NewsCategory
from app.db.news import (
    news_list_public, news_count_public, news_get_by_slug, news_featured,
)
# ────────────────────────────────────────────────────────
 
router = APIRouter()
# templates = Jinja2Templates(directory="templates")
 
PER_PAGE = 9   # cards por página en la vista pública
 
 
# ══════════════════════════════════════════════════════════════════
#  RUTAS PÚBLICAS  — /news
# ══════════════════════════════════════════════════════════════════
 
@router.get("/", response_class=HTMLResponse, name="news_index")
async def news_index(
    request: Request,
    page: int = 1,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Lista de noticias pública con paginación y filtro por categoría."""
    cat = _parse_category(category)
    offset = (page - 1) * PER_PAGE
 
    news_items = news_list_public(category=cat, limit=PER_PAGE, offset=offset)
    total      = news_count_public(category=cat)
    featured   = news_featured() if page == 1 and not cat else []
    total_pages = max(1, -(-total // PER_PAGE))
 
    return templates.TemplateResponse(
        "news.html",
        {
            "request":      request,
            "news_items":   news_items,
            "featured":     featured,
            "categories":   list(NewsCategory),
            "current_cat":  cat,
            "page":         page,
            "total_pages":  total_pages,
            "total":        total,
        },
    )
 
 
@router.get("/{slug}", response_class=HTMLResponse, name="news_detail")
async def news_detail(
    slug: str,
    request: Request,
    db: Session = Depends(get_db),
):
    """Detalle de una noticia publicada."""
    # article = news_get_by_slug(slug)
    result = news_get_by_slug(slug)

    article = result[0]
    email = result[1]
    if not article:
        raise HTTPException(status_code=404, detail="Noticia no encontrada")
 
    # Noticias relacionadas de la misma categoría
    related = [
        n for n in news_list_public(category=article.category, limit=4)
        if n.slug != slug
    ][:3]
 
    return templates.TemplateResponse(
        "news/news_detail.html",
        {"request": request, "article": article, "email": email, "related": related},
    )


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
