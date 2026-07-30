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
        subject="Verification Code",
        recipients=[email],
        body=f"""
            <h3>Your verification code is:</h3>
            <h1 style="letter-spacing: 4px">{code}</h1>
            <p>This code expires in 15 minutes.</p>
        """,
        subtype=MessageType.html
    )
    await fast_mail.send_message(message)

async def send_reset_email(email: str, code: str):
    message = MessageSchema(
        subject="Recover password",
        recipients=[email],
        body=f"""
            <h3>You requested to recover your password</h3>
            <h1 style="letter-spacing: 4px">{code}</h1>
            <p>This code expires in 15 minutes. If it wasn't you, ignore this email.</p>
        """,
        subtype=MessageType.html
    )
    await fast_mail.send_message(message)


async def send_collaboration_email(target_email: str, sender_email: str, subject: str, content: str):
    message = MessageSchema(
        subject=f"Colaboración Molpai: {subject}",
        recipients=[target_email],
        body=f"""
            <h2>Nueva solicitud de colaboración</h2>
            <p><strong>De:</strong> {sender_email}</p>
            <p><strong>Asunto:</strong> {subject}</p>
            <hr>
            <p style="white-space: pre-wrap;">{content}</p>
        """,
        subtype=MessageType.html
    )
    await fast_mail.send_message(message)
