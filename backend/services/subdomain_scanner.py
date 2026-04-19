"""
Subdomain Scanner Service - Enhanced Version
Production-grade async subdomain enumeration with:
- Two-phase validation (DNS + HTTP)
- Redirect chain capture
- Adaptive concurrency control
- Retry logic with exponential backoff
- Deterministic output with scan config hash
- Consistency mode for reproducible results
"""

import asyncio
import httpx
from typing import List, Dict, Set, Optional, Tuple, Any
from pathlib import Path
import re
import hashlib
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from urllib.parse import urlparse, urljoin

from utils.dns_cache import DNSCache, DNSCacheEntry, dns_cache_manager
from utils.retry import (
    RetryConfig, RetryExecutor, RetryResult, RetryReason,
    AdaptiveConcurrencyController, DEFAULT_RETRY_CONFIG, CONSISTENCY_MODE_RETRY_CONFIG
)


class Confidence(str, Enum):
    """Confidence level for subdomain detection"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class SubdomainStatus(str, Enum):
    """Status of a subdomain check"""
    LIVE = "live"
    REDIRECT = "redirect"
    ERROR = "error"
    UNRESOLVED = "unresolved"
    TIMEOUT = "timeout"


@dataclass
class ScanSettings:
    """Configuration settings for a scan"""
    connect_timeout: float = 3.0
    read_timeout: float = 5.0
    max_retries: int = 3
    timeout_retries: int = 2
    max_redirects: int = 5
    base_concurrency: int = 80
    min_concurrency: int = 10
    max_concurrency: int = 100
    consistency_mode: bool = True
    
    # Status codes considered "live"
    live_status_codes: Tuple[int, ...] = (200, 204, 301, 302, 307, 308, 401, 403, 405)
    retry_status_codes: Tuple[int, ...] = (429, 500, 502, 503, 504)
    
    # User agent for requests
    user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "connect_timeout": self.connect_timeout,
            "read_timeout": self.read_timeout,
            "max_retries": self.max_retries,
            "timeout_retries": self.timeout_retries,
            "max_redirects": self.max_redirects,
            "base_concurrency": self.base_concurrency,
            "min_concurrency": self.min_concurrency,
            "max_concurrency": self.max_concurrency,
            "consistency_mode": self.consistency_mode,
            "live_status_codes": list(self.live_status_codes),
            "retry_status_codes": list(self.retry_status_codes),
        }

    def get_hash(self, wordlist_checksum: str = "") -> str:
        """Generate hash of scan settings for determinism verification"""
        settings_str = json.dumps(self.to_dict(), sort_keys=True) + wordlist_checksum
        return hashlib.sha256(settings_str.encode()).hexdigest()[:16]


@dataclass
class SubdomainResult:
    """Result for a single subdomain check"""
    subdomain: str
    status: Optional[int] = None
    scheme: str = "https"
    final_url: Optional[str] = None
    redirect_chain: List[str] = field(default_factory=list)
    resolved_ips: List[str] = field(default_factory=list)
    confidence: Confidence = Confidence.LOW
    subdomain_status: SubdomainStatus = SubdomainStatus.UNRESOLVED
    notes: str = ""
    response_time_ms: float = 0.0
    tls_verified: bool = False
    retry_count: int = 0
    content_type: str = ""
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization"""
        result = {
            "subdomain": self.subdomain,
            "status": self.status,
            "scheme": self.scheme,
            "final_url": self.final_url,
            "redirect_chain": self.redirect_chain,
            "resolved_ips": self.resolved_ips,
            "content_type": self.content_type,
            "confidence": self.confidence.value,
            "notes": self.notes,
        }
        return result

    def sort_key(self) -> Tuple[str, int]:
        """
        Generate sort key for deterministic ordering.
        Sort by subdomain name, then by scheme (https before http).
        """
        scheme_order = 0 if self.scheme == "https" else 1
        return (self.subdomain.lower(), scheme_order)

    @property
    def priority(self) -> int:
        """
        Priority for deduplication (higher = better).
        live > redirect > error > unresolved
        """
        priority_map = {
            SubdomainStatus.LIVE: 4,
            SubdomainStatus.REDIRECT: 3,
            SubdomainStatus.ERROR: 2,
            SubdomainStatus.UNRESOLVED: 1,
            SubdomainStatus.TIMEOUT: 0,
        }
        return priority_map.get(self.subdomain_status, 0)


@dataclass
class ScanMetadata:
    """Metadata for a scan"""
    scan_id: str
    target: str
    started_at: datetime = field(default_factory=datetime.now)
    finished_at: Optional[datetime] = None
    duration_ms: float = 0.0
    scan_settings: Optional[ScanSettings] = None
    scan_config_hash: str = ""
    wordlist_checksum: str = ""
    
    def to_dict(self) -> dict:
        """Convert to dictionary"""
        return {
            "scan_id": self.scan_id,
            "target": self.target,
            "started_at": self.started_at.isoformat(),
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
            "duration_ms": self.duration_ms,
            "scan_config_hash": self.scan_config_hash,
        }


class SubdomainScanner:
    """
    Enhanced async subdomain enumeration scanner with:
    - Two-phase validation (DNS + HTTP)
    - Retry logic with exponential backoff
    - Redirect chain capture
    - Adaptive concurrency control
    - Deterministic output
    """
    
    # Security: Block internal/private domains
    BLOCKED_PATTERNS = [
        r'localhost',
        r'127\.0\.0\.1',
        r'0\.0\.0\.0',
        r'10\.\d+\.\d+\.\d+',
        r'172\.(1[6-9]|2[0-9]|3[0-1])\.\d+\.\d+',
        r'192\.168\.\d+\.\d+',
        r'169\.254\.\d+\.\d+',
    ]
    
    def __init__(
        self,
        wordlist_path: str,
        scan_id: str,
        settings: Optional[ScanSettings] = None,
    ):
        """
        Initialize scanner.
        
        Args:
            wordlist_path: Path to subdomain wordlist file
            scan_id: Unique identifier for this scan
            settings: Scan settings (uses defaults if not provided)
        """
        self.wordlist_path = Path(wordlist_path)
        self.scan_id = scan_id
        self.settings = settings or ScanSettings()
        
        # Apply consistency mode settings
        if self.settings.consistency_mode:
            self._apply_consistency_mode()
        
        # Initialize DNS cache
        self.dns_cache: Optional[DNSCache] = None
        
        # Initialize retry executor
        self.retry_config = self._create_retry_config()
        self.retry_executor = RetryExecutor(self.retry_config)
        
        # Initialize concurrency controller
        if self.settings.consistency_mode:
            # Fixed concurrency in consistency mode
            self.concurrency_controller = AdaptiveConcurrencyController(
                initial_concurrency=40,
                min_concurrency=40,
                max_concurrency=40,
            )
        else:
            self.concurrency_controller = AdaptiveConcurrencyController(
                initial_concurrency=self.settings.base_concurrency,
                min_concurrency=self.settings.min_concurrency,
                max_concurrency=self.settings.max_concurrency,
            )
        
        # Wordlist checksum for determinism
        self.wordlist_checksum = ""
        
        # HTTP client limits
        self._per_host_limit = 10  # Limit concurrent connections per host

    def _apply_consistency_mode(self):
        """Apply settings for consistency mode"""
        self.settings.base_concurrency = 40
        self.settings.connect_timeout = 4.0
        self.settings.read_timeout = 6.0
        self.settings.max_retries = 4
        self.settings.timeout_retries = 3

    def _create_retry_config(self) -> RetryConfig:
        """Create retry configuration based on scan settings"""
        if self.settings.consistency_mode:
            return CONSISTENCY_MODE_RETRY_CONFIG
        return RetryConfig(
            max_retries=self.settings.max_retries,
            timeout_retries=self.settings.timeout_retries,
        )

    def load_wordlist(self) -> List[str]:
        """Load subdomain wordlist from file and compute checksum"""
        if not self.wordlist_path.exists():
            raise FileNotFoundError(f"Wordlist not found: {self.wordlist_path}")
        
        with open(self.wordlist_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Compute checksum for determinism
        self.wordlist_checksum = hashlib.md5(content.encode()).hexdigest()[:8]
        
        # Parse and filter
        subdomains = [line.strip() for line in content.splitlines() if line.strip()]
        return subdomains

    def validate_domain(self, domain: str) -> bool:
        """
        Validate domain format and security checks.
        
        Args:
            domain: Target domain to validate
            
        Returns:
            True if valid, False otherwise
        """
        domain = domain.lower().strip()
        domain = re.sub(r'^https?://', '', domain)
        domain = domain.split('/')[0]
        
        # Check for blocked patterns
        for pattern in self.BLOCKED_PATTERNS:
            if re.search(pattern, domain, re.IGNORECASE):
                return False
        
        # Basic domain format validation
        domain_pattern = r'^([a-z0-9]+(-[a-z0-9]+)*\.)+[a-z]{2,}$'
        if not re.match(domain_pattern, domain):
            return False
        
        return True

    def sanitize_domain(self, domain: str) -> str:
        """Sanitize and normalize domain input"""
        domain = domain.lower().strip()
        domain = re.sub(r'^https?://', '', domain)
        domain = domain.split('/')[0]
        domain = domain.split(':')[0]
        return domain

    async def _follow_redirects(
        self,
        initial_url: str,
        client: httpx.AsyncClient,
    ) -> Tuple[List[str], Optional[str], Optional[int]]:
        """
        Manually follow redirects to capture the full chain.
        
        Args:
            initial_url: Starting URL
            client: HTTP client
            
        Returns:
            Tuple of (redirect_chain, final_url, final_status)
        """
        chain = [initial_url]
        current_url = initial_url
        final_status = None
        
        for _ in range(self.settings.max_redirects):
            try:
                response = await client.get(
                    current_url,
                    follow_redirects=False,
                    timeout=httpx.Timeout(
                        connect=self.settings.connect_timeout,
                        read=self.settings.read_timeout,
                        write=5.0,
                        pool=5.0,
                    ),
                )
                final_status = response.status_code
                
                # Check if it's a redirect
                if response.status_code in (301, 302, 303, 307, 308):
                    location = response.headers.get('location')
                    if location:
                        # Normalize to absolute URL
                        next_url = urljoin(current_url, location)
                        
                        # Avoid infinite loops
                        if next_url in chain:
                            break
                        
                        chain.append(next_url)
                        current_url = next_url
                    else:
                        break
                else:
                    # Not a redirect, we're done
                    break
                    
            except Exception:
                break
        
        final_url = chain[-1] if chain else initial_url
        return chain, final_url, final_status

    async def _check_http(
        self,
        subdomain: str,
        dns_entry: DNSCacheEntry,
        client: httpx.AsyncClient,
    ) -> Optional[SubdomainResult]:
        """
        Phase 2: HTTP verification with retry logic.
        
        Args:
            subdomain: Subdomain to check
            dns_entry: DNS resolution result
            client: HTTP client
            
        Returns:
            SubdomainResult or None if not live
        """
        result = SubdomainResult(
            subdomain=subdomain,
            resolved_ips=dns_entry.all_ips,
        )
        
        # Try HTTPS first, then HTTP
        schemes = ['https', 'http']
        
        for scheme in schemes:
            url = f"{scheme}://{subdomain}"
            start_time = datetime.now()
            
            async with self.concurrency_controller.semaphore:
                try:
                    # First, try a simple HEAD request to check if alive
                    async def make_request():
                        return await client.get(
                            url,
                            follow_redirects=False,
                            timeout=httpx.Timeout(
                                connect=self.settings.connect_timeout,
                                read=self.settings.read_timeout,
                                write=5.0,
                                pool=5.0,
                            ),
                        )
                    
                    retry_result = await self.retry_executor.execute(make_request)
                    
                    # Record result for adaptive concurrency
                    await self.concurrency_controller.record_result(
                        success=retry_result.success,
                        is_rate_limited=(retry_result.reason == RetryReason.RATE_LIMITED),
                        is_timeout=(retry_result.reason == RetryReason.TIMEOUT),
                    )
                    
                    result.retry_count = retry_result.attempts
                    
                    if retry_result.success and retry_result.result:
                        response = retry_result.result
                        result.status = response.status_code
                        result.scheme = scheme
                        result.content_type = response.headers.get('content-type', '')
                        result.response_time_ms = (datetime.now() - start_time).total_seconds() * 1000
                        result.tls_verified = scheme == 'https'
                        
                        # Check if status indicates live
                        if response.status_code in self.settings.live_status_codes:
                            # Handle redirects
                            if response.status_code in (301, 302, 303, 307, 308):
                                chain, final_url, _ = await self._follow_redirects(url, client)
                                result.redirect_chain = chain
                                result.final_url = final_url
                                result.subdomain_status = SubdomainStatus.REDIRECT
                                
                                # Check if redirect target is a different subdomain
                                if final_url:
                                    parsed = urlparse(final_url)
                                    if parsed.netloc != subdomain:
                                        result.notes = "redirected_to_other_subdomain"
                            else:
                                result.final_url = url
                                result.subdomain_status = SubdomainStatus.LIVE
                            
                            # Calculate confidence
                            result.confidence = self._calculate_confidence(result, dns_entry, retry_result)
                            return result
                    
                    elif retry_result.reason == RetryReason.TIMEOUT:
                        result.subdomain_status = SubdomainStatus.TIMEOUT
                        result.notes = "timeout_after_retries"
                        result.confidence = Confidence.LOW
                        continue
                    
                except Exception as e:
                    # TLS handshake errors still indicate the subdomain exists
                    error_str = str(e).lower()
                    if 'ssl' in error_str or 'tls' in error_str or 'certificate' in error_str:
                        result.status = None
                        result.scheme = scheme
                        result.subdomain_status = SubdomainStatus.LIVE
                        result.notes = "tls_error_but_reachable"
                        result.confidence = Confidence.MEDIUM
                        return result
                    continue
        
        return None

    def _calculate_confidence(
        self,
        result: SubdomainResult,
        dns_entry: DNSCacheEntry,
        retry_result: RetryResult,
    ) -> Confidence:
        """
        Calculate confidence score for a subdomain result.
        
        Args:
            result: The subdomain result
            dns_entry: DNS resolution entry
            retry_result: Retry result from HTTP check
            
        Returns:
            Confidence level
        """
        # High confidence: resolved DNS + successful HTTP on first try
        if dns_entry.resolved and result.subdomain_status == SubdomainStatus.LIVE:
            if retry_result.attempts == 1:
                return Confidence.HIGH
            elif retry_result.attempts <= 2:
                return Confidence.HIGH
            else:
                return Confidence.MEDIUM
        
        # Medium confidence: redirect or TLS success
        if result.subdomain_status == SubdomainStatus.REDIRECT:
            return Confidence.MEDIUM
        
        if result.notes == "tls_error_but_reachable":
            return Confidence.MEDIUM
        
        # Low confidence: multiple retries needed or timeouts
        return Confidence.LOW

    async def check_subdomain(
        self,
        subdomain: str,
        client: httpx.AsyncClient,
    ) -> Optional[SubdomainResult]:
        """
        Two-phase subdomain check: DNS resolution then HTTP verification.
        
        Args:
            subdomain: Full subdomain to check (e.g., api.example.com)
            client: HTTP client instance
            
        Returns:
            SubdomainResult or None if not live
        """
        # Phase 1: DNS resolution
        dns_entry = await self.dns_cache.resolve(subdomain)
        
        if not dns_entry.resolved:
            return SubdomainResult(
                subdomain=subdomain,
                subdomain_status=SubdomainStatus.UNRESOLVED,
                confidence=Confidence.LOW,
                notes=f"dns_failed: {dns_entry.error or 'unknown'}",
            )
        
        # Phase 2: HTTP verification
        return await self._check_http(subdomain, dns_entry, client)

    def _deduplicate_and_sort(self, results: List[SubdomainResult]) -> List[SubdomainResult]:
        """
        Deduplicate and sort results deterministically.
        
        Args:
            results: List of subdomain results
            
        Returns:
            Deduplicated and sorted list
        """
        # Group by (subdomain, final_url)
        grouped: Dict[Tuple[str, Optional[str]], SubdomainResult] = {}
        
        for result in results:
            key = (result.subdomain, result.final_url)
            existing = grouped.get(key)
            
            if existing is None or result.priority > existing.priority:
                grouped[key] = result
        
        # Sort deterministically: by subdomain name, then scheme (https before http)
        sorted_results = sorted(grouped.values(), key=lambda x: x.sort_key())
        
        return sorted_results

    async def scan(
        self,
        domain: str,
        progress_callback=None,
    ) -> Dict[str, Any]:
        """
        Perform subdomain enumeration scan.
        
        Args:
            domain: Target domain to scan
            progress_callback: Optional callback function for progress updates
            
        Returns:
            Scan results dictionary with full metadata
        """
        # Initialize metadata
        metadata = ScanMetadata(
            scan_id=self.scan_id,
            target=domain,
            started_at=datetime.now(),
            scan_settings=self.settings,
        )
        
        # Sanitize and validate domain
        domain = self.sanitize_domain(domain)
        
        if not self.validate_domain(domain):
            raise ValueError(f"Invalid or blocked domain: {domain}")
        
        # Load wordlist
        wordlist = self.load_wordlist()
        total_subdomains = len(wordlist)
        
        # Generate scan config hash
        metadata.scan_config_hash = self.settings.get_hash(self.wordlist_checksum)
        metadata.wordlist_checksum = self.wordlist_checksum
        
        # Initialize DNS cache for this scan
        self.dns_cache = await dns_cache_manager.get_cache(self.scan_id)
        
        # Generate full subdomains
        subdomains = [f"{word}.{domain}" for word in wordlist]
        
        # Results storage
        live_results: List[SubdomainResult] = []
        completed_count = 0
        resolved_count = 0
        redirects_count = 0
        
        # Configure HTTP client with appropriate limits
        timeout = httpx.Timeout(
            connect=self.settings.connect_timeout,
            read=self.settings.read_timeout,
            write=5.0,
            pool=5.0,
        )
        
        limits = httpx.Limits(
            max_connections=self.settings.max_concurrency,
            max_keepalive_connections=20,
        )
        
        headers = {
            "User-Agent": self.settings.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        }
        
        client = httpx.AsyncClient(
            timeout=timeout,
            limits=limits,
            headers=headers,
            follow_redirects=False,  # We handle redirects manually
            verify=False,  # Skip SSL verification for broad scanning
        )
        
        try:
            # Create tasks for all subdomains
            tasks = []
            for subdomain in subdomains:
                task = self.check_subdomain(subdomain, client)
                tasks.append(task)
            
            # Process results as they complete
            for coro in asyncio.as_completed(tasks):
                try:
                    result = await coro
                    completed_count += 1
                    
                    if result:
                        if result.subdomain_status != SubdomainStatus.UNRESOLVED:
                            resolved_count += 1
                        
                        if result.subdomain_status in (SubdomainStatus.LIVE, SubdomainStatus.REDIRECT):
                            live_results.append(result)
                            
                            if result.subdomain_status == SubdomainStatus.REDIRECT:
                                redirects_count += 1
                    
                    # Call progress callback
                    if progress_callback:
                        is_live = result and result.subdomain_status in (
                            SubdomainStatus.LIVE, SubdomainStatus.REDIRECT
                        )
                        progress_callback(completed_count, is_live)
                        
                except Exception as e:
                    completed_count += 1
                    if progress_callback:
                        progress_callback(completed_count, False)
        
        finally:
            await client.aclose()
            # Clean up DNS cache
            await dns_cache_manager.remove_cache(self.scan_id)
        
        # Deduplicate and sort results
        final_results = self._deduplicate_and_sort(live_results)
        
        # Update metadata
        metadata.finished_at = datetime.now()
        metadata.duration_ms = (metadata.finished_at - metadata.started_at).total_seconds() * 1000
        
        # DNS cache stats
        dns_stats = self.dns_cache.get_stats() if self.dns_cache else {}
        
        # Build response
        return {
            "target": domain,
            "scan_id": self.scan_id,
            "scan_settings": self.settings.to_dict(),
            "scan_config_hash": metadata.scan_config_hash,
            "total_tested": total_subdomains,
            "resolved": resolved_count,
            "live_found": len([r for r in final_results if r.subdomain_status == SubdomainStatus.LIVE]),
            "redirects_found": len([r for r in final_results if r.subdomain_status == SubdomainStatus.REDIRECT]),
            "progress": 100.0,
            "started_at": metadata.started_at.isoformat(),
            "finished_at": metadata.finished_at.isoformat(),
            "duration_ms": metadata.duration_ms,
            "concurrency_stats": self.concurrency_controller.get_stats(),
            "results": [r.to_dict() for r in final_results],
        }


# Factory function for creating scanner with default settings
def create_scanner(
    wordlist_path: str,
    scan_id: str,
    consistency_mode: bool = True,
    **kwargs,
) -> SubdomainScanner:
    """
    Factory function to create a scanner with specified settings.
    
    Args:
        wordlist_path: Path to wordlist file
        scan_id: Unique scan identifier
        consistency_mode: Enable consistency mode for reproducible results
        **kwargs: Additional settings to override
        
    Returns:
        Configured SubdomainScanner instance
    """
    settings = ScanSettings(consistency_mode=consistency_mode, **kwargs)
    return SubdomainScanner(wordlist_path, scan_id, settings)
