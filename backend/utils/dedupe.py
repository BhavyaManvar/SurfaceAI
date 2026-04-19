"""
Deduplication Utility
Provides stable deduplication keys for subdomain and endpoint findings.
"""

from typing import Optional
from urllib.parse import urlparse


def subdomain_dedup_key(
    subdomain: str,
    status: Optional[int],
    final_url: Optional[str],
) -> str:
    """Generate a stable dedup key for subdomain results."""
    return f"{subdomain}|{status or 0}|{final_url or ''}"


def normalize_url(url: str) -> str:
    """
    Normalize a URL to a canonical form for deduplication.

    Strips trailing slashes from the path, drops query string and fragment.
    Returns scheme://host/path form.
    """
    try:
        parsed = urlparse(url)
        path = parsed.path.rstrip("/") or "/"
        return f"{parsed.scheme}://{parsed.netloc}{path}"
    except Exception:
        return url


def endpoint_dedup_key(url: str) -> str:
    """
    Generate a stable dedup key for a fully-probed endpoint URL.

    Uses the normalized full URL as the key so that no two distinct
    URLs can ever collide regardless of base_url / prefix_path combinations.
    """
    return normalize_url(url)
