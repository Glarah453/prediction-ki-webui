import random
from fastapi import Request
from passlib.context import CryptContext
from email_validator import validate_email, EmailNotValidError

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)

def hash_password(password: str):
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
