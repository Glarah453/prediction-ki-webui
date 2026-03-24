 
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from app.db.database import SessionLocal
from sqlalchemy import select, desc, func
 
from app.db.models import News, User, NewsCategory   # ajusta el import a tu estructura
import pandas as pd
import pytz
 
chile_tz = pytz.timezone('America/Santiago')
# ══════════════════════════════════════════════════════
#  CONSULTAS PÚBLICAS  (usuario anónimo y rol 'user')
# ══════════════════════════════════════════════════════
 

# ══════════════════════════════════════════════════════════════════
#  PÚBLICAS
# ══════════════════════════════════════════════════════════════════
 
def news_list_public(category: Optional[str] = None, limit: int = 12, offset: int = 0) -> list:
    db: Session = SessionLocal()
    try:
        q = db.query(News).filter(News.is_published == True)
        if category:
            q = q.filter(News.category == category)
        return q.order_by(News.published_at.desc()).limit(limit).offset(offset).all()
    except Exception as e:
        raise ValueError("No se puede obtener las noticias:", e)
    finally:
        db.close()
 
 
def news_count_public(category: Optional[str] = None) -> int:
    db: Session = SessionLocal()
    try:
        q = db.query(News).filter(News.is_published == True)
        if category:
            q = q.filter(News.category == category)
        return q.count()
    except Exception as e:
        raise ValueError("No se puede contar las noticias:", e)
    finally:
        db.close()
 
 
def news_get_by_slug(slug: str) -> Optional[News]:
    db: Session = SessionLocal()
    try:
        return (
            db.query(
                News,
                User.email.label("email"),
            )
            .join(User, News.author_id == User.id)
            .filter(
                News.slug == slug,
                News.is_published == True
            )
            .first()
        )
    except Exception as e:
        raise ValueError("No se puede obtener la noticia:", e)
    finally:
        db.close()
 
 
def news_featured(limit: int = 3) -> list:
    db: Session = SessionLocal()
    try:
        return (
            db.query(News)
            .filter(News.is_published == True, News.is_featured == True)
            .order_by(News.published_at.desc())
            .limit(limit)
            .all()
        )
    except Exception as e:
        raise ValueError("No se puede obtener las noticias destacadas:", e)
    finally:
        db.close()
 
 
# ══════════════════════════════════════════════════════════════════
#  ADMIN
# ══════════════════════════════════════════════════════════════════
 
def admin_news_list(limit: int = 100, offset: int = 0) -> list:
    db: Session = SessionLocal()
    try:
        query = (
            db.query(
                User.photo_url.label("user_avatar"),
                User.role.label("user_role"),
                User.email.label("email"),
                News.id,
                News.slug,
                News.title,
                News.category,
                News.is_published,
                News.is_featured,
                News.created_at,
                News.updated_at,
            )
            .join(User, News.author_id == User.id)
            .order_by(News.created_at.desc())
            .limit(limit)
            .offset(offset)
            .all()
        )

        df = pd.DataFrame([row._mapping for row in query])
        
        return df
 
    except Exception as e:
        raise ValueError("No se puede obtener las noticias:", e)
    finally:
        db.close()
 
 
def admin_news_get(news_id: int) -> Optional[News]:
    db: Session = SessionLocal()
    try:
        return db.query(News).filter_by(id=news_id).first()
    except Exception as e:
        raise ValueError("No se puede obtener la noticia:", e)
    finally:
        db.close()
 
 
def admin_news_create(
    *,
    author_id: int,
    title: str,
    body: str,
    category: str = "general",
    summary: Optional[str] = None,
    cover_image: Optional[str] = None,
    is_published: bool = False,
    is_featured: bool = False,
) -> News:
    db: Session = SessionLocal()
    try:
        news = News(
            author_id=author_id,
            title=title,
            slug=_make_slug(title),
            summary=summary,
            body=body,
            category=category,
            cover_image=cover_image,
            is_published=is_published,
            is_featured=is_featured,
            published_at=datetime.now(chile_tz) if is_published else None,
        )
        db.add(news)
        db.commit()
        db.refresh(news)
        return news
    except Exception as e:
        raise ValueError("No se puede crear la noticia:", e)
    finally:
        db.close()
 
 
def admin_news_update(
    news_id: int,
    *,
    title: Optional[str] = None,
    body: Optional[str] = None,
    summary: Optional[str] = None,
    category: Optional[str] = None,
    cover_image: Optional[str] = None,
    is_published: Optional[bool] = None,
    is_featured: Optional[bool] = None,
) -> Optional[News]:
    db: Session = SessionLocal()
    try:
        news = db.query(News).filter_by(id=news_id).first()
        if not news:
            return None
 
        if title        is not None: news.title       = title
        if body         is not None: news.body         = body
        if summary      is not None: news.summary      = summary
        if category     is not None: news.category     = category
        if cover_image  is not None: news.cover_image  = cover_image
        if is_featured  is not None: news.is_featured  = is_featured
 
        if is_published is not None:
            if is_published and not news.is_published:
                news.published_at = datetime.now(chile_tz)   # primera publicación
            news.is_published = is_published
 
        news.updated_at = datetime.now(chile_tz)
        db.commit()
        return db.query(News).filter_by(id=news_id).first()
    except Exception as e:
        raise ValueError("No se puede actualizar la noticia:", e)
    finally:
        db.close()
 
 
def admin_news_delete(news_id: int) -> bool:
    db: Session = SessionLocal()
    try:
        news = db.query(News).filter_by(id=news_id).first()
        if not news:
            return False
        db.delete(news)
        db.commit()
        return True
    except Exception as e:
        raise ValueError("No se puede eliminar la noticia:", e)
    finally:
        db.close()
 
 
# ══════════════════════════════════════════════════════════════════
#  HELPER
# ══════════════════════════════════════════════════════════════════
 
def _make_slug(text: str) -> str:
    import re, unicodedata
    text = unicodedata.normalize("NFD", text.lower())
    text = text.encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return (text or "noticia")[:280]
