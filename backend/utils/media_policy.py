from pathlib import Path
import mimetypes

import magic

from utils.settings import (
    MEDIA_ALLOWED_MIME,
    MEDIA_IMAGE_MAX_BYTES,
    MEDIA_MIME_BY_EXTENSION,
    MEDIA_VIDEO_MAX_BYTES,
)


class MediaPolicyError(ValueError):
    pass


def normalize_media_mime(mime: str | None) -> str:
    value = (mime or "").split(";", 1)[0].strip().lower()
    if value == "image/jpg":
        return "image/jpeg"
    return value


def media_mime_from_extension(filename: str) -> str | None:
    suffix = Path(filename or "").suffix.lower()
    return MEDIA_MIME_BY_EXTENSION.get(suffix)


def sniff_media_mime(path: Path) -> str:
    raw = magic.from_file(str(path), mime=True) or ""
    mime = normalize_media_mime(raw)
    if mime in ("application/octet-stream", ""):
        guessed, _ = mimetypes.guess_type(path.name)
        mime = normalize_media_mime(guessed)
    return mime


def media_max_bytes_for_mime(mime: str) -> int:
    normalized = normalize_media_mime(mime)
    if normalized == "video/mp4":
        return MEDIA_VIDEO_MAX_BYTES
    return MEDIA_IMAGE_MAX_BYTES


def validate_media_file_policy(
    path: Path,
    *,
    filename: str | None = None,
    size_bytes: int | None = None,
) -> str:
    name = filename or path.name
    extension_mime = media_mime_from_extension(name)
    if extension_mime is None:
        allowed = ", ".join(sorted(MEDIA_MIME_BY_EXTENSION))
        raise MediaPolicyError(f"Unsupported media extension. Allowed: {allowed}")

    sniffed_mime = sniff_media_mime(path)
    if sniffed_mime not in MEDIA_ALLOWED_MIME:
        raise MediaPolicyError(f"Unsupported media MIME: {sniffed_mime}")

    if sniffed_mime != extension_mime:
        raise MediaPolicyError(
            f"Media extension/MIME mismatch: extension={extension_mime}, detected={sniffed_mime}"
        )

    actual_size = path.stat().st_size if size_bytes is None else size_bytes
    max_bytes = media_max_bytes_for_mime(sniffed_mime)
    if actual_size > max_bytes:
        raise MediaPolicyError(f"Media file too large: {actual_size} bytes exceeds {max_bytes}")

    return sniffed_mime
