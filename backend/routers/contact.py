import logging
from fastapi import APIRouter, HTTPException, Request, BackgroundTasks
from utils.settings import ADMIN_EMAIL
from models.base import ContactIn
from services.mail_sender import send_text_email

# contact us and email support

router = APIRouter()
logger = logging.getLogger(__name__)

CONTACT_TO = to_email = ADMIN_EMAIL
CONTACT_SUBJECT_PREFIX = "Website Contact:"



@router.post("/contact")
def contact(payload: ContactIn, request: Request, bg: BackgroundTasks = None):
    # simple spam trap
    if payload.hp:
        return {"ok": True}

    # assemble a clean text email; switch to HTML if your sender supports it
    logger.info(f"new contact us form: {payload}")
    body = (
        f"New website inquiry\n\n"
        f"From: {payload.name} <{payload.email}>\n"
        f"IP: {request.client.host}\n\n"
        f"Subject: {payload.subject}\n\n"
        f"Message: {payload.message}\n"
    )

    try:
        send_text_email(text_body=body,subject=f"{CONTACT_SUBJECT_PREFIX} {payload.subject}",to_email=CONTACT_TO)
        
        # if bg:
            # bg.add_task(send_text_email,text_body=body,subject=f"{CONTACT_SUBJECT_PREFIX} {payload.subject}",to_email=CONTACT_TO)
    except Exception as e:
        logger.error(f"failed to send contact us email: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to send message {e}") from e

    return {"ok": True}
