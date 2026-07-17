import os
import smtplib, ssl
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
from utils.settings import ADMIN_EMAIL, BRAND_NAME, EMAIL_ENABLED, FROM_EMAIL, FROM_NAME, SMTP_PASS, SMTP_SERVER, SMTP_SSL_ENABLED, SMTP_USER

logger = logging.getLogger(__name__)

def _should_send() -> bool:
    if EMAIL_ENABLED == "1":
        logger.info("EMAIL_ENABLED is set to 1, sending email")
        return True
    return False


# maybe put all this in utils/mail.py eventually

def send_mfa_email(to_email: str, code: str):
    print("in send_mfa_email to: code:", to_email, code)
    subject = f"Your {BRAND_NAME} login code"
    text_body= f"Your one-time code is: {code}\nIt expires in 10 minutes."
    send_text_email(text_body, subject, to_email)

def send_reset_email(to_email: str,reset_link: str):
    subject = "Password Reset Request"

    text_body = (
        f"Hello,\n\nClick this link to reset your password:\n{reset_link}\n\n"
        "This link expires in 15 minutes. If you didn't request this, ignore this email."
    )

    html_body = f"""
        <html>
          <body style="font-family: Arial, sans-serif; line-height:1.5;">
            <p>Hello,</p>
            <p>Click the button below to reset your password. This link expires in <b>15 minutes</b>.</p>
            <p style="margin:24px 0;">
              <a href="{reset_link}" 
                 style="background:#0ea5e9;color:#fff;padding:10px 16px;border-radius:6px;
                        text-decoration:none;display:inline-block">
                 Reset Password
              </a>
            </p>
            <p>If the button doesn’t work, copy and paste this URL into your browser:<br>
              <span style="word-break:break-all;color:#334155;">{reset_link}</span>
            </p>
            <p style="color:#64748b;">If you didn’t request this, you can safely ignore this email.</p>
          </body>
        </html>
        """.strip()
    logger.info(f"about to send html email to {to_email}")
    send_html_email(text_body, html_body, subject, to_email)


def mask_email(email: str) -> str:
    try:
        local, domain = email.split("@")
        return f"{local[0]}***@{domain[0]}***.{domain.split('.')[-1]}"
    except Exception:
        return "***"


def send_text_email(text_body:str, subject:str, to_email: str):
    if not to_email:
        to_email = ADMIN_EMAIL
        logger.info(f"using admin email {to_email}")
    if not _should_send():
        logger.info(f"[EMAIL NO-OP] Would send to {to_email}: {subject}\n{text_body}")
        return

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = formataddr((FROM_NAME, FROM_EMAIL))
    msg["To"] = to_email
    msg.attach(MIMEText(text_body, "plain"))

    if SMTP_SSL_ENABLED:
        send_ssl_email(to_email,msg)
    else:
        send_regular_email(to_email,msg)


def send_html_email(text_body:str, html_body:str, subject:str, to_email: str):
    if not to_email:
        to_email = ADMIN_EMAIL
        logger.info(f"using admin email {to_email}")
    if not _should_send():
        logger.info(f"[EMAIL NO-OP] Would send to {to_email}: {subject}\n{text_body}")
        return

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = formataddr((FROM_NAME, FROM_EMAIL))
    msg["To"] = to_email
    msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    if SMTP_SSL_ENABLED:
        send_ssl_email(to_email,msg)
    else:
        send_regular_email(to_email,msg)
        
    
    
def send_ssl_email(to_email:str, msg:MIMEMultipart):
    with smtplib.SMTP_SSL(SMTP_SERVER, smtplib.SMTP_SSL_PORT) as server:
        logger.info(f"connecting to SMTP SSL server {SMTP_SERVER}:{smtplib.SMTP_SSL_PORT} as {SMTP_USER}")
        result = server.login(SMTP_USER, SMTP_PASS)
        logger.info(f"logged in to SMTP SSL server with result: {result}")
        server.sendmail(FROM_EMAIL, [to_email], msg.as_string())
        logger.info(f"[EMAIL SENT] to {to_email}")
        
def send_regular_email(to_email:str, msg:MIMEMultipart):
    with smtplib.SMTP(SMTP_SERVER, smtplib.SMTP_PORT) as server:
        logger.info(f"connecting to SMTP server {SMTP_SERVER}:{smtplib.SMTP_PORT} as {SMTP_USER}")
        result = server.login(SMTP_USER, SMTP_PASS)
        logger.info(f"logged in to SMTP server with result: {result}")
        server.sendmail(FROM_EMAIL, [to_email], msg.as_string())
        logger.info(f"[EMAIL SENT] to {to_email}")