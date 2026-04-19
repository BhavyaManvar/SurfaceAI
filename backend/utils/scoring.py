"""
Scoring Engine
==============
Deterministic per-subdomain security scoring (0–100) based on verified
findings produced by the VerificationScanner.

Score methodology
-----------------
Each *unique* rule_id that fired against a subdomain contributes its
severity weight to that subdomain's raw score.  The raw score is then
capped at 100.

Severity weights
----------------
  High   (25 / finding)  — keyword match: exposed, repository, backup,
                           .env, database, dump, secrets, git
  Medium (15 / finding)  — keyword match: admin, debug, swagger,
                           openapi, api spec, panel
  Low    ( 8 / finding)  — keyword match: directory listing, robots,
                           sitemap, information disclosure

Default weight (10) is applied when no keyword matches.
"""

from __future__ import annotations

from typing import Any, Dict, List


# ---------------------------------------------------------------------------
# Severity keyword sets (lowercase, substring-matched against finding text)
# ---------------------------------------------------------------------------

_HIGH = frozenset({
    "exposed", "repository", "backup", ".env", "database",
    "dump", "secrets", "git", "credential", "token", "password",
})

_MEDIUM = frozenset({
    "admin", "debug", "swagger", "openapi", "api spec",
    "panel", "console", "management",
})

_LOW = frozenset({
    "directory listing", "robots", "sitemap",
    "information disclosure", "banner",
})


def severity_weight(finding: str) -> int:
    """Return the numeric severity weight for a finding string."""
    lower = finding.lower()
    for kw in _HIGH:
        if kw in lower:
            return 25
    for kw in _MEDIUM:
        if kw in lower:
            return 15
    for kw in _LOW:
        if kw in lower:
            return 8
    return 10


# ---------------------------------------------------------------------------
# Per-subdomain score computation
# ---------------------------------------------------------------------------

def compute_subdomain_score(findings: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Compute a security score (0–100) for a single subdomain.

    Parameters
    ----------
    findings : List of verified finding dicts, each with at least:
               ``{"endpoint": ..., "status": 200, "finding": ..., "rule_id": ...}``

    Returns
    -------
    dict with keys:
        score                  int 0-100
        verified_findings      int total count
        unique_rules           int unique rule_ids that fired
        top_findings           List[{finding, rule_id, weight}] top-5 by weight
    """
    seen_rules: set[str] = set()
    weighted: List[Dict[str, Any]] = []
    raw_score = 0

    for f in findings:
        rule_id = f.get("rule_id", "?")
        if rule_id in seen_rules:
            continue
        seen_rules.add(rule_id)

        weight = severity_weight(f.get("finding", ""))
        raw_score += weight
        weighted.append({
            "finding": f.get("finding", ""),
            "rule_id": rule_id,
            "weight": weight,
        })

    weighted.sort(key=lambda x: x["weight"], reverse=True)

    return {
        "score": min(100, raw_score),
        "verified_findings": len(findings),
        "unique_rules": len(seen_rules),
        "top_findings": weighted[:5],
    }


# ---------------------------------------------------------------------------
# Build full summary from per-subdomain finding maps
# ---------------------------------------------------------------------------

def build_summary(
    subdomain_findings: Dict[str, List[Dict[str, Any]]],
) -> List[Dict[str, Any]]:
    """
    Build the sorted scoring summary list.

    Parameters
    ----------
    subdomain_findings : mapping of subdomain -> list of finding dicts

    Returns
    -------
    List of score records sorted by score descending, then subdomain ascending.
    """
    rows: List[Dict[str, Any]] = []
    for subdomain, findings in subdomain_findings.items():
        if not findings:
            continue
        s = compute_subdomain_score(findings)
        rows.append({
            "subdomain": subdomain,
            **s,
        })

    rows.sort(key=lambda r: (-r["score"], r["subdomain"]))
    return rows
