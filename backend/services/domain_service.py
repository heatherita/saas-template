import logging
import os
import time
from pathlib import Path

import clamd
from fastapi import HTTPException, UploadFile

from models.helper_models import get_stage_paths
from utils.settings import CLAMAV_HOST, CLAMAV_PORT, CLAMD_SOCKET, CLAMD_TIMEOUT, DEFAULT_PROMPT_PLACEHOLDER, MAX_BYTES


logger = logging.getLogger(__name__)


def ensure_domain_dirs(domain_name: str):
    stage_paths = get_stage_paths(domain_name)
    stage_paths.raw.mkdir(parents=True, exist_ok=True)
    stage_paths.processed.mkdir(parents=True, exist_ok=True)
    stage_paths.processed.chmod(0o770)
    stage_paths.sidecar.mkdir(parents=True, exist_ok=True)
    stage_paths.sidecar.chmod(0o770)
    stage_paths.dl.mkdir(parents=True, exist_ok=True)
    stage_paths.prompts.mkdir(parents=True, exist_ok=True)
    stage_paths.prompts.chmod(0o770)


async def upload_prompt(domain_name: str, prompt_file: Path, uf: UploadFile):
    logger.info(f"uploading prompt for {domain_name}: {uf.filename}")
    if uf.size and uf.size > MAX_BYTES:
        raise HTTPException(413, detail=f"{uf.filename} too large")

    with open(prompt_file, "wb") as f:
        bytes_written = 0
        while True:
            chunk = await uf.read(1024 * 1024)
            if not chunk:
                break
            f.write(chunk)
            bytes_written += len(chunk)

    logger.info(f"uploaded {uf.filename} to {prompt_file} size: {bytes_written}")
    if bytes_written == 0:
        rm(str(prompt_file))
        raise HTTPException(400, "Empty upload")

    return {"ok": True}


def rm(path: str):
    try:
        os.remove(path)
    except FileNotFoundError:
        pass


def av_scan_stream(tmp_path: str):
    cd = get_clamd()
    if not cd:
        raise HTTPException(status_code=503, detail="AV service unavailable")

    with open(tmp_path, "rb") as fp:
        fp.seek(0)
        res = cd.instream(fp)

    verdict, sig = res.get("stream", (None, None))
    if verdict != "OK":
        logger.error(f"AV scan VIRUS for {tmp_path}: {verdict} {sig}")
        rm(tmp_path)
        raise HTTPException(400, f"Virus detected: {sig or verdict}")
    return {"ok": True}


def get_clamd():
    for _ in range(8):
        try:
            cd = clamd.ClamdNetworkSocket(host=CLAMAV_HOST, port=CLAMAV_PORT, timeout=CLAMD_TIMEOUT)
            cd.ping()
            logger.info("using clamd from network socket")
            return cd
        except Exception as e:
            last_err = e
            time.sleep(0.75)

    logger.warning(f"ClamAV TCP failed: {CLAMAV_HOST} {CLAMAV_PORT} {CLAMD_TIMEOUT} {last_err}")

    if CLAMD_SOCKET:
        try:
            cd = clamd.ClamdUnixSocket(path=CLAMD_SOCKET, timeout=CLAMD_TIMEOUT)
            cd.ping()
            logger.info("using clamd from unix socket")
            return cd
        except Exception as e:
            logger.warning(f"ClamAV unix failed: {CLAMD_SOCKET} {CLAMD_TIMEOUT} {e}")
    return None


def av_scan(path: str):
    try:
        cd = clamd.ClamdNetworkSocket(CLAMAV_HOST, int(CLAMAV_PORT))
        cd.ping()
        result = cd.scan(path)
        verdict = list(result.values())[0][0] if result else "OK"
        logger.info(f"AV scan result for {path}: {verdict} {result}")
        if verdict != "OK":
            raise HTTPException(status_code=400, detail="Virus detected")
    except Exception:
        pass


def create_domain_fs(domain_name: str, prompt: str | None = None):
    if not prompt:
        prompt = DEFAULT_PROMPT_PLACEHOLDER
    logger.info(f"create_domain_fs for {domain_name}")
    ensure_domain_dirs(domain_name)
    stage_paths = get_stage_paths(domain_name)
    prompt_file = stage_paths.prompt_file
    if not prompt_file.exists():
        with open(prompt_file, "w") as f:
            f.write(prompt)
    return {"ok": True}
