from pathlib import Path
from typing import Optional, Any

from pydantic import BaseModel
from utils.settings import BASE_MEDIA_PATH, BASE_STAGING_PATH


class ApiError(BaseModel):
    code: str
    message: str

class ApiResponse(BaseModel):
    ok: bool
    data: Optional[Any] = None
    error: Optional[ApiError] = None


class StagingPaths(BaseModel):
    base: Path
    domain: Path
    raw: Path
    sidecar: Path
    processed: Path
    dl: Path
    prompts: Path
    prompt_file: Path


class MediaPaths(BaseModel):
    base: Path
    domains: Path
    domain: Path
    assets: Path
    asset: Optional[Path] = None


class MediaStagingPaths(BaseModel):
    base: Path
    domains: Path
    domain: Path
    uploads: Path
    asset: Optional[Path] = None


def get_media_paths(domain_id: int, asset_id: str | None = None) -> MediaPaths:
    base_path = Path(BASE_MEDIA_PATH)
    domains_path = base_path / "domains"
    domain_path = domains_path / str(domain_id)
    assets_path = domain_path / "assets"
    return MediaPaths(
        base=base_path,
        domains=domains_path,
        domain=domain_path,
        assets=assets_path,
        asset=assets_path / asset_id if asset_id else None,
    )


def get_media_asset_key(domain_id: int, asset_id: str, filename: str) -> Path:
    media_paths = get_media_paths(domain_id, asset_id)
    return media_paths.asset / filename


def get_media_stage_paths(domain_id: int, asset_id: str | None = None) -> MediaStagingPaths:
    base_path = Path(BASE_STAGING_PATH) / "media"
    domains_path = base_path / "domains"
    domain_path = domains_path / str(domain_id)
    uploads_path = domain_path / "uploads"
    return MediaStagingPaths(
        base=base_path,
        domains=domains_path,
        domain=domain_path,
        uploads=uploads_path,
        asset=uploads_path / asset_id if asset_id else None,
    )


def get_stage_paths(domain_name: str) -> StagingPaths:
    base_path = Path(BASE_STAGING_PATH)
    domain_path = base_path / domain_name
    return StagingPaths(
        base=base_path,
        domain=domain_path,
        raw=domain_path / "raw",
        processed=domain_path / "processed",
        sidecar=domain_path / "sidecar",
        # json_file=domain_path / f"{domain_name}.json",
        dl=domain_path / "dl",
        prompts=domain_path / "prompts",
        prompt_file=domain_path / "prompts" / "system.txt",
    )
