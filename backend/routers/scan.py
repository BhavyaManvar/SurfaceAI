"""
Scan Router
===========
API endpoints for:
  - POST /scan/start         Start a scan (all / subdomain / endpoint modes)
  - GET  /scan/stream/{id}   SSE stream of live findings
  - GET  /scan/progress/{id} Poll-based progress
  - GET  /scan/results/{id}  Final structured results
  - POST /scan/{id}/cancel   Cancel a running scan
  - DELETE /scan/{id}        Remove from tracking
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, validator
import uuid
import json
import asyncio
import hashlib
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime
from urllib.parse import urlparse

from services.subdomain_scanner import SubdomainScanner, ScanSettings, create_scanner
from services.endpoint_scanner import EndpointScanner, parse_endpoint_url
from services.verification_scanner import VerificationScanner
from utils.progress_manager import progress_manager
from utils.ssrf_guard import check_domain, check_url, normalize_endpoint_url
from utils.scoring import build_summary
from utils.result_writer import (
    save_subdomain_json,
    save_subdomain_txt,
    save_endpoint_json,
    save_endpoint_txt,
    save_scan_meta,
    save_verification_json,
    save_verification_txt,
    save_summary_json,
)


router = APIRouter(prefix="/scan", tags=["scan"])

#  SSE queues 
_sse_queues: Dict[str, asyncio.Queue] = {}

#  Per-scan scoring summaries (subdomain->score records) 
_scan_summaries: Dict[str, List[Dict[str, Any]]] = {}


def _get_or_create_queue(scan_id: str) -> asyncio.Queue:
    if scan_id not in _sse_queues:
        _sse_queues[scan_id] = asyncio.Queue()
    return _sse_queues[scan_id]


def _remove_queue(scan_id: str):
    _sse_queues.pop(scan_id, None)


#  Request / Response Models 

VALID_MODES = frozenset({"all", "subdomain", "endpoint"})
VALID_SIZES = frozenset({"small", "medium", "large"})


class ScanRequest(BaseModel):
    """
    Unified scan request.

    mode == "all"       => target + size required; runs subdomain scan THEN endpoint scan
    mode == "subdomain" => target + size required; runs subdomain scan only
    mode == "endpoint"  => endpoint_url required; runs endpoint scan only on that URL
    """
    target: Optional[str] = Field(None, description="Domain for all/subdomain scans", max_length=253)
    mode: str = Field("all", description="Scan mode: all | subdomain | endpoint")
    size: Optional[str] = Field("small", description="Wordlist size: small | medium | large")
    endpoint_url: Optional[str] = Field(None, description="Full URL for endpoint mode")
    consistency_mode: bool = Field(True, description="Fixed concurrency/timeouts for reproducible results")
    max_concurrency: Optional[int] = Field(None, ge=10, le=100)
    connect_timeout: Optional[float] = Field(None, ge=1.0, le=10.0)
    read_timeout: Optional[float] = Field(None, ge=1.0, le=15.0)
    max_retries: Optional[int] = Field(None, ge=1, le=5)

    @validator("mode")
    def validate_mode(cls, v):
        v = v.lower().strip()
        if v not in VALID_MODES:
            raise ValueError(f"mode must be one of: {', '.join(sorted(VALID_MODES))}")
        return v

    @validator("size")
    def validate_size(cls, v):
        if v is None:
            return "small"
        v = v.lower().strip()
        if v not in VALID_SIZES:
            raise ValueError(f"size must be one of: {', '.join(sorted(VALID_SIZES))}")
        return v

    @validator("target")
    def validate_target(cls, v):
        if v is None:
            return v
        v = v.strip().lower()
        # Strip protocol if accidentally supplied
        for pfx in ("https://", "http://"):
            if v.startswith(pfx):
                v = v[len(pfx):]
        v = v.split("/")[0].split(":")[0]
        if len(v) < 3:
            raise ValueError("target domain must be at least 3 characters")
        return v

    @validator("endpoint_url")
    def validate_endpoint_url(cls, v):
        if v is None:
            return v
        return v.strip()


class ScanStartResponse(BaseModel):
    scan_id: str
    mode: str
    size: Optional[str] = None
    target: Optional[str] = None
    endpoint_url: Optional[str] = None
    stream_url: str
    progress_url: str
    results_url: str


class SubdomainResultModel(BaseModel):
    subdomain: str
    status: Optional[int] = None
    scheme: str
    final_url: Optional[str] = None
    redirect_chain: List[str] = []
    resolved_ips: List[str] = []
    confidence: str
    notes: str = ""


class ProgressResponse(BaseModel):
    scan_id: str
    target: str
    mode: str
    total_tested: int
    completed_tasks: int
    live_found: int
    redirects_found: int
    resolved: int
    progress: float
    status: str
    elapsed_time: float
    error_message: Optional[str] = None
    scan_config_hash: Optional[str] = None


class ScanResultResponse(BaseModel):
    target: str
    scan_id: str
    mode: str
    size: Optional[str] = None
    scan_settings: Dict[str, Any] = {}
    scan_config_hash: str = ""
    total_tested: int
    resolved: int = 0
    live_found: int
    redirects_found: int = 0
    progress: float
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    duration_ms: float = 0.0
    elapsed_time: float = 0.0
    results: List[SubdomainResultModel]


#  Utility 

def _build_settings(request: ScanRequest) -> ScanSettings:
    kwargs: Dict[str, Any] = {"consistency_mode": request.consistency_mode}
    if request.max_concurrency is not None:
        kwargs["base_concurrency"] = request.max_concurrency
        kwargs["max_concurrency"] = request.max_concurrency
    if request.connect_timeout is not None:
        kwargs["connect_timeout"] = request.connect_timeout
    if request.read_timeout is not None:
        kwargs["read_timeout"] = request.read_timeout
    if request.max_retries is not None:
        kwargs["max_retries"] = request.max_retries
    return ScanSettings(**kwargs)


#  Background orchestration 


async def perform_all_scan(
    scan_id: str,
    domain: str,
    wordlist_path: str,
    settings: ScanSettings,
    size: str,
):
    """
    Full pipeline: subdomain enumeration -> endpoint discovery on 200-status subdomains.
    Streams events via SSE queue.
    """
    queue = _get_or_create_queue(scan_id)

    try:
        scan_progress = progress_manager.get_progress(scan_id)
        if not scan_progress:
            return

        progress_manager.set_status(scan_id, "running")

        #  Phase 1: Subdomain scan 
        scanner = SubdomainScanner(
            wordlist_path=wordlist_path,
            scan_id=scan_id,
            settings=settings,
        )

        def update_progress(completed: int, live_found: bool):
            progress_manager.update_progress(scan_id, completed, 1 if live_found else 0)

        results = await scanner.scan(domain, progress_callback=update_progress)

        scan_progress = progress_manager.get_progress(scan_id)
        if scan_progress:
            scan_progress.results = results.get("results", [])
            scan_progress.full_results = results
            scan_progress.resolved = results.get("resolved", 0)
            scan_progress.redirects_found = results.get("redirects_found", 0)

        # Save subdomain results
        try:
            save_subdomain_json(
                target=domain, scan_id=scan_id,
                started_at=results.get("started_at", ""),
                finished_at=results.get("finished_at", ""),
                scan_settings=results.get("scan_settings", {}),
                scan_config_hash=results.get("scan_config_hash", ""),
                results=results.get("results", []),
            )
            live_sub = [r for r in results.get("results", []) if r.get("status") is not None]
            save_subdomain_txt(target=domain, scan_id=scan_id, results=live_sub)
        except Exception as e:
            print(f"[WARN] Failed to save subdomain results: {e}")

        await queue.put({
            "type": "subdomain_scan_complete",
            "live_found": results.get("live_found", 0),
            "redirects_found": results.get("redirects_found", 0),
            "total_tested": results.get("total_tested", 0),
            "target": domain, "scan_id": scan_id,
            "resolved": results.get("resolved", 0),
            "results": results.get("results", []),
            "scan_settings": results.get("scan_settings", {}),
            "scan_config_hash": results.get("scan_config_hash", ""),
            "started_at": results.get("started_at"),
            "finished_at": results.get("finished_at"),
            "duration_ms": results.get("duration_ms", 0),
        })

        #  Phase 2: Endpoint discovery + Verification (fan-out per subdomain) 

        eligible: List[Dict[str, Any]] = [
            r for r in results.get("results", [])
            if r.get("status") == 200 and r.get("subdomain")
        ]

        if not eligible:
            await queue.put({"type": "endpoint_scan_complete", "found": 0, "tested": 0, "total": 0})
        else:
            await queue.put({
                "type": "endpoint_scan_starting",
                "subdomains_count": len(eligible),
            })

            # Max 5 concurrent subdomain endpoint scans (each uses concurrency=15 internally)
            sub_semaphore = asyncio.Semaphore(5)
            # Accumulate findings keyed by subdomain hostname
            subdomain_findings: Dict[str, List[Dict[str, Any]]] = {}
            all_findings: List[Dict[str, Any]] = []

            async def _scan_subdomain(sub_record: Dict[str, Any]) -> None:
                scheme = sub_record.get("scheme", "https")
                subdomain_host = sub_record.get("subdomain", "")
                base_url = f"{scheme}://{subdomain_host}"

                async with sub_semaphore:
                    verifier = VerificationScanner(subdomain=subdomain_host)
                    ep_scanner = EndpointScanner(
                        scan_id=scan_id,
                        target=domain,
                        base_urls=[base_url],
                        queue=queue,
                        size=size,
                        prefix_path="",
                        concurrency=15,
                        verifier=verifier,
                        subdomain=subdomain_host,
                    )
                    ep_results = await ep_scanner.scan()

                    # Save per-subdomain endpoint results
                    try:
                        safe_sub = subdomain_host.replace(":", "_")
                        save_endpoint_json(
                            target=safe_sub, scan_id=scan_id,
                            started_at=ep_results.get("started_at", ""),
                            finished_at=ep_results.get("finished_at", ""),
                            subdomains_input_count=1,
                            endpoints_total_tested=ep_results.get("endpoints_total_tested", 0),
                            found_count=ep_results.get("found_count", 0),
                            results=ep_results.get("results", []),
                        )
                    except Exception as exc:
                        print(f"[WARN] Failed to save endpoint results for {subdomain_host}: {exc}")

                subdomain_findings[subdomain_host] = verifier.findings
                all_findings.extend(verifier.findings)

            await asyncio.gather(*[_scan_subdomain(r) for r in eligible])

            # Save combined verification results
            if all_findings:
                try:
                    save_verification_json(target=domain, scan_id=scan_id, findings=all_findings)
                    save_verification_txt(target=domain, scan_id=scan_id, findings=all_findings)
                except Exception as e:
                    print(f"[WARN] Failed to save verification results: {e}")

            # Compute per-subdomain scores and emit SSE events
            summary_rows = build_summary(subdomain_findings)
            for row in summary_rows:
                await queue.put({
                    "type": "subdomain_score",
                    "subdomain": row["subdomain"],
                    "score": row["score"],
                    "verified_findings": row["verified_findings"],
                    "unique_rules": row["unique_rules"],
                    "top_findings": row["top_findings"],
                })

            # Persist summary
            _scan_summaries[scan_id] = summary_rows
            try:
                save_summary_json(scan_id=scan_id, subdomain_scores=summary_rows)
            except Exception as e:
                print(f"[WARN] Failed to save summary: {e}")

        progress_manager.set_status(scan_id, "completed")
        await queue.put({"type": "scan_complete"})

    except Exception as e:
        progress_manager.set_status(scan_id, "failed", error_message=str(e))
        await queue.put({"type": "scan_error", "error": str(e)})
        import traceback; traceback.print_exc()


async def perform_subdomain_scan(
    scan_id: str,
    domain: str,
    wordlist_path: str,
    settings: ScanSettings,
):
    """Subdomain-only scan. No endpoint discovery phase."""
    queue = _get_or_create_queue(scan_id)

    try:
        scan_progress = progress_manager.get_progress(scan_id)
        if not scan_progress:
            return

        progress_manager.set_status(scan_id, "running")

        scanner = SubdomainScanner(
            wordlist_path=wordlist_path,
            scan_id=scan_id,
            settings=settings,
        )

        def update_progress(completed: int, live_found: bool):
            progress_manager.update_progress(scan_id, completed, 1 if live_found else 0)

        results = await scanner.scan(domain, progress_callback=update_progress)

        scan_progress = progress_manager.get_progress(scan_id)
        if scan_progress:
            scan_progress.results = results.get("results", [])
            scan_progress.full_results = results
            scan_progress.resolved = results.get("resolved", 0)
            scan_progress.redirects_found = results.get("redirects_found", 0)

        try:
            save_subdomain_json(
                target=domain, scan_id=scan_id,
                started_at=results.get("started_at", ""),
                finished_at=results.get("finished_at", ""),
                scan_settings=results.get("scan_settings", {}),
                scan_config_hash=results.get("scan_config_hash", ""),
                results=results.get("results", []),
            )
            live_sub = [r for r in results.get("results", []) if r.get("status") is not None]
            save_subdomain_txt(target=domain, scan_id=scan_id, results=live_sub)
        except Exception as e:
            print(f"[WARN] Failed to save subdomain results: {e}")

        await queue.put({
            "type": "subdomain_scan_complete",
            "live_found": results.get("live_found", 0),
            "redirects_found": results.get("redirects_found", 0),
            "total_tested": results.get("total_tested", 0),
            "target": domain, "scan_id": scan_id,
            "resolved": results.get("resolved", 0),
            "results": results.get("results", []),
            "scan_settings": results.get("scan_settings", {}),
            "scan_config_hash": results.get("scan_config_hash", ""),
            "started_at": results.get("started_at"),
            "finished_at": results.get("finished_at"),
            "duration_ms": results.get("duration_ms", 0),
        })

        progress_manager.set_status(scan_id, "completed")
        await queue.put({"type": "scan_complete"})

    except Exception as e:
        progress_manager.set_status(scan_id, "failed", error_message=str(e))
        await queue.put({"type": "scan_error", "error": str(e)})
        import traceback; traceback.print_exc()


async def perform_endpoint_scan(
    scan_id: str,
    endpoint_url: str,
    size: str,
):
    """
    Endpoint-only scan.

    Parses the user-supplied URL into (base_origin, prefix_path) and runs
    endpoint discovery from that prefix.
    """
    queue = _get_or_create_queue(scan_id)

    try:
        progress_manager.set_status(scan_id, "running")

        base_origin, prefix_path = parse_endpoint_url(endpoint_url)
        host = urlparse(base_origin).netloc  # e.g. xyz.com or xyz.com:8080

        await queue.put({
            "type": "endpoint_scan_starting",
            "subdomains_count": 1,
            "base_origin": base_origin,
            "prefix_path": prefix_path,
        })

        verifier = VerificationScanner()
        ep_scanner = EndpointScanner(
            scan_id=scan_id,
            target=host,
            base_urls=[base_origin],
            queue=queue,
            size=size,
            prefix_path=prefix_path,
            concurrency=50,
            verifier=verifier,
        )
        ep_results = await ep_scanner.scan()

        # Save results using host as identifier
        try:
            safe_host = host.replace(":", "_")
            save_endpoint_json(
                target=safe_host, scan_id=scan_id,
                started_at=ep_results.get("started_at", ""),
                finished_at=ep_results.get("finished_at", ""),
                subdomains_input_count=1,
                endpoints_total_tested=ep_results.get("endpoints_total_tested", 0),
                found_count=ep_results.get("found_count", 0),
                results=ep_results.get("results", []),
            )
            save_endpoint_txt(
                target=safe_host, scan_id=scan_id,
                results=ep_results.get("results", []),
            )
        except Exception as e:
            print(f"[WARN] Failed to save endpoint-only results: {e}")

        if verifier.findings:
            try:
                save_verification_json(target=safe_host, scan_id=scan_id, findings=verifier.findings)
                save_verification_txt(target=safe_host, scan_id=scan_id, findings=verifier.findings)
            except Exception as e:
                print(f"[WARN] Failed to save verification results: {e}")

        # Compute per-host score and emit SSE event
        summary_rows = build_summary({safe_host: verifier.findings})
        for row in summary_rows:
            await queue.put({
                "type": "subdomain_score",
                "subdomain": row["subdomain"],
                "score": row["score"],
                "verified_findings": row["verified_findings"],
                "unique_rules": row["unique_rules"],
                "top_findings": row["top_findings"],
            })
        _scan_summaries[scan_id] = summary_rows
        try:
            save_summary_json(scan_id=scan_id, subdomain_scores=summary_rows)
        except Exception as e:
            print(f"[WARN] Failed to save summary: {e}")

        # Update progress manager
        sp = progress_manager.get_progress(scan_id)
        if sp:
            sp.live_found = ep_results.get("found_count", 0)
            sp.completed_tasks = ep_results.get("endpoints_total_tested", 0)

        progress_manager.set_status(scan_id, "completed")
        await queue.put({"type": "scan_complete"})

    except Exception as e:
        progress_manager.set_status(scan_id, "failed", error_message=str(e))
        await queue.put({"type": "scan_error", "error": str(e)})
        import traceback; traceback.print_exc()


#  /scan/summary/{scan_id} 


@router.get("/summary/{scan_id}")
async def get_scan_summary(scan_id: str):
    """Return per-subdomain scoring summary for a completed/running scan."""
    if scan_id not in _scan_summaries:
        raise HTTPException(status_code=404, detail="Summary not found for this scan_id")
    return {
        "scan_id": scan_id,
        "subdomain_scores": _scan_summaries[scan_id],
    }


#  /scan/start 


@router.post("/start", response_model=ScanStartResponse)
async def start_scan(request: ScanRequest, background_tasks: BackgroundTasks):
    """
    Start a new scan.

    Examples
    --------
    All scan:
        {"target": "example.com", "mode": "all", "size": "small"}

    Subdomain only:
        {"target": "example.com", "mode": "subdomain", "size": "medium"}

    Endpoint only:
        {"mode": "endpoint", "endpoint_url": "https://xyz.com/api/v1/", "size": "small"}
    """
    try:
        scan_id = str(uuid.uuid4())
        mode = request.mode
        size = request.size or "small"

        #  Validate per-mode 
        if mode in ("all", "subdomain"):
            if not request.target:
                raise HTTPException(
                    status_code=422,
                    detail="'target' is required for 'all' and 'subdomain' modes."
                )
            domain = request.target
            try:
                check_domain(domain)
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))

            wordlist_path = (
                Path(__file__).parent.parent / "wordlists" / "subdomains-top1million-20000.txt"
            )
            if not wordlist_path.exists():
                raise HTTPException(status_code=500, detail="Subdomain wordlist not found.")

            with open(wordlist_path, "r", encoding="utf-8", errors="ignore") as f:
                total_tasks = sum(1 for line in f if line.strip())

            settings = _build_settings(request)

            with open(wordlist_path, "r", encoding="utf-8", errors="ignore") as f:
                wl_checksum = hashlib.md5(f.read().encode()).hexdigest()[:8]
            config_hash = settings.get_hash(wl_checksum)

            progress = progress_manager.create_scan(scan_id, domain, total_tasks)
            progress.scan_config_hash = config_hash
            progress.scan_settings = settings.to_dict()
            progress.resolved = 0
            progress.redirects_found = 0
            progress.full_results = None
            progress.mode = mode

            _get_or_create_queue(scan_id)

            if mode == "all":
                background_tasks.add_task(
                    perform_all_scan, scan_id, domain, str(wordlist_path), settings, size
                )
            else:
                background_tasks.add_task(
                    perform_subdomain_scan, scan_id, domain, str(wordlist_path), settings
                )

            return ScanStartResponse(
                scan_id=scan_id,
                mode=mode,
                size=size,
                target=domain,
                stream_url=f"/api/scan/stream/{scan_id}",
                progress_url=f"/api/scan/progress/{scan_id}",
                results_url=f"/api/scan/results/{scan_id}",
            )

        elif mode == "endpoint":
            if not request.endpoint_url:
                raise HTTPException(
                    status_code=422,
                    detail="'endpoint_url' is required for 'endpoint' mode."
                )

            try:
                normalised_url = normalize_endpoint_url(request.endpoint_url)
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))

            host = urlparse(normalised_url).netloc or "unknown"

            # Create progress entry (total unknown until scan starts; use 0)
            progress = progress_manager.create_scan(scan_id, host, 0)
            progress.mode = mode
            progress.size = size

            _get_or_create_queue(scan_id)
            background_tasks.add_task(perform_endpoint_scan, scan_id, normalised_url, size)

            return ScanStartResponse(
                scan_id=scan_id,
                mode=mode,
                size=size,
                target=host,
                endpoint_url=normalised_url,
                stream_url=f"/api/scan/stream/{scan_id}",
                progress_url=f"/api/scan/progress/{scan_id}",
                results_url=f"/api/scan/results/{scan_id}",
            )

        else:
            raise HTTPException(status_code=422, detail=f"Unknown mode '{mode}'.")

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start scan: {e}")


#  SSE stream 


@router.get("/stream/{scan_id}")
async def stream_scan(scan_id: str):
    """Server-Sent Events stream for a running scan."""
    queue = _get_or_create_queue(scan_id)

    async def event_generator():
        try:
            while True:
                try:
                    msg = await asyncio.wait_for(queue.get(), timeout=30.0)
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
                    continue

                yield f"data: {json.dumps(msg)}\n\n"

                if msg.get("type") in ("scan_complete", "scan_error"):
                    break
        finally:
            _remove_queue(scan_id)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


#  Progress 


@router.get("/progress/{scan_id}", response_model=ProgressResponse)
async def get_scan_progress(scan_id: str):
    scan = progress_manager.get_progress(scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    return ProgressResponse(
        scan_id=scan.scan_id,
        target=scan.target,
        mode=getattr(scan, "mode", "all"),
        total_tested=scan.total_tasks,
        completed_tasks=scan.completed_tasks,
        live_found=scan.live_found,
        redirects_found=getattr(scan, "redirects_found", 0),
        resolved=getattr(scan, "resolved", 0),
        progress=scan.progress_percentage,
        status=scan.status,
        elapsed_time=scan.elapsed_time,
        error_message=scan.error_message,
        scan_config_hash=getattr(scan, "scan_config_hash", None),
    )


#  Results 


@router.get("/results/{scan_id}", response_model=ScanResultResponse)
async def get_scan_results(scan_id: str):
    scan = progress_manager.get_progress(scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    if scan.status != "completed":
        raise HTTPException(status_code=400, detail=f"Scan not completed. Status: {scan.status}")

    mode = getattr(scan, "mode", "all")
    size = getattr(scan, "size", None)
    full_results = getattr(scan, "full_results", None)

    if full_results:
        duration = full_results.get("duration_ms", scan.elapsed_time * 1000)
        return ScanResultResponse(
            target=full_results.get("target", scan.target),
            scan_id=full_results.get("scan_id", scan.scan_id),
            mode=mode, size=size,
            scan_settings=full_results.get("scan_settings", {}),
            scan_config_hash=full_results.get("scan_config_hash", ""),
            total_tested=full_results.get("total_tested", scan.total_tasks),
            resolved=full_results.get("resolved", 0),
            live_found=full_results.get("live_found", scan.live_found),
            redirects_found=full_results.get("redirects_found", 0),
            progress=100.0,
            started_at=full_results.get("started_at"),
            finished_at=full_results.get("finished_at"),
            duration_ms=duration,
            elapsed_time=duration / 1000.0,
            results=[SubdomainResultModel(**r) for r in full_results.get("results", [])],
        )

    results = getattr(scan, "results", [])
    return ScanResultResponse(
        target=scan.target, scan_id=scan.scan_id,
        mode=mode, size=size,
        scan_settings=getattr(scan, "scan_settings", {}),
        scan_config_hash=getattr(scan, "scan_config_hash", ""),
        total_tested=scan.total_tasks, resolved=getattr(scan, "resolved", 0),
        live_found=scan.live_found, redirects_found=getattr(scan, "redirects_found", 0),
        progress=100.0, started_at=None, finished_at=None,
        duration_ms=scan.elapsed_time * 1000, elapsed_time=scan.elapsed_time,
        results=[SubdomainResultModel(**r) if isinstance(r, dict) else r for r in results],
    )


#  Cancel / Delete 


@router.post("/{scan_id}/cancel")
async def cancel_scan(scan_id: str):
    scan = progress_manager.get_progress(scan_id)
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    if scan.status not in ("pending", "running"):
        raise HTTPException(status_code=400, detail=f"Cannot cancel scan with status: {scan.status}")
    if progress_manager.cancel_scan(scan_id):
        return {"message": "Scan cancelled", "scan_id": scan_id}
    raise HTTPException(status_code=500, detail="Failed to cancel scan")


@router.delete("/{scan_id}")
async def delete_scan(scan_id: str):
    if not progress_manager.get_progress(scan_id):
        raise HTTPException(status_code=404, detail="Scan not found")
    progress_manager.remove_scan(scan_id)
    return {"message": "Scan deleted", "scan_id": scan_id}


@router.get("/settings/default")
async def get_default_settings():
    settings = ScanSettings()
    return {
        "settings": settings.to_dict(),
        "modes": list(VALID_MODES),
        "sizes": list(VALID_SIZES),
    }
