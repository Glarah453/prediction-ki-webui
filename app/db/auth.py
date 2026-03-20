import random
from fastapi import Request
from passlib.context import CryptContext
from email_validator import validate_email, EmailNotValidError
from sqlalchemy import func, literal
from sqlalchemy.orm import Session
from app.db.database import SessionLocal
from app.db.database import get_db
from app.db.models import User, Sessions
from datetime import datetime, timedelta

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)

def hash_password(password: str):
    # bcrypt tiene límite de 72 bytes
    password = password[:72]
    return pwd_context.hash(password)

def verify_password(password: str, hash: str):
    return pwd_context.verify(password, hash)

def generate_code():
    return str(random.randint(100000, 999999))

def validate_email_format(email):

    try:
        valid = validate_email(email)
        return valid.email
    except EmailNotValidError:
        return None


def generate_avatar_color() -> str:
    """Genera un color hex aleatorio evitando colores muy claros"""
    r = random.randint(50, 200)
    g = random.randint(50, 200)
    b = random.randint(50, 200)
    return f"{r:02x}{g:02x}{b:02x}"

def get_avatar_url(username: str) -> str:
    color = generate_avatar_color()
    return f"https://ui-avatars.com/api/?name={username}&size=128&background={color}&color=fff"


def create_session(user_id: int) -> Sessions:
    """Crea una nueva sesión al iniciar login"""
    db: Session = SessionLocal()

    try:

        # Cerrar sesiones activas previas del mismo usuario
        close_active_sessions(user_id)

        # token = secrets.token_urlsafe(32)
        session = Sessions(
            user_id=user_id,
            # access_token=token,
            status="active",
            login_session=datetime.utcnow()
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        return session
    except Exception as e:
        raise ValueError("No se puede obtener el user en la db...", e)

    finally:
        db.close()

def close_session(user_id: int):
    """Cierra todas las sesiones activas del usuario"""

    db: Session = SessionLocal()
    try:

        db.query(Sessions).filter(
            Sessions.user_id == user_id,
            Sessions.status == "active"
        ).update({
            "status": "closed",
            "logout_session": datetime.utcnow()
        })
        db.commit()
    except Exception as e:
        raise ValueError("No se puede obtener el user en la db...", e)

    finally:
        db.close()

def close_active_sessions(user_id: int):
    """Cierra sesiones activas previas antes de crear una nueva"""
    close_session(user_id)

def has_active_session(user_id: int) -> bool:
    """Verifica si el usuario ya tiene sesión activa"""
    db: Session = SessionLocal()
    try:
        return db.query(Sessions).filter(
            Sessions.user_id == user_id,
            Sessions.status == "active"
        ).first() is not None

    except Exception as e:
        raise ValueError("No se puede obtener el user en la db...", e)

    finally:
        db.close()

def close_expired_sessions(max_hours: int = 168):
    """
    Cierra sesiones que llevan más de X horas activas sin logout.
    Llamar desde require_auth o un job periódico.
    168h = 7 días (igual que la cookie)
    """
    db: Session = SessionLocal()
    try:
        expiry = datetime.utcnow() - timedelta(hours=max_hours)
        db.query(Sessions).filter(
            Sessions.status == "active",
            Sessions.login_session < expiry
        ).update({
            "status": "closed",
            "logout_session": datetime.utcnow()
        })
        db.commit()
    except Exception as e:
        raise ValueError("No se puede obtener el user en la db...", e)

    finally:
        db.close()


# def exists_user(email, username):
def exists_user(email):
    db: Session = SessionLocal()
    try:
        existing = db.query(User).filter(
            # (User.email == email) | (User.username == username)
            User.email == email
        ).first() 

        return existing

    except Exception as e:
        raise ValueError("No se puede obtener el user en la db...", e)

    finally:
        db.close()

def create_user(
    # username, 
    email, 
    password_hash,
    # country,
    # institute,
    code, 
    expires
):

    db: Session = SessionLocal()
    try:
        avatar_url = get_avatar_url(email)
        new_user = User(
            # username=username,
            email=email,
            password_hash=password_hash,
            photo_url=avatar_url,
            # country=country,
            # institute=institute,
            role="user",
            is_verified=False,
            verification_code=code,
            code_expires_at=expires
        )
        db.add(new_user)
        db.commit()
        return new_user
    except Exception as e:
        db.rollback()
        raise ValueError("No se puede crear el user en la db...", e)

    finally:
        db.close()

def update_verify_user(user_id):
    db: Session = SessionLocal()
    
    try:
        db.query(User).filter(
            User.id == user_id,
        ).update({
            "is_verified": True,
            "verification_code": None,
            "code_expires_at": None
        })
        # user.is_verified = True
        # user.verification_code = None
        # user.code_expires_at = None
        db.commit()

        return db.query(User).filter(User.id == user_id).first()
    except Exception as e:
        db.rollback()
        raise ValueError("No se puede crear el user en la db...", e)

    finally:
        db.close()

def update_code_user(user_id, code):
    db: Session = SessionLocal()
    
    try:
        # user.verification_code = code
        # user.code_expires_at = datetime.utcnow() + timedelta(minutes=15)

        db.query(User).filter(
            User.id == user_id,
        ).update({
            "verification_code": code,
            "code_expires_at": datetime.utcnow() + timedelta(minutes=15)
        })
       
        db.commit()

        return db.query(User).filter(User.id == user_id).first()
    except Exception as e:
        db.rollback()
        raise ValueError("No se puede crear el user en la db...", e)

    finally:
        db.close()

def update_reset_password_user(user_id, password_hash):
    db: Session = SessionLocal()
    
    try:
        # user.password_hash = password_hash
        # user.verification_code = None
        # user.code_expires_at = None

        db.query(User).filter(
            User.id == user_id,
        ).update({
            "password_hash": password_hash,
            "verification_code": None,
            "code_expires_at": None
        })
       
        db.commit()

        return db.query(User).filter(User.id == user_id).first()
    except Exception as e:
        db.rollback()
        raise ValueError("No se puede crear el user en la db...", e)

    finally:
        db.close()
