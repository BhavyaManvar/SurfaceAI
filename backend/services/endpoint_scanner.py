"""
Endpoint Scanner Service
========================
Async endpoint discovery pipeline.

Behaviour
---------
For every probed URL:
  - If HTTP 200 → emit ``endpoint_200`` SSE event, run inline verification,
    append to found_results.
  - Any other status → silently ignore (no SSE, no storage).

Supports:
  - Size-based wordlist selection (small / medium / large)
  - URL prefix scanning (path component under which wordlist entries are probed)
  - Per-scan full-URL deduplication
  - Automatic retries for timeouts and 429 responses
  - Inline verification via an optional VerificationScanner
"""

import asyncio
import httpx
from pathlib import Path
from typing import TYPE_CHECKING, Dict, List, Optional, Set, Tuple, Any
from datetime import datetime
from urllib.parse import urlparse

from utils.dedupe import endpoint_dedup_key
from utils.wordlist_loader import load_paths

if TYPE_CHECKING:
    from services.verification_scanner import VerificationScanner


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)

MAX_RETRIES = 3
RETRY_STATUSES = frozenset({429})

_DEFAULT_TIMEOUT = httpx.Timeout(connect=3, read=6, write=5, pool=5)


# ---------------------------------------------------------------------------
# URL prefix parser
# ---------------------------------------------------------------------------

def parse_endpoint_url(endpoint_url: str) -> Tuple[str, str]:
    """
    Split a full URL into (base_origin, prefix_path).

    Rules
    -----
    - base_origin  = scheme + "://" + host (+ port if non-standard)
    - prefix_path  = path component, trailing "/" stripped, "/" alone => ""

    Examples
    --------
    "https://xyz.com/pppp/qqqq/"  =>  ("https://xyz.com", "/pppp/qqqq")
    "https://xyz.com/"            =>  ("https://xyz.com", "")
    "https://xyz.com"             =>  ("https://xyz.com", "")
    "https://xyz.com:8080/api/v2" =>  ("https://xyz.com:8080", "/api/v2")
    """
    parsed = urlparse(endpoint_url)
    base_origin = f"{parsed.scheme}://{parsed.netloc}"
    raw_path = parsed.path or "/"
    prefix_path = raw_path.rstrip("/")
    return base_origin, prefix_path


def build_probe_url(base_origin: str, prefix_path: str, wordlist_entry: str) -> str:
    """
    Combine base_origin + prefix_path + wordlist_entry into a full URL.

    Ensures exactly one "/" between prefix_path and wordlist_entry.
    The wordlist_entry is normalised to start with "/".

    Examples
    --------
    ("https://xyz.com", "/pppp/qqqq", "/admin")  => "https://xyz.com/pppp/qqqq/admin"
    ("https://xyz.com", "",           "/admin")  => "https://xyz.com/admin"
    """
    if not wordlist_entry.startswith("/"):
        wordlist_entry = "/" + wordlist_entry
    full_path = prefix_path + wordlist_entry
    return base_origin + full_path


# ---------------------------------------------------------------------------
# Endpoint scanner
# ---------------------------------------------------------------------------

class EndpointScanner:
    """
    Async endpoint discovery scanner.

    Parameters
    ----------
    scan_id     : Unique scan identifier.
    target      : Domain used for naming in results.
    base_urls   : List of base URLs to probe (e.g. ``https://sub.example.com``).
    queue       : asyncio.Queue for streaming SSE events.
    size        : Wordlist size (``"small"`` | ``"medium"`` | ``"large"``).
    prefix_path : Path prefix prepended before wordlist entries.
    concurrency : Max simultaneous HTTP requests.
    verifier    : Optional VerificationScanner for inline rule checks.
    """

    def __init__(
        self,
        scan_id: str,
        target: str,
        base_urls: List[str],
        queue: asyncio.Queue,
        size: str = "small",
        prefix_path: str = "",
        concurrency: int = 50,
        verifier: Optional["VerificationScanner"] = None,
        subdomain: str = "",
    ):
        self.scan_id = scan_id
        self.target = target
        self.base_urls = base_urls
        self.queue = queue
        self.size = size
        self.prefix_path = prefix_path.rstrip("/")
        self.concurrency = concurrency
        self.verifier = verifier
        # Subdomain context for SSE events — defaults to first base_url host
        self.subdomain = subdomain or (urlparse(base_urls[0]).netloc if base_urls else "")
        self.semaphore = asyncio.Semaphore(concurrency)
        self._seen_keys: Set[str] = set()
        self.tested: int = 0
        self.total_200_found: int = 0
        self.total: int = 0
        self.found_results: List[Dict[str, Any]] = []
        self.started_at: Optional[datetime] = None
        self.finished_at: Optional[datetime] = None

    # ------------------------------------------------------------------
    # Single probe
    # ------------------------------------------------------------------

    async def _probe(
        self,
        base_url: str,
        path: str,
        client: httpx.AsyncClient,
    ) -> Optional[Dict[str, Any]]:
        """
        Probe one wordlist entry.

        Returns a result dict only for HTTP 200.  All other statuses are
        silently discarded.  SSE events are emitted directly inside this
        method so live streaming starts as soon as a result is available.
        """
        url = build_probe_url(base_url, self.prefix_path, path)

        for attempt in range(MAX_RETRIES):
            try:
                async with self.semaphore:
                    resp = await client.get(url, follow_redirects=False, timeout=_DEFAULT_TIMEOUT)

                status = resp.status_code

                # Retry on 429
                if status in RETRY_STATUSES and attempt < MAX_RETRIES - 1:
                    await asyncio.sleep(1.0 * (attempt + 1))
                    continue

                # Only care about 200
                if status != 200:
                    return None

                # Dedup by full URL
                dedup = endpoint_dedup_key(url)
                if dedup in self._seen_keys:
                    return None
                self._seen_keys.add(dedup)

                # Emit live SSE event immediately
                await self.queue.put({
                    "type": "endpoint_200",
                    "subdomain": self.subdomain,
                    "url": url,
                    "status": 200,
                })

                # Inline verification against DATA.txt rules
                if self.verifier is not None:
                    body = resp.content.decode("utf-8", errors="replace")
                    await self.verifier.check_endpoint(url, body, self.queue, subdomain=self.subdomain)

                return {"url": url, "status": 200, "subdomain": self.subdomain}

            except (httpx.TimeoutException, httpx.ConnectError):
                if attempt < MAX_RETRIES - 1:
                    await asyncio.sleep(0.5 * (attempt + 1))
                    continue
                return None
            except Exception:
                return None

        return None

    # ------------------------------------------------------------------
    # Baseline probe — test the prefix URL itself
    # ------------------------------------------------------------------

    async def _probe_baseline(
        self,
        base_url: str,
        client: httpx.AsyncClient,
    ) -> Optional[Dict[str, Any]]:
        """
        When a prefix_path is set, probe ``base_url + prefix_path`` directly
        before the wordlist scan.
        """
        if not self.prefix_path:
            return None

        url = base_url + self.prefix_path

        try:
            async with self.semaphore:
                resp = await client.get(url, follow_redirects=False, timeout=_DEFAULT_TIMEOUT)

            status = resp.status_code

            if status != 200:
                return None

            dedup = endpoint_dedup_key(url)
            if dedup in self._seen_keys:
                return None
            self._seen_keys.add(dedup)

            await self.queue.put({
                "type": "endpoint_200",
                "subdomain": self.subdomain,
                "url": url,
                "status": 200,
            })

            if self.verifier is not None:
                body = resp.content.decode("utf-8", errors="replace")
                await self.verifier.check_endpoint(url, body, self.queue, subdomain=self.subdomain)

            return {"url": url, "status": 200, "subdomain": self.subdomain}

        except Exception:
            return None

    # ------------------------------------------------------------------
    # Main scan loop
    # ------------------------------------------------------------------

    async def scan(self) -> Dict[str, Any]:
        """Run the full endpoint discovery scan."""
        endpoints = load_paths(self.size)

        if not endpoints:
            await self.queue.put({"type": "endpoint_scan_complete", "found": 0})
            return self._build_result()

        baseline_count = len(self.base_urls) if self.prefix_path else 0
        self.total = baseline_count + len(self.base_urls) * len(endpoints)
        self.started_at = datetime.now()
        self.tested = 0

        await self.queue.put({"type": "endpoint_progress", "tested": 0, "total": self.total, "percent": 0})

        limits = httpx.Limits(max_connections=self.concurrency + 10, max_keepalive_connections=20)
        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        }

        async with httpx.AsyncClient(
            timeout=_DEFAULT_TIMEOUT,
            limits=limits,
            headers=headers,
            follow_redirects=False,
            verify=False,
        ) as client:
            tasks = []
            for base_url in self.base_urls:
                if self.prefix_path:
                    tasks.append(self._run_baseline(base_url, client))
            for base_url in self.base_urls:
                for path in endpoints:
                    tasks.append(self._run_probe(base_url, path, client))

            for coro in asyncio.as_completed(tasks):
                await coro

        self.finished_at = datetime.now()

        # Debug summary
        print(
            f"[EndpointScanner] total_tested={self.tested}  "
            f"total_200_found={self.total_200_found}"
        )

        await self.queue.put({
            "type": "endpoint_scan_complete",
            "found": self.total_200_found,
            "tested": self.tested,
            "total": self.total,
        })

        return self._build_result()

    async def _run_baseline(self, base_url: str, client: httpx.AsyncClient):
        result = await self._probe_baseline(base_url, client)
        self.tested += 1
        if result:
            self.found_results.append(result)
            self.total_200_found += 1
        await self._emit_progress()

    async def _run_probe(self, base_url: str, path: str, client: httpx.AsyncClient):
        result = await self._probe(base_url, path, client)
        self.tested += 1
        if result:
            self.found_results.append(result)
            self.total_200_found += 1
        await self._emit_progress()

    async def _emit_progress(self):
        if self.tested % 500 == 0 or self.tested == self.total:
            pct = int((self.tested / self.total) * 100) if self.total else 0
            await self.queue.put({
                "type": "endpoint_progress",
                "tested": self.tested,
                "total": self.total,
                "percent": pct,
            })

    # ------------------------------------------------------------------
    # Result builder
    # ------------------------------------------------------------------

    def _build_result(self) -> Dict[str, Any]:
        return {
            "target": self.target,
            "scan_id": self.scan_id,
            "size": self.size,
            "prefix_path": self.prefix_path,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
            "subdomains_input_count": len(self.base_urls),
            "endpoints_total_tested": self.tested,
            "found_count": self.total_200_found,
            "total_200_found": self.total_200_found,
            "results": [
                {"url": r["url"], "status": r["status"]}
                for r in self.found_results
            ],
        }
