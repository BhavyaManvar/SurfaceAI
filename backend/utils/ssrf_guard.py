"""
SSRF Guard Utility
==================
Blocks scanning of localhost, loopback, RFC-1918, link-local, and other
private/reserved IP ranges to prevent Server-Side Request Forgery attacks.

Configuration
-------------
Set environment variable  ALLOW_PRIVATE_SCAN=1  to bypass SSRF checks.
Intended for local development / testing only — never use in production.
"""

import ipaddress
import os
import re
from urllib.parse import urlparse

# Allow bypassing SSRF checks in dev/test environments
_ALLOW_PRIVATE: bool = os.getenv("ALLOW_PRIVATE_SCAN", "").strip().lower() in (
    "1", "true", "yes", "on"
)

# Explicit hostname block-list
_BLOCKED_HOSTNAMES: frozenset = frozenset({
    "localhost",
    "localhost.localdomain",
    "ip6-localhost",
    "ip6-loopback",
})

# IP networks that must not be scanned
_BLOCKED_NETWORKS = [
    ipaddress.ip_network("127.0.0.0/8"),       # IPv4 loopback
    ipaddress.ip_network("::1/128"),            # IPv6 loopback
    ipaddress.ip_network("0.0.0.0/8"),          # "This" network (RFC 1122)
    ipaddress.ip_network("10.0.0.0/8"),         # RFC 1918 private
    ipaddress.ip_network("172.16.0.0/12"),      # RFC 1918 private
    ipaddress.ip_network("192.168.0.0/16"),     # RFC 1918 private
    ipaddress.ip_network("169.254.0.0/16"),     # IPv4 link-local (APIPA)
    ipaddress.ip_network("fe80::/10"),          # IPv6 link-local
    ipaddress.ip_network("fc00::/7"),           # IPv6 unique-local (ULA)
    ipaddress.ip_network("100.64.0.0/10"),      # Carrier-grade NAT (RFC 6598)
    ipaddress.ip_network("192.0.2.0/24"),       # TEST-NET-1 (RFC 5737)
    ipaddress.ip_network("198.51.100.0/24"),    # TEST-NET-2 (RFC 5737)
    ipaddress.ip_network("203.0.113.0/24"),     # TEST-NET-3 (RFC 5737)
    ipaddress.ip_network("240.0.0.0/4"),        # Reserved (RFC 1112)
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _is_blocked_ip(value: str) -> bool:
    """Return True when *value* parses as an IP in any blocked network."""
    try:
        addr = ipaddress.ip_address(value)
        return any(addr in net for net in _BLOCKED_NETWORKS)
    except ValueError:
        return False


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def check_domain(domain: str) -> None:
    """
    Raise ValueError if *domain* is a local / private host.

    Accepts bare hostnames or hostnames that look like IP addresses.
    Does NOT perform DNS resolution — literal IP checks only.
    """
    if _ALLOW_PRIVATE:
        return

    host = domain.lower().strip()

    # Strip bracketed IPv6 + optional port: [::1]:8080 -> ::1
    if host.startswith("["):
        host = host.strip("[]").split("]")[0]
    # Strip port from IPv4/hostname (host:port) — but NOT from bare IPv6
    elif ":" in host and host.count(":") == 1:
        host = host.rsplit(":", 1)[0]

    if host in _BLOCKED_HOSTNAMES:
        raise ValueError(
            f"Domain '{domain}' is not allowed — localhost/private addresses are blocked."
        )

    if _is_blocked_ip(host):
        raise ValueError(
            f"Domain '{domain}' is a private/reserved IP address and cannot be scanned."
        )


def check_url(url: str) -> None:
    """
    Raise ValueError if the URL's host is localhost or a private IP.

    Also validates that the URL has a recognised scheme (http / https).
    """
    if _ALLOW_PRIVATE:
        return

    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        raise ValueError(
            f"URL scheme '{parsed.scheme}' is not allowed. Use http or https."
        )

    host = parsed.hostname or ""
    if not host:
        raise ValueError("URL contains no valid host.")

    check_domain(host)


def normalize_endpoint_url(raw: str) -> str:
    """
    Normalise and validate a user-supplied endpoint URL.

    - Strips surrounding whitespace
    - Ensures the scheme is present (defaults to https)
    - Validates via check_url

    Returns the normalised URL string.
    """
    url = raw.strip()
    if not url:
        raise ValueError("Endpoint URL must not be empty.")

    # Prepend https if no scheme was given
    if not re.match(r"^https?://", url, re.IGNORECASE):
        url = "https://" + url

    check_url(url)
    return url
