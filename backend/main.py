# backend/main.py
import os
import sys
from pathlib import Path
import logging
from dotenv import load_dotenv
from fastapi.responses import FileResponse, HTMLResponse
from fastapi import Depends, FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.routing import APIRoute
from sqlalchemy.orm import Session
import redis.asyncio as redis

# Controls which .env to load: dev/prod (independent of docker/local)
APP_CONFIG = os.getenv("APP_CONFIG", "dev").lower()   # dev | prod

env_files = {
    "dev": ".env.dev",
    "stage": ".env.stage",
    "prod": ".env.prod",
}
env_file = env_files.get(APP_CONFIG, ".env.dev")
env_path = Path(__file__).resolve().parent.parent / env_file

load_dotenv(dotenv_path=env_path)

import utils.settings  # ensure settings are loaded

from utils.logging_config import setup_logger
from routers import admin, auth, contact, media, public_media, setup
from services.share_service import get_domain_share_tags, is_preview_crawler
from utils.db import get_session
from utils.settings import BRAND_NAME, PUBLIC_BASE_URL

# --- App ---
app = FastAPI(title=f"{BRAND_NAME} API")


logger = setup_logger()
logger.info("Backend started")

# --- CORS (env-based; adjust as needed) ---
DEFAULT_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:5000",
    f"https://{utils.settings.DOMAIN}",
]
allow_origins = os.getenv("ALLOW_ORIGINS", ",".join(DEFAULT_ORIGINS)).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in allow_origins if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type"],
)

# --- Include API routers FIRST ---
# Keep a consistent style: put business endpoints under /api, auth under /auth
app.include_router(contact.router, prefix="/api")
app.include_router(setup.router, prefix="/setup")
app.include_router(admin.router, prefix="/setup")
app.include_router(admin.router, prefix="/admin")
app.include_router(media.router, prefix="/media")
app.include_router(auth.router,  prefix="/auth")       
app.include_router(public_media.router,  prefix="/public")        

# --- 2) Runtime layout (frontend dist) -------------------------------------
# Controls where static files live: docker/local (independent of dev/prod)
RUN_MODE = os.getenv("RUN_MODE", "local").lower()     # docker | local

FRONTEND_DIST = Path("/frontend_dist") if RUN_MODE == "docker" else (
    Path(__file__).resolve().parent.parent / "frontend" / "dist"
)


if FRONTEND_DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")
    logger.info(f"frontend dist: {FRONTEND_DIST}")
    

# Final catch-all (GET + HEAD): serve index.html only if the path is not a real file.
def _index_html() -> FileResponse:
    logger.info("returning index.html")
    return FileResponse(FRONTEND_DIST / "index.html")


@app.get("/m/{domain_name}", include_in_schema=False)
async def domain_share_or_spa(
    domain_name: str,
    request: Request,
    db: Session = Depends(get_session),
):
    ua = request.headers.get("user-agent", "")
    if is_preview_crawler(ua):
        base_url = PUBLIC_BASE_URL.rstrip("/") or str(request.base_url).rstrip("/")
        html = get_domain_share_tags(domain_name, db, base_url=base_url)
        return HTMLResponse(content=html, status_code=200)

    return _index_html()


@app.get("/{full_path:path}", include_in_schema=False)
async def spa_get(full_path: str):
    candidate = FRONTEND_DIST / full_path
    logger.info(f"App is starting. Spa_get candidate is {candidate}")

    if candidate.is_file():
        # Let StaticFiles serve it (prevents duplicate work)
        return FileResponse(candidate)
    return _index_html()


@app.head("/{full_path:path}", include_in_schema=False)
async def spa_head(full_path: str):
    # mirror GET behavior for HEAD
    candidate = FRONTEND_DIST / full_path
    logger.info(f"spa_head candidate is {candidate}")
    if candidate.is_file():
        return FileResponse(candidate)
    return _index_html()


# --- Debug: print routes once on startup (optional) ---
# for r in app.router.routes:
#     if isinstance(r, APIRoute):
#         print("ROUTE:", r.path, list(r.methods))
