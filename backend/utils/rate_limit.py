from models.db_models import User
from utils.api_helper import require_active_user
from fastapi import Request, HTTPException, status, Depends
from utils.redis_dep import get_redis, RL_PREFIX
import logging

logger = logging.getLogger(__name__)

# WINDOW, LIMIT = 300, 60
def rate_limiter(limit:int, window:int, scope:str):
    async def dep(req: Request, r=Depends(get_redis)):
        uid = getattr(req.state, "uid", None)
        ip = (req.headers.get("x-forwarded-for") or (req.client.host if req.client else "unknown")).split(",")[0].strip()
        
        # ip = (req.client.host if req.client else "unknown")
        who = f"user:{uid}" if uid else f"ip:{ip}"
        logger.info(f"rate_limit ip: {ip}")
        k = f"{RL_PREFIX}:{scope}:{who}"
        pipe = r.pipeline()
        pipe.incr(k); pipe.expire(k, window)
        count, _ = await pipe.execute()
        if count > limit:
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                                detail="Too many requests. Please try again in 10 minutes.")
    return dep

async def inject_user(request: Request, user: User = Depends(require_active_user)):
    logger.info(f"inject user: {user.username}")
    request.state.uid = user.username
