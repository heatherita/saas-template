import os, redis.asyncio as redis

from utils.settings import REDIS_URL

_r = redis.from_url(REDIS_URL, decode_responses=True)

async def get_redis(): yield _r
PWRESET_PREFIX = "pwreset"
MFA_PREFIX = "mfa"
RL_PREFIX = "rl"