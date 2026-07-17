import html
from urllib.parse import quote

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from dao.domains_db import get_domain_by_name
from utils.settings import BRAND_NAME, FB_UA_MARKERS


def is_preview_crawler(user_agent: str) -> bool:
    ua = (user_agent or "").lower()
    preview_markers = (
        *FB_UA_MARKERS,
        "meta-externalagent",
        "meta-externalfetcher",
        "discordbot",
    )
    return any(marker in ua for marker in preview_markers)


def get_domain_share_tags(domain_name: str, db: Session, *, base_url: str) -> str:
    domain = get_domain_by_name(db, domain_name)
    if not domain:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Domain not found")

    encoded_domain_name = quote(domain.name, safe="")
    share_url = f"{base_url}/m/{encoded_domain_name}"
    title_name = domain.fullname or domain.name
    title = f"{title_name} - {BRAND_NAME}"
    description = domain.description or f"View {title_name} on {BRAND_NAME}."
    image_url = f"{base_url}/public/domain/{encoded_domain_name}/preview-image"

    escaped_title = html.escape(title, quote=True)
    escaped_description = html.escape(description, quote=True)
    escaped_image_url = html.escape(image_url, quote=True)
    escaped_share_url = html.escape(share_url, quote=True)
    escaped_brand_name = html.escape(BRAND_NAME, quote=True)

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{escaped_title}</title>
  <link rel="canonical" href="{escaped_share_url}" />
  <meta name="description" content="{escaped_description}" />
  <meta property="og:type" content="website" />
  <meta property="og:site_name" content="{escaped_brand_name}" />
  <meta property="og:title" content="{escaped_title}" />
  <meta property="og:description" content="{escaped_description}" />
  <meta property="og:url" content="{escaped_share_url}" />
  <meta property="og:image" content="{escaped_image_url}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{escaped_title}" />
  <meta name="twitter:description" content="{escaped_description}" />
  <meta name="twitter:image" content="{escaped_image_url}" />
</head>
<body>
  <p>View this page at <a href="{escaped_share_url}">{escaped_share_url}</a>.</p>
</body>
</html>"""
