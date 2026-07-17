# backend/services/mfa.py
import os, time, uuid, hashlib, random, string, json
from typing import Optional
import redis
import asyncio
from utils.redis_dep import MFA_PREFIX
from utils.settings import MFA_TTL_SECONDS, PEPPER, REDIS_HOST, REDIS_PORT

def get_redis():
    return redis.Redis(
        host=REDIS_HOST,
        port=int(REDIS_PORT),
        db=0
    )


def hash_code(code: str) -> str:
    return hashlib.sha256((PEPPER + ":" + code).encode()).hexdigest()


def _random_code(n=6) -> str:
    return "".join(random.choices(string.digits, k=n))

def verify_code(ch_id: str, code: str) -> str | None:
    """Return user_id on success; None on failure."""
    ch = get_challenge(ch_id)
    if ch:
        return ch["uid"]
    return None

def start_challenge(user_id: str, email: str) -> dict:
    r = get_redis()
    print("start challenges redis: ", r)
    cid = str(uuid.uuid4())
    code = _random_code()
    payload = {
        "uid": user_id,
        "code_hash": hash_code(code),
        "attempts_left": 5,
        "created_at": int(time.time()),
        "resend_available_at": int(time.time()) + 45,
        "email": email
    }
    r.setex(f"{MFA_PREFIX}:{cid}", int(MFA_TTL_SECONDS), json.dumps(payload))
    return {"challenge_id": cid, "code": code, "email": email}

def get_challenge(cid: str) -> Optional[dict]:
    r = get_redis()
    raw = r.get(f"{MFA_PREFIX}:{cid}")
    return json.loads(raw) if raw else None

def update_challenge(cid: str, data: dict):
    r = get_redis()
    ttl = r.ttl(f"{MFA_PREFIX}:{cid}")
    if ttl > 0:
        r.setex(f"{MFA_PREFIX}:{cid}", ttl, json.dumps(data))

def clear_challenge(cid: str):
    print(f"in clear_challenges with {cid}")
    print(f"getting challenge")
    print(get_challenge(cid))
    r = get_redis()
    r.delete(f"{MFA_PREFIX}:{cid}")
    print(f"getting challenge after clear")
    print(get_challenge(cid))
  



