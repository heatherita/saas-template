# backend/services/reset_limits.py
import os, time, json
import redis
from utils.settings import REDIS_HOST, REDIS_PORT
from fastapi import HTTPException
from utils.redis_dep import get_redis

r = redis.Redis(host=REDIS_HOST, port=int(REDIS_PORT), db=0)

def _norm_email(email: str) -> str:
    return (email or "").strip().lower()

def _cooldown_key(prefix: str, email: str) -> str:
    return f"{prefix}:cd:{email}"

def _ip_cooldown_key(prefix: str, ip: str) -> str:
    return f"{prefix}:cdip:{ip}"

def _counter_key(prefix: str, email: str, window: str) -> str:
    # window ∈ {"h","d"}
    return f"{prefix}:cnt:{window}:{email}"

def _ip_counter_key(prefix: str, ip: str, window: str) -> str:
    return f"{prefix}:cntip:{window}:{ip}"

async def check_cooldown(prefix: str, email: str, ip: str, cd_seconds: int):
    email = _norm_email(email)
    # email cooldown
    ttl = r.ttl(_cooldown_key(prefix, email))
    if ttl and ttl > 0:
        raise HTTPException(status_code=429, detail=f"Please wait {ttl}s before requesting another reset.")
    # ip cooldown (optional — protects shared addresses)
    ipttl = r.ttl(_ip_cooldown_key(prefix, ip))
    if ipttl and ipttl > 0:
        raise HTTPException(status_code=429, detail=f"Please wait {ipttl}s before requesting another reset from this IP.")

async def start_cooldown(prefix: str, email: str, ip: str, cd_seconds: int):
    email = _norm_email(email)
    r.setex(_cooldown_key(prefix, email), cd_seconds, "1")
    r.setex(_ip_cooldown_key(prefix, ip), cd_seconds, "1")

async def bump_counters(prefix: str, email: str, ip: str, per_hour: int, per_day: int):
    email = _norm_email(email)
    # hour counter
    hkey = _counter_key(prefix, email, "h")
    if r.incr(hkey) == 1:
        r.expire(hkey, 60 * 60)
    if per_hour and int(r.get(hkey) or 0) > per_hour:
        raise HTTPException(status_code=429, detail="Too many reset requests this hour. Try later.")

    # day counter
    dkey = _counter_key(prefix, email, "d")
    if r.incr(dkey) == 1:
        r.expire(dkey, 24 * 60 * 60)
    if per_day and int(r.get(dkey) or 0) > per_day:
        raise HTTPException(status_code=429, detail="Too many reset requests today. Try tomorrow.")

    # (Optional) per-IP versions (useful if you see abuse)
    # hip = _ip_counter_key(prefix, ip, "h")
    # if r.incr(hip) == 1:
    #     r.expire(hip, 60 * 60)
    #
    # dip = _ip_counter_key(prefix, ip, "d")
    # if r.incr(dip) == 1:
    #     r.expire(dip, 24 * 60 * 60)
