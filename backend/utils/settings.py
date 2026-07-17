import os

APP_NAME = os.getenv("APP_NAME", "saas-portal")
APP_NAMESPACE = os.getenv("APP_NAMESPACE", "saas-portal")
DOMAIN = os.getenv("DOMAIN", "")
APP_CONFIG = os.getenv("APP_CONFIG", "dev") # dev|prod  -> dotenv selection
RUN_MODE = os.getenv("RUN_MODE", "local") #docker|local -> runtime layout

BRAND_NAME= os.getenv("VITE_BRAND_NAME", "SaaS Portal")
SMTP_PASS = os.getenv("YAHOO_SMTP_PW")

SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.mail.yahoo.com")
SMTP_SSL_PORT   = int(os.getenv("SMTP_SSL_PORT", "465"))  # SSL
SMTP_PORT   = int(os.getenv("SMTP_PORT", "587"))  # SSL
SMTP_USER   = os.getenv("SMTP_USER", "")          # e.g. yourname@yahoo.com
FROM_NAME   = os.getenv("EMAIL_FROM_NAME", BRAND_NAME)
FROM_EMAIL  = os.getenv("EMAIL_FROM", SMTP_USER)  # default to SMTP_USER

SMTP_SSL_ENABLED = os.getenv("ENABLE_SMTP_SSL", "1") 
EMAIL_ENABLED   = os.getenv("EMAIL_ENABLED", "0")   # "1" to force send even in local

# Redis
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
REDIS_HOST=os.getenv("REDIS_HOST", "redis")
REDIS_PORT=os.getenv("REDIS_PORT", "6379")

SETUP_DOMAIN = "setup_domain"
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


ALLOWED_DOMAIN_ROLES = { # must be in roles table
    "domain_admin",
    "domain_member",
    "domain_viewer",
}
INITIAL_IMPORT_PW = os.getenv("INITIAL_IMPORT_PW", "changeme")
DEFAULT_SELF_ROLE = "domain_admin"
PLATFORM_ADMIN_OVERRIDE = os.getenv("AB_PLATFORM_ADMIN_OVERRIDE", "0") == "1"
DEFAULT_PROMPT_PLACEHOLDER = "Default prompt no longer needed. Please remove from system."

PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "http://localhost:5173")
BASE_STAGING_PATH = os.getenv("BASE_STAGING_PATH", "/tmp")
BASE_MEDIA_PATH = os.getenv("BASE_MEDIA_PATH", "media")
BASE_LOG_PATH = "/log"
# Optional ClamAV integration. Disabled by default for the media-only dev app.
AV_ENABLED = os.getenv("ENABLE_AV", "0") == "1"
POSTGRES_DB = os.getenv("POSTGRES_DB", "saas_portal")
POSTGRES_USER = os.getenv("POSTGRES_USER", "saas_portal")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "changeme")
DATABASE_URL = os.getenv("POSTGRES_URL") or (
    "postgresql"
    f"://{POSTGRES_USER}:{POSTGRES_PASSWORD}@db:5432/{POSTGRES_DB}"
)
FB_UA_MARKERS = ("facebookexternalhit", "facebot", "twitterbot", "slackbot", "linkedinbot")

AWS_REGION = os.getenv("AWS_REGION", "us-east-2")
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
S3_NAME = os.getenv("S3_NAME", "saas-portal-media")
MEDIA_ALLOWED_MIME = {
    "image/jpeg",
    "image/png",
    "image/gif",
    "image/webp",
    "video/mp4",
}
MEDIA_MIME_BY_EXTENSION = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".mp4": "video/mp4",
}
MEDIA_IMAGE_MAX_BYTES = int(os.getenv("MEDIA_IMAGE_MAX_BYTES", str(30 * 1024 * 1024)))
MEDIA_VIDEO_MAX_BYTES = int(os.getenv("MEDIA_VIDEO_MAX_BYTES", str(250 * 1024 * 1024)))

# Optional legacy document/RAG integration. Keep constants defined because older
# document routes still import them, but do not start Chroma in media-only dev.
CHROMA_HOST = os.getenv("CHROMA_HOST", "chroma")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8000"))

# Optional ClamAV integration. Only used when AV_ENABLED is true.
CLAMAV_HOST = os.getenv("CLAMAV_HOST", "clamav")
CLAMAV_PORT = int(os.getenv("CLAMAV_PORT", "3310"))
CLAMD_SOCKET=os.getenv("CLAMD_SOCKET", "/var/run/clamav/clamd.ctl")
CLAMD_TIMEOUT=float(os.getenv("CLAMD_TIMEOUT", "6.0"))
MAX_BYTES = 30 * 1024 * 1024  # 10 MB hard cap

# Convenience flags
USE_SQLALCHEMY = bool(DATABASE_URL)  # flips on automatically when you set DB_URL

#auth tokens
ACCESS_COOKIE = os.getenv("ACCESS_COOKIE","ab_access")
REFRESH_COOKIE = os.getenv("REFRESH_COOKIE","ab_refresh")

#auth vars
RESET_COOLDOWN_SECONDS = 60        # block immediate re-requests
RESET_PER_HOUR = 5                 # optional soft limit
RESET_PER_DAY = 20                 # optional soft limit

#mfa codes
MFA_CODE_LENGTH = 6
MFA_TTL_SECONDS = os.getenv("MFA_TTL_SECONDS", 600)
MFA_MAX_ATTEMPTS = 5
MFA_RESEND_COOLDOWN = 45        # seconds
PEPPER = os.getenv("MFA_PEPPER", "change-me")
WORKER_REFRESH_SECRET = os.getenv("WORKER_REFRESH_SECRET", "change-me")
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")

#ingest service
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
