"""
Result Writer Utility
Handles safe writing of scan results to the results/ directory in JSON and TXT formats.
"""

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from datetime import datetime


# results/ lives at the project root (one level above backend/)
RESULTS_DIR = Path(__file__).resolve().parent.parent.parent / "results"


def _safe_filename(name: str) -> str:
    """Sanitise a string so it is safe to use inside a filename."""
    return re.sub(r"[^a-zA-Z0-9._-]", "_", name)


def ensure_results_dir() -> Path:
    """Create the results/ directory if it does not exist and return its path."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    return RESULTS_DIR


# ── Subdomain results ─────────────────────────────────────────────────────────


def save_subdomain_json(
    target: str,
    scan_id: str,
    started_at: str,
    finished_at: str,
    scan_settings: Dict[str, Any],
    scan_config_hash: str,
    results: List[Dict[str, Any]],
) -> Path:
    """
    Save full subdomain scan results as JSON.

    File: results/subdomains_<target>_<scan_id>.json
    """
    base = ensure_results_dir()
    filename = f"subdomains_{_safe_filename(target)}_{_safe_filename(scan_id)}.json"
    filepath = base / filename

    payload = {
        "target": target,
        "scan_id": scan_id,
        "started_at": started_at,
        "finished_at": finished_at,
        "scan_settings": scan_settings,
        "scan_config_hash": scan_config_hash,
        "results": results,
    }

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    return filepath


def save_subdomain_txt(
    target: str,
    scan_id: str,
    results: List[Dict[str, Any]],
) -> Path:
    """
    Save live subdomain results as TXT (one per line).

    Format: subdomain status scheme final_url
    File: results/subdomains_live_<target>_<scan_id>.txt
    """
    base = ensure_results_dir()
    filename = f"subdomains_live_{_safe_filename(target)}_{_safe_filename(scan_id)}.txt"
    filepath = base / filename

    with open(filepath, "w", encoding="utf-8") as f:
        for r in results:
            subdomain = r.get("subdomain", "")
            status = r.get("status", "")
            scheme = r.get("scheme", "")
            final_url = r.get("final_url", "")
            f.write(f"{subdomain} {status} {scheme} {final_url}\n")

    return filepath


# ── Endpoint results ──────────────────────────────────────────────────────────


def save_endpoint_json(
    target: str,
    scan_id: str,
    started_at: str,
    finished_at: str,
    subdomains_input_count: int,
    endpoints_total_tested: int,
    found_count: int,
    results: List[Dict[str, Any]],
) -> Path:
    """
    Save full endpoint discovery results as JSON.

    File: results/endpoints_<target>_<scan_id>.json
    """
    base = ensure_results_dir()
    filename = f"endpoints_{_safe_filename(target)}_{_safe_filename(scan_id)}.json"
    filepath = base / filename

    payload = {
        "target": target,
        "scan_id": scan_id,
        "started_at": started_at,
        "finished_at": finished_at,
        "subdomains_input_count": subdomains_input_count,
        "endpoints_total_tested": endpoints_total_tested,
        "found_count": found_count,
        "results": results,
    }

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    return filepath


def save_endpoint_txt(
    target: str,
    scan_id: str,
    results: List[Dict[str, Any]],
) -> Path:
    """
    Save live endpoint results as TXT (one per line).

    Format: url status content_type final_url
    File: results/endpoints_live_<target>_<scan_id>.txt
    """
    base = ensure_results_dir()
    filename = f"endpoints_live_{_safe_filename(target)}_{_safe_filename(scan_id)}.txt"
    filepath = base / filename

    with open(filepath, "w", encoding="utf-8") as f:
        for r in results:
            url = r.get("url", "")
            status = r.get("status", "")
            content_type = r.get("content_type", "")
            final_url = r.get("final_url", "")
            f.write(f"{url} {status} {content_type} {final_url}\n")

    return filepath


# ── Verification results ──────────────────────────────────────────────────────


def save_verification_json(
    target: str,
    scan_id: str,
    findings: List[Dict[str, Any]],
) -> Path:
    """
    Save verified findings as JSON.

    File: results/verified_<target>_<scan_id>.json
    """
    base = ensure_results_dir()
    filename = f"verified_{_safe_filename(target)}_{_safe_filename(scan_id)}.json"
    filepath = base / filename

    payload = {
        "scan_id": scan_id,
        "target": target,
        "findings": findings,
    }

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    return filepath


def save_verification_txt(
    target: str,
    scan_id: str,
    findings: List[Dict[str, Any]],
) -> Path:
    """
    Save verified findings as TXT (one per line).

    Format: endpoint status finding
    File: results/verified_<target>_<scan_id>.txt
    """
    base = ensure_results_dir()
    filename = f"verified_{_safe_filename(target)}_{_safe_filename(scan_id)}.txt"
    filepath = base / filename

    with open(filepath, "w", encoding="utf-8") as f:
        for r in findings:
            endpoint = r.get("endpoint", "")
            status = r.get("status", "")
            finding = r.get("finding", "")
            f.write(f"{endpoint} {status} {finding}\n")

    return filepath


def save_summary_json(
    scan_id: str,
    subdomain_scores: List[Dict[str, Any]],
) -> Path:
    """
    Save per-subdomain scoring summary as JSON.

    File: results/summary_<scan_id>.json
    """
    base = ensure_results_dir()
    filename = f"summary_{_safe_filename(scan_id)}.json"
    filepath = base / filename

    payload = {
        "scan_id": scan_id,
        "subdomain_scores": subdomain_scores,
    }

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    return filepath


# ── Scan meta ─────────────────────────────────────────────────────────────────


def save_scan_meta(
    scan_id: str,
    mode: str,
    size: Optional[str],
    target: Optional[str],
    endpoint_url: Optional[str],
    started_at: str,
    finished_at: str,
    extra: Optional[Dict[str, Any]] = None,
) -> Path:
    """
    Save a lightweight scan metadata JSON for every scan.

    File: results/scan_<scan_id>_meta.json
    """
    base = ensure_results_dir()
    filename = f"scan_{_safe_filename(scan_id)}_meta.json"
    filepath = base / filename

    payload: Dict[str, Any] = {
        "scan_id": scan_id,
        "mode": mode,
        "size": size,
        "target": target,
        "endpoint_url": endpoint_url,
        "started_at": started_at,
        "finished_at": finished_at,
    }
    if extra:
        payload.update(extra)

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    return filepath
