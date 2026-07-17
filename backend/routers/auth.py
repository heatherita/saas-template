import json, os, logging, secrets, time
from dao.domains_db import get_domain_by_name
from fastapi import Depends, APIRouter, HTTPException, BackgroundTasks, Request, Response, status
from sqlalchemy.orm import Session
from sqlalchemy import text
from models.base import DomainRole, UserIn, DomainIn, Token, RefreshToken, RegisterIn, ResetRequest, ResetConfirm, UserOut, VerifyMFARequest, ResendMFARequest
from auth_providers.local_auth import LocalAuth
from dao.users_db import (
    create_password_hash,
    get_or_create_domain_role,
    get_user_by_identifier,
    get_user_by_username_or_email,
    set_user_password_hash,
    update_mfa_user,
)
from services.domain_service import create_domain_fs
from services.data_service import create_user_db_with_domain, create_domain_db
from models.db_models import User
from utils.api_helper import require_active_user, require_platform_admin, to_domain_out, to_user_out
from utils.redis_dep import get_redis, PWRESET_PREFIX
from utils.rate_limit import rate_limiter
from utils.db import SessionLocal, get_session
from utils.settings import ACCESS_COOKIE, ADMIN_EMAIL, APP_CONFIG, DATABASE_URL, DEFAULT_PROMPT_PLACEHOLDER, MFA_RESEND_COOLDOWN, PUBLIC_BASE_URL, REFRESH_COOKIE, RESET_COOLDOWN_SECONDS,RESET_PER_HOUR, RESET_PER_DAY
from services.mail_sender import send_reset_email, mask_email, send_mfa_email, send_text_email
from services.cooldown_limits import check_cooldown, bump_counters, start_cooldown
from services.mfa import hash_code, start_challenge, get_challenge, clear_challenge, update_challenge, _random_code

router = APIRouter()
logger = logging.getLogger(__name__)

auth_provider = LocalAuth()  # Later this could be GoogleAuth(), etc.



def cookie_opts(prod: bool):
    # Adjust for your setup
    # logger.info(f"setting cookie options, prod: {prod}")
    return {
        "httponly": True,
        "secure": prod,         # True on https
        "samesite": "lax",      # "none" if cross-site + secure True
        "path": "/",
    }


def deployed_env() -> bool:
    return APP_CONFIG in {"prod", "stage"}


@router.post("/register")
def register(p: RegisterIn, response: Response, db: Session = Depends(get_session),bg: BackgroundTasks = None):
    try:
        logger.info(f"calling create_user_db with {p.username}")
        #result = create_user_db(p, current_user_is_admin=False, db=db)
        if not p.domain_name:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Organization is required.")

        domain_in = DomainIn(
                domain_name=p.domain_name,
                fullname=p.domain_name,
                description="web domain",
                url=p.url,
                slug=p.domain_name
                )
        p.role_name = DomainRole.domain_admin.value
        
        test_user = get_user_by_username_or_email(db, p.username, p.email)
        test_domain = get_domain_by_name(db, p.domain_name)
        logger.info(f"register check existing user {test_user} domain {test_domain}")
        if test_user or test_domain:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username, email, or organization already exists. Please sign in or choose different values.",
            )
        else:
            logger.info(f"existing user or domain not found, creating both")
            get_or_create_domain_role(db, p.role_name)
            domain = create_domain_db(p.domain_name, domain_in, False, db)
            user = create_user_db_with_domain(p.domain_name, p, current_user_is_admin=False, db=db)
            user_out = to_user_out(user)
            domain_out = to_domain_out(domain)
            create_domain_fs(p.domain_name, DEFAULT_PROMPT_PLACEHOLDER)
            logger.info(f"updated user {user_out.username} with domain {domain_out.name}")
            body = f"New Registration from {p.fullname}\n\n"
            subject =  f"New Registration - {p.fullname}"

            if bg:
                bg.add_task(send_text_email,text_body=body,subject=subject,to_email=ADMIN_EMAIL)
            
            tokens = auth_provider.issue_tokens(p.username)
            opts = cookie_opts(prod=deployed_env())

            # Access token: short TTL
            response.set_cookie(
                key=ACCESS_COOKIE,
                value=tokens.access_token,
                max_age=15 * 60,
                **opts,
            )

            # Refresh token: longer TTL
            response.set_cookie(
                key=REFRESH_COOKIE,
                value=tokens.refresh_token,
                max_age=30 * 24 * 60 * 60,
                **opts,
            )
            return {"ok": True}
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        logger.exception("error trying to setup registration for %s", p.username)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="system error",
        )
    

@router.post("/login")
def login(user_in: UserIn, response: Response, db: Session = Depends(get_session), bg: BackgroundTasks = None) :

    logger.info(f"login attempt for {user_in.identifier}")
    user = auth_provider.authenticate_identifier(user_in, db)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if auth_provider.require_mfa(user):
        logger.info("starting challenges")
        ch = start_challenge(user_id=str(user.id), email=user.email)
        if bg:
            bg.add_task(send_mfa_email, ch["email"], ch["code"])
            return {
                "mfa_required": True,
                "challenge_id": ch["challenge_id"],
                "masked_email": mask_email(ch["email"])
            }
    logger.info(f"issuing tokens for {user_in.identifier}")
    tokens = auth_provider.issue_tokens(user_in.identifier)
    # return tokens
    
    opts = cookie_opts(prod=deployed_env())

    # Access token: short TTL
    response.set_cookie(
        key=ACCESS_COOKIE,
        value=tokens.access_token,
        max_age=15 * 60,
        **opts,
    )

    # Refresh token: longer TTL
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=tokens.refresh_token,
        max_age=7 * 24 * 60 * 60,
        **opts,
    )
    return {"ok": True}

@router.post("/mfa/enable")
def enable_mfa(user:User = Depends(require_active_user), db=Depends(get_session)):
    update_mfa_user(db, mfa_enabled=True, user_id=user.id)
    return {"ok": True}

@router.post("/mfa/disable")
def disable_mfa(user:User = Depends(require_active_user), db=Depends(get_session)):
    update_mfa_user(db, mfa_enabled=False, user_id=user.id)
    return {"ok": True}

@router.post("/mfa/verify")
def verify_mfa(payload: VerifyMFARequest, response: Response, db: Session = Depends(get_session)):
    ch = get_challenge(payload.challenge_id)
    if not ch:
        raise HTTPException(status_code=400, detail="Challenge expired")

    if ch["attempts_left"] <= 0:
        clear_challenge(payload.challenge_id)
        raise HTTPException(status_code=400, detail="Too many attempts")

    if hash_code(payload.code) != ch["code_hash"]:
        ch["attempts_left"] -= 1
        update_challenge(payload.challenge_id, ch)
        raise HTTPException(status_code=401, detail="Invalid code")

    # success: mint JWTs
    logger.info(f'in verify getting token for {payload.identifier} uid: {ch["uid"]}')

    tokens = auth_provider.issue_tokens(payload.identifier)
    logger.info("now clearing challenge")
    clear_challenge(payload.challenge_id)
    opts = cookie_opts(prod=deployed_env())

    # Access token: short TTL
    response.set_cookie(
        key=ACCESS_COOKIE,
        value=tokens.access_token,
        max_age=15 * 60,
        **opts,
    )

    # Refresh token: longer TTL
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=tokens.refresh_token,
        max_age=30 * 24 * 60 * 60,
        **opts,
    )
    return {"ok": True}

@router.post("/mfa/resend")
def resend_mfa(payload: ResendMFARequest,bg: BackgroundTasks = None):
    ch = get_challenge(payload.challenge_id)
    if not ch:
        raise HTTPException(status_code=400, detail="Challenge expired")

    now = int(time.time())
    if now < ch["resend_available_at"]:
        raise HTTPException(status_code=429, detail="Please wait before resending")

    # rotate code & extend TTL to full again
    # from services.mfa import _random_code
    new_code = _random_code()
    ch["code_hash"] = hash_code(new_code)
    ch["resend_available_at"] = now + int(MFA_RESEND_COOLDOWN)
    ch["attempts_left"] = 5
    update_challenge(payload.challenge_id, ch)
    bg.add_task(send_mfa_email, ch["email"], new_code)
    # send_mfa_email(ch["email"], new_code)
    return {"ok": True}

@router.post("/mfa/status")
def mfa_status(payload: ResendMFARequest, bg: BackgroundTasks = None):
    ch = get_challenge(payload.challenge_id)
    if not ch:
        raise HTTPException(status_code=400, detail="Challenge expired")
    return { "resend_available_at": ch["resend_available_at"], "attempts_left": ch["attempts_left"] }
    # now = int(time.time())
    # if now < ch["resend_available_at"]:
    #     raise HTTPException(status_code=429, detail="Please wait before resending")


@router.post("/refresh")
def refresh_token(request: Request, response: Response):
    refresh_token = request.cookies.get(REFRESH_COOKIE)
    logger.info(f"refresh token present? {bool(refresh_token)}")

    if not refresh_token:
        raise HTTPException(status_code=401, detail="Missing refresh token")

    new_tokens = auth_provider.refresh_token(refresh_token)
    if not new_tokens:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    opts = cookie_opts(prod=deployed_env())

    response.set_cookie(
        key=ACCESS_COOKIE,
        value=new_tokens.access_token,
        max_age=15 * 60,
        **opts,
    )

    response.set_cookie(
        key=REFRESH_COOKIE,
        value=new_tokens.refresh_token,
        max_age=7 * 24 * 60 * 60,
        **opts,
    )

    return {"ok": True}

@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(ACCESS_COOKIE, path="/")
    response.delete_cookie(REFRESH_COOKIE, path="/")
    return {"ok": True}


@router.get("/me", response_model=UserOut)
async def get_user(db: Session = Depends(get_session),user: str = Depends(require_active_user)):
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    user_out = to_user_out(user)
    return user_out


def create_reset_token_and_email(email):
    pass

@router.post("/password/reset/request", dependencies=[Depends(rate_limiter(limit=6, window=60, scope="auth"))])
async def reset_request(p: ResetRequest, req: Request,  r=Depends(get_redis), db: Session = Depends(get_session), bg: BackgroundTasks = None):
    client_ip = req.client.host or "unknown"
    print(f"pw reset vars {p} {PWRESET_PREFIX} ip: {client_ip} {RESET_PER_HOUR} {RESET_PER_DAY}")

    user = get_user_by_identifier(db, p.identifier)
    if not user:
        raise HTTPException(status_code=401, detail="User not found.")
    if not user.email:
        raise HTTPException(status_code=401, detail="Please contact customer support to setup email.")
    # 1) Enforce cooldown BEFORE doing any heavy work
    await check_cooldown(PWRESET_PREFIX, user.email, client_ip, RESET_COOLDOWN_SECONDS)

    # 2) Optional hourly/daily rate-limits
    await bump_counters(PWRESET_PREFIX, user.email, client_ip, RESET_PER_HOUR, RESET_PER_DAY)

    # 3) Issue token + send email (your existing function)
    # Always return ok to avoid user-enum
    if not user: return {"ok": True}
    token = secrets.token_urlsafe(32)
    data = {"uid": str(user.username), "iat": int(time.time())}
    await r.setex(f"{PWRESET_PREFIX}:{token}", 15 * 60, json.dumps(data))
    app_url = str(req.base_url);
    link = f"{PUBLIC_BASE_URL}/reset/confirm?token={token}"
    logger.info(f"link is {link}")
    if bg:
        bg.add_task(send_reset_email, user.email, link)
    else:
        send_reset_email(user.email, link)

    # 4) Start cooldown AFTER successful send
    await start_cooldown(PWRESET_PREFIX, user.email, client_ip, RESET_COOLDOWN_SECONDS)

    return {
        "ok": True,
        "cooldown_seconds": RESET_COOLDOWN_SECONDS,
        "masked_email": mask_email(user.email),
        "message": "If that address exists, we sent a reset link."
    }


@router.post("/password/reset/confirm", dependencies=[Depends(rate_limiter(limit=6, window=60, scope="auth"))])
async def reset_confirm(p: ResetConfirm, db: Session = Depends(get_session), r=Depends(get_redis)):
    logger.info(f"in reset/confirm with token {p.token}")
    key = f"{PWRESET_PREFIX}:{p.token}"
    raw = await r.get(key)
    if not raw:
        raise HTTPException(status_code=400, detail="Invalid or expired token")
    await r.delete(key)  # one-time
    uid = json.loads(raw)["uid"]
    set_user_password_hash(db, uid, create_password_hash(p.new_password))
    return {"ok": True}

@router.get("/health/redis")
async def auth_health_redis(r=Depends(get_redis),user: User = Depends(require_platform_admin)):
    try:
        pong = await r.ping()
        return {"service": "auth", "redis": bool(pong)}
    except Exception as e:
        return {"service": "auth", "redis": False, "error": str(e)}

@router.get("/health/db")
def auth_health_db(user: User = Depends(require_platform_admin)):
    postgres = _check_postgres()
    status = "ok" if postgres   .get("ok") else "degraded"
    return {
        "service": "auth",
        "status": status,
        "postgres": postgres,
    }


def _check_postgres():
    detail = {"postgres_url": DATABASE_URL}
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1;"))
        return {"ok": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Postgres health check failed: {e}")
    
