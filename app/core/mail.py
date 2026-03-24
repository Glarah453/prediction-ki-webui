# app/core/mail.py
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig, MessageType
from app.core.config import config

mail_config = ConnectionConfig(
    MAIL_USERNAME   = config.MAIL_USERNAME,
    MAIL_PASSWORD   = config.MAIL_PASSWORD,
    MAIL_FROM       = config.MAIL_FROM,
    MAIL_PORT       = config.MAIL_PORT,
    MAIL_SERVER     = config.MAIL_SERVER,
    MAIL_STARTTLS   = True,
    MAIL_SSL_TLS    = False,
    USE_CREDENTIALS = True,
)

fast_mail = FastMail(mail_config)

async def send_verification_email(email: str, code: str):
    message = MessageSchema(
        subject="Código de verificación",
        recipients=[email],
        body=f"""
            <h3>Tu código de verificación es:</h3>
            <h1 style="letter-spacing: 4px">{code}</h1>
            <p>Este código expira en 15 minutos.</p>
        """,
        subtype=MessageType.html
    )
    await fast_mail.send_message(message)

async def send_reset_email(email: str, code: str):
    message = MessageSchema(
        subject="Recuperar contraseña",
        recipients=[email],
        body=f"""
            <h3>Solicitaste recuperar tu contraseña</h3>
            <h1 style="letter-spacing: 4px">{code}</h1>
            <p>Este código expira en 15 minutos. Si no fuiste tú, ignora este correo.</p>
        """,
        subtype=MessageType.html
    )
    await fast_mail.send_message(message)


async def send_collaboration_email(target_email: str, sender_email: str, email: str, subject: str, content: str):
    message = MessageSchema(
        subject=f"Colaboración Molpai: {subject}",
        recipients=[target_email],
        body=f"""
            <h2>Nueva solicitud de colaboración</h2>
            <p><strong>Cuenta de:</strong> {sender_email}</p>
            <p><strong>Correo del Formulario de contacto:</strong> {email}</p>
            <p><strong>Asunto:</strong> {subject}</p>
            <hr>
            <p style="white-space: pre-wrap;">{content}</p>
        """,
        subtype=MessageType.html
    )
    await fast_mail.send_message(message)
