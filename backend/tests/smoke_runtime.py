#!/usr/bin/env python3

from __future__ import annotations

import json
import mimetypes
import os
import sys
import time
from pathlib import Path
from http.cookiejar import CookieJar
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import HTTPCookieProcessor, Request, build_opener
from uuid import uuid4


USAGE = """Usage:
    python3 backend/tests/smoke_runtime.py [base-url]

Defaults to AB_BASE_URL or http://localhost:8000.

On prod
    export AB_BASE_URL=https://example.com
    export AB_SMOKE_MEDIA_FILE=/frontend_dist/logo.png

If on localhost: (no need to login to backend container)
    export AB_SMOKE_MEDIA_FILE=frontend/public/logo.png

Optional authenticated checks:
    export AB_SMOKE_IDENTIFIER=heatherit4-testuser2@yahoo.com 
    export AB_SMOKE_PASSWORD='password' 
    export AB_SMOKE_DOMAIN=heatherpropes 
    export AB_SMOKE_VIDEO_FILE=backend/tests/fixtures/media/smoke-video.mp4 
        
    export AB_PLATFORM_ADMIN_OVERRIDE=1 (only for testing with platform_admin)
    python3 backend/tests/smoke_runtime.py
"""

if len(sys.argv) > 1 and sys.argv[1] in {"-h", "--help"}:
    print(USAGE)
    sys.exit(0)

BASE_URL = (sys.argv[1] if len(sys.argv) > 1 else os.getenv("AB_BASE_URL", "http://localhost:8000")).rstrip("/")
IDENTIFIER = os.getenv("AB_SMOKE_IDENTIFIER")
PASSWORD = os.getenv("AB_SMOKE_PASSWORD")
SMOKE_DOMAIN = os.getenv("AB_SMOKE_DOMAIN")
REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MEDIA_FILE = REPO_ROOT / "frontend" / "public" / "logo.png"
DEFAULT_VIDEO_FILE = REPO_ROOT / "backend" / "tests" / "fixtures" / "media" / "smoke-video.mp4"
VIDEO_FILE_ENV = os.getenv("AB_SMOKE_VIDEO_FILE")


def resolve_repo_path(value: str | Path) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = REPO_ROOT / path
    return path


SMOKE_MEDIA_FILE = resolve_repo_path(os.getenv("AB_SMOKE_MEDIA_FILE", str(DEFAULT_MEDIA_FILE)))
SMOKE_VIDEO_FILE = resolve_repo_path(VIDEO_FILE_ENV or DEFAULT_VIDEO_FILE)

cookie_jar = CookieJar()
opener = build_opener(HTTPCookieProcessor(cookie_jar))
failures: list[str] = []


def log(message: str) -> None:
    print(f"[runtime-smoke] {message}")


def request(
    method: str,
    path: str,
    *,
    json_body: dict | None = None,
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, str, str]:
    request_data = data
    request_headers = {"Accept": "application/json", **(headers or {})}
    if json_body is not None:
        request_data = json.dumps(json_body).encode("utf-8")
        request_headers["Content-Type"] = "application/json"

    req = Request(
        urljoin(BASE_URL + "/", path.lstrip("/")),
        data=request_data,
        headers=request_headers,
        method=method,
    )

    try:
        with opener.open(req, timeout=15) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return resp.status, resp.headers.get("content-type", ""), body
    except HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        return e.code, e.headers.get("content-type", ""), body
    except URLError as e:
        raise RuntimeError(f"Unable to reach {BASE_URL}: {e}") from e


def body_is_json(content_type: str, body: str) -> bool:
    if "application/json" in content_type.lower():
        return True
    try:
        json.loads(body)
        return True
    except Exception:
        return False


def parse_json(label: str, body: str) -> dict | None:
    try:
        parsed = json.loads(body)
    except Exception:
        failures.append(f"{label}: expected JSON response, got {body[:200]}")
        return None
    if not isinstance(parsed, dict):
        failures.append(f"{label}: expected JSON object, got {type(parsed).__name__}")
        return None
    return parsed


def multipart_form_data(fields: dict[str, str], file_field: str, file_path: Path) -> tuple[bytes, str]:
    boundary = f"ab-smoke-{uuid4().hex}"
    chunks: list[bytes] = []

    for name, value in fields.items():
        chunks.extend(
            [
                f"--{boundary}\r\n".encode("utf-8"),
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8"),
                str(value).encode("utf-8"),
                b"\r\n",
            ]
        )

    content_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    chunks.extend(
        [
            f"--{boundary}\r\n".encode("utf-8"),
            (
                f'Content-Disposition: form-data; name="{file_field}"; '
                f'filename="{file_path.name}"\r\n'
            ).encode("utf-8"),
            f"Content-Type: {content_type}\r\n\r\n".encode("utf-8"),
            file_path.read_bytes(),
            b"\r\n",
            f"--{boundary}--\r\n".encode("utf-8"),
        ]
    )
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def expect_status(method: str, path: str, expected: set[int], label: str) -> None:
    status, content_type, body = request(method, path)
    if status not in expected:
        failures.append(f"{label}: expected {sorted(expected)}, got {status} for {method} {path}: {body[:200]}")
        return
    log(f"OK {label}: {method} {path} -> {status}")


def expect_not_active_json_api(path: str) -> None:
    status, content_type, body = request("GET", path)
    if 200 <= status < 300 and body_is_json(content_type, body):
        failures.append(f"legacy endpoint still active as JSON API: GET {path} -> {status} {body[:200]}")
        return
    log(f"OK legacy removed: GET {path} -> {status}")


def login() -> bool:
    if not IDENTIFIER or not PASSWORD:
        log("Skipping authenticated checks; set AB_SMOKE_IDENTIFIER and AB_SMOKE_PASSWORD to enable them.")
        return False

    status, _, body = request(
        "POST",
        "/auth/login",
        json_body={"identifier": IDENTIFIER, "password": PASSWORD},
    )
    if status != 200:
        failures.append(f"login failed: expected 200, got {status}: {body[:200]}")
        return False
    log("OK login")
    return True


def first_domain_name(me: dict) -> str | None:
    if SMOKE_DOMAIN:
        return SMOKE_DOMAIN
    membership = first_domain_membership(me)
    domain = membership.get("domain") if membership else None
    if isinstance(domain, dict):
        name = domain.get("name")
        if isinstance(name, str) and name:
            return name
    return None


def first_domain_membership(me: dict) -> dict | None:
    domains = me.get("domains")
    if not isinstance(domains, list) or not domains:
        return None
    if SMOKE_DOMAIN:
        for membership in domains:
            domain = membership.get("domain") if isinstance(membership, dict) else None
            if isinstance(domain, dict) and domain.get("name") == SMOKE_DOMAIN:
                return membership
        return None
    membership = domains[0]
    return membership if isinstance(membership, dict) else None


def can_manage_domain_media(me: dict) -> bool:
    if me.get("is_platform_admin"):
        return True
    membership = first_domain_membership(me)
    return bool(membership and membership.get("role") == "domain_admin")


def can_upload_to_domain(me: dict) -> bool:
    if me.get("is_platform_admin"):
        return True
    membership = first_domain_membership(me)
    return bool(membership and membership.get("role") in {"domain_admin", "domain_member"})


def describe_smoke_user(me: dict) -> None:
    username = me.get("username") or me.get("email") or IDENTIFIER or "unknown user"
    domain_name = first_domain_name(me) or "no selected domain"
    membership = first_domain_membership(me)
    role = membership.get("role") if membership else None
    if me.get("is_platform_admin"):
        role = f"{role or 'no domain role'} + platform_admin"
    log(f"Testing as {username} from domain {domain_name} with role: {role or 'none'}")


def get_assets(path: str, label: str) -> list[dict] | None:
    status, _, body = request("GET", path)
    if status != 200:
        failures.append(f"{label}: expected 200, got {status}: {body[:200]}")
        return None
    data = parse_json(label, body)
    if data is None:
        return None
    assets = data.get("assets")
    if not isinstance(assets, list):
        failures.append(f"{label}: expected assets list, got {body[:200]}")
        return None
    return assets


def find_asset(assets: list[dict], asset_id: str) -> dict | None:
    return next((asset for asset in assets if asset.get("asset_id") == asset_id), None)


def expect_media_status(domain_name: str, asset_id: str, moderation_status: str, label: str) -> None:
    assets = get_assets(f"/media/list/{domain_name}", label)
    if assets is None:
        return
    asset = find_asset(assets, asset_id)
    if not asset:
        failures.append(f"{label}: uploaded asset {asset_id} not found in domain media list")
        return
    if asset.get("moderation_status") != moderation_status:
        failures.append(
            f"{label}: expected moderation_status={moderation_status}, got {asset.get('moderation_status')}"
        )
        return
    log(f"OK {label}: asset {asset_id} is {moderation_status}")


def expect_public_contains(domain_name: str, asset_id: str, expected: bool, label: str) -> None:
    assets = get_assets(f"/public/media/{domain_name}", label)
    if assets is None:
        return
    found = find_asset(assets, asset_id) is not None
    if found != expected:
        failures.append(f"{label}: expected public contains {asset_id}={expected}, got {found}")
        return
    log(f"OK {label}: public contains asset={found}")


def expect_public_all_contains(asset_id: str, expected: bool, label: str) -> None:
    assets = get_assets("/public/media", label)
    if assets is None:
        return
    found = find_asset(assets, asset_id) is not None
    if found != expected:
        failures.append(f"{label}: expected all-public contains {asset_id}={expected}, got {found}")
        return
    log(f"OK {label}: all-public contains asset={found}")


def expect_presigned(path: str, label: str) -> None:
    status, _, body = request("GET", path)
    if status != 200:
        failures.append(f"{label}: expected 200, got {status}: {body[:200]}")
        return
    data = parse_json(label, body)
    if data is None:
        return
    if not isinstance(data.get("url"), str) or not data["url"]:
        failures.append(f"{label}: missing presigned url: {body[:200]}")
        return
    log(f"OK {label}: presigned URL returned")


def patch_moderation(domain_name: str, asset_id: str, moderation_status: str, label: str) -> None:
    status, _, body = request(
        "PATCH",
        f"/media/moderate/{domain_name}",
        json_body={"asset_ids": [asset_id], "moderation_status": moderation_status},
    )
    if status != 200:
        failures.append(f"{label}: expected 200, got {status}: {body[:200]}")
        return
    data = parse_json(label, body)
    if data is None:
        return
    assets = data.get("assets")
    asset = find_asset(assets, asset_id) if isinstance(assets, list) else None
    if not asset or asset.get("moderation_status") != moderation_status:
        failures.append(f"{label}: moderation update did not return {moderation_status}: {body[:200]}")
        return
    log(f"OK {label}: moderation set to {moderation_status}")


def patch_moderation_path(domain_name: str, asset_id: str, moderation_status: str, label: str) -> None:
    status, _, body = request(
        "PATCH",
        f"/media/moderate/{domain_name}/{asset_id}",
        json_body={"moderation_status": moderation_status},
    )
    if status != 200:
        failures.append(f"{label}: expected 200, got {status}: {body[:200]}")
        return
    data = parse_json(label, body)
    if data is None:
        return
    assets = data.get("assets")
    asset = find_asset(assets, asset_id) if isinstance(assets, list) else None
    if not asset or asset.get("moderation_status") != moderation_status:
        failures.append(f"{label}: moderation update did not return {moderation_status}: {body[:200]}")
        return
    log(f"OK {label}: moderation path set to {moderation_status}")


def patch_media_metadata(domain_name: str, asset_id: str, title: str, label: str) -> None:
    status, _, body = request(
        "PATCH",
        f"/media/{domain_name}/{asset_id}",
        json_body={
            "title": title,
            "alt_text": "Updated runtime smoke alt text",
            "description": "Updated by smoke runtime media lifecycle",
            "tags": ["runtime-smoke", "media"],
            "metadata_json": {
                "credit": "SaaS portal smoke test",
                "license": "test-only",
                "caption": "Runtime smoke fixture",
            },
        },
    )
    if status != 200:
        failures.append(f"{label}: expected 200, got {status}: {body[:200]}")
        return
    data = parse_json(label, body)
    if data is None:
        return
    asset = data.get("asset")
    if not isinstance(asset, dict) or asset.get("title") != title:
        failures.append(f"{label}: metadata update did not return expected asset: {body[:200]}")
        return
    if asset.get("tags") != ["runtime-smoke", "media"]:
        failures.append(f"{label}: metadata update did not persist tags: {body[:200]}")
        return
    log("OK media metadata update")


def delete_smoke_asset(domain_name: str, asset_id: str) -> None:
    status, _, body = request("DELETE", f"/media/{domain_name}/{asset_id}")
    if status != 200:
        failures.append(f"cleanup media delete: expected 200, got {status}: {body[:200]}")
        return
    log("OK cleanup media delete")
    expect_status("GET", f"/media/{domain_name}/{asset_id}/presigned", {404}, "deleted media presigned hidden")


def media_lifecycle_smoke(
    me: dict,
    *,
    fixture_path: Path,
    media_kind: str,
    expected_mime_prefix: str,
) -> None:
    domain_name = first_domain_name(me)
    if not domain_name:
        log(f"Skipping {media_kind} lifecycle; set AB_SMOKE_DOMAIN or use a user with at least one domain.")
        return
    if not can_upload_to_domain(me):
        log(f"Skipping {media_kind} lifecycle; authenticated user is not a domain member/admin for the selected domain.")
        return
    if not can_manage_domain_media(me):
        log(f"Skipping {media_kind} lifecycle; use a domain admin or platform admin account so cleanup delete can run.")
        return
    if not fixture_path.is_file():
        failures.append(f"{media_kind} lifecycle: smoke file not found: {fixture_path}")
        return

    title = f"runtime smoke {media_kind} {int(time.time())}"
    body, content_type = multipart_form_data(
        {
            "domain_name": domain_name,
            "title": title,
            "alt_text": f"Runtime smoke test {media_kind}",
            "description": "Uploaded by backend/tests/smoke_runtime.py",
        },
        "file",
        fixture_path,
    )
    status, _, upload_body = request(
        "POST",
        "/media/upload",
        data=body,
        headers={"Content-Type": content_type},
    )
    if status != 200:
        failures.append(f"{media_kind} upload: expected 200, got {status}: {upload_body[:300]}")
        return

    upload_data = parse_json(f"{media_kind} upload", upload_body)
    if upload_data is None:
        return
    asset = upload_data.get("asset")
    if not isinstance(asset, dict) or not asset.get("asset_id"):
        failures.append(f"{media_kind} upload: missing asset payload: {upload_body[:300]}")
        return
    if not str(asset.get("mime", "")).startswith(expected_mime_prefix):
        failures.append(f"{media_kind} upload: expected MIME prefix {expected_mime_prefix}, got {asset.get('mime')}")
        return

    asset_id = asset["asset_id"]
    log(f"OK {media_kind} upload: {asset_id}")

    try:
        expect_media_status(domain_name, asset_id, "pending", f"uploaded {media_kind} pending")
        expect_presigned(f"/media/{domain_name}/{asset_id}/presigned", f"member {media_kind} presigned URL")
        patch_media_metadata(domain_name, asset_id, f"{title} updated", f"{media_kind} metadata update")

        if not me.get("is_platform_admin"):
            log(f"Skipping admin pending {media_kind} and moderation checks; authenticated user is not a platform admin.")
            expect_public_contains(domain_name, asset_id, False, f"pending {media_kind} hidden from public")
            return

        admin_assets = get_assets("/media", f"admin pending {media_kind}")
        if admin_assets is not None:
            admin_asset = find_asset(admin_assets, asset_id)
            if not admin_asset:
                failures.append(f"admin pending {media_kind}: uploaded asset {asset_id} not found in platform media list")
            elif admin_asset.get("moderation_status") != "pending" or not str(admin_asset.get("mime", "")).startswith(expected_mime_prefix):
                failures.append(f"admin pending {media_kind}: expected pending {media_kind}, got {admin_asset}")
            else:
                log(f"OK admin pending {media_kind}: uploaded pending {media_kind} visible")

        expect_presigned(
            f"/media/platform-admin/{domain_name}/{asset_id}/presigned",
            f"admin {media_kind} presigned URL",
        )

        patch_moderation(domain_name, asset_id, "rejected", f"{media_kind} moderation reject")
        expect_media_status(domain_name, asset_id, "rejected", f"rejected {media_kind} status")
        expect_public_contains(domain_name, asset_id, False, f"rejected {media_kind} hidden from public")

        patch_moderation_path(domain_name, asset_id, "approved", f"{media_kind} moderation approve path")
        expect_media_status(domain_name, asset_id, "approved", f"approved {media_kind} status")
        expect_public_contains(domain_name, asset_id, True, f"public {media_kind} view")
        expect_public_all_contains(asset_id, True, f"public {media_kind} all view")
        expect_presigned(f"/public/media/{domain_name}/{asset_id}/presigned", f"public {media_kind} presigned URL")
    finally:
        delete_smoke_asset(domain_name, asset_id)


def media_lifecycles_smoke(me: dict) -> None:
    media_lifecycle_smoke(
        me,
        fixture_path=SMOKE_MEDIA_FILE,
        media_kind="image",
        expected_mime_prefix="image/",
    )

    if SMOKE_VIDEO_FILE.is_file():
        media_lifecycle_smoke(
            me,
            fixture_path=SMOKE_VIDEO_FILE,
            media_kind="video",
            expected_mime_prefix="video/",
        )
    elif VIDEO_FILE_ENV:
        failures.append(f"video lifecycle: smoke file not found: {SMOKE_VIDEO_FILE}")
    else:
        log(f"Skipping video lifecycle; add {DEFAULT_VIDEO_FILE} or set AB_SMOKE_VIDEO_FILE.")


def main() -> int:
    log(f"Base URL: {BASE_URL}")

    expect_status("GET", "/auth/me", {401}, "unauthenticated auth/me")
    expect_status("GET", "/public/media", {200}, "public media")
    expect_status("GET", "/media", {401}, "unauthenticated platform media")

    for legacy_path in (
        "/data/list/s3/keys/smoke",
        "/events/remote/smoke",
        "/bots/list/smoke",
        "/share/bots/true",
        "/embed/smoke",
        "/api/qa",
    ):
        expect_not_active_json_api(legacy_path)

    if login():
        expect_status("GET", "/auth/me", {200}, "authenticated auth/me")
        expect_status("GET", "/media", {200, 403}, "authenticated platform media")
        expect_status("GET", "/setup/pending/user", {200, 403}, "setup CRUD surface")
        expect_status("GET", "/admin/domains/active", {200, 403}, "admin CRUD surface")
        status, _, body = request("GET", "/auth/me")
        if status == 200:
            me = parse_json("authenticated auth/me details", body)
            if me is not None:
                describe_smoke_user(me)
                media_lifecycles_smoke(me)
        else:
            failures.append(f"authenticated auth/me details: expected 200, got {status}: {body[:200]}")

    if failures:
        print("\nFAILURES:")
        for failure in failures:
            print(f"- {failure}")
        return 1

    log("Runtime smoke passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
