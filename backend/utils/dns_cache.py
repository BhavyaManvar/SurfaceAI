"""
DNS Cache Utility
Provides async DNS resolution with caching for consistent scan results
"""

import asyncio
import socket
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import hashlib


@dataclass
class DNSCacheEntry:
    """Cache entry for DNS resolution results"""
    subdomain: str
    ipv4_addresses: List[str] = field(default_factory=list)
    ipv6_addresses: List[str] = field(default_factory=list)
    cname: Optional[str] = None
    resolved: bool = False
    error: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    ttl_seconds: int = 300  # 5 minutes default TTL

    @property
    def all_ips(self) -> List[str]:
        """Return all resolved IP addresses"""
        return self.ipv4_addresses + self.ipv6_addresses

    def is_expired(self) -> bool:
        """Check if cache entry has expired"""
        return datetime.now() > self.timestamp + timedelta(seconds=self.ttl_seconds)


class DNSCache:
    """
    Async DNS resolver with per-scan caching.
    This ensures consistent DNS results within a single scan.
    """

    def __init__(self, scan_id: str, ttl_seconds: int = 300):
        """
        Initialize DNS cache for a specific scan.
        
        Args:
            scan_id: Unique identifier for the scan
            ttl_seconds: Time-to-live for cache entries
        """
        self.scan_id = scan_id
        self.ttl_seconds = ttl_seconds
        self._cache: Dict[str, DNSCacheEntry] = {}
        self._lock = asyncio.Lock()
        self._resolver_semaphore = asyncio.Semaphore(50)  # Limit concurrent DNS lookups

    async def resolve(self, subdomain: str) -> DNSCacheEntry:
        """
        Resolve a subdomain with caching.
        
        Args:
            subdomain: The subdomain to resolve (e.g., api.example.com)
            
        Returns:
            DNSCacheEntry with resolution results
        """
        # Check cache first
        async with self._lock:
            if subdomain in self._cache:
                entry = self._cache[subdomain]
                if not entry.is_expired():
                    return entry

        # Perform DNS resolution with rate limiting
        async with self._resolver_semaphore:
            entry = await self._perform_resolution(subdomain)

        # Cache the result
        async with self._lock:
            self._cache[subdomain] = entry

        return entry

    async def _perform_resolution(self, subdomain: str) -> DNSCacheEntry:
        """
        Perform actual DNS resolution.
        
        Args:
            subdomain: The subdomain to resolve
            
        Returns:
            DNSCacheEntry with resolution results
        """
        entry = DNSCacheEntry(
            subdomain=subdomain,
            ttl_seconds=self.ttl_seconds
        )

        loop = asyncio.get_event_loop()

        # Try to resolve IPv4 (A record)
        try:
            ipv4_result = await asyncio.wait_for(
                loop.run_in_executor(
                    None,
                    lambda: socket.getaddrinfo(subdomain, None, socket.AF_INET, socket.SOCK_STREAM)
                ),
                timeout=5.0
            )
            entry.ipv4_addresses = list(set(addr[4][0] for addr in ipv4_result))
            entry.resolved = True
        except (socket.gaierror, socket.herror, asyncio.TimeoutError, OSError) as e:
            entry.error = str(e)

        # Try to resolve IPv6 (AAAA record) - non-blocking
        try:
            ipv6_result = await asyncio.wait_for(
                loop.run_in_executor(
                    None,
                    lambda: socket.getaddrinfo(subdomain, None, socket.AF_INET6, socket.SOCK_STREAM)
                ),
                timeout=3.0
            )
            entry.ipv6_addresses = list(set(addr[4][0] for addr in ipv6_result))
            if entry.ipv6_addresses:
                entry.resolved = True
        except (socket.gaierror, socket.herror, asyncio.TimeoutError, OSError):
            pass  # IPv6 is optional, don't fail if not available

        # Try to get CNAME if we have results
        if entry.resolved:
            try:
                cname_result = await asyncio.wait_for(
                    loop.run_in_executor(
                        None,
                        lambda: socket.gethostbyname_ex(subdomain)
                    ),
                    timeout=3.0
                )
                # gethostbyname_ex returns (hostname, aliaslist, ipaddrlist)
                if cname_result[0] != subdomain:
                    entry.cname = cname_result[0]
            except (socket.gaierror, socket.herror, asyncio.TimeoutError, OSError):
                pass  # CNAME lookup is optional

        return entry

    async def bulk_resolve(self, subdomains: List[str]) -> Dict[str, DNSCacheEntry]:
        """
        Resolve multiple subdomains concurrently.
        
        Args:
            subdomains: List of subdomains to resolve
            
        Returns:
            Dictionary mapping subdomain to DNSCacheEntry
        """
        tasks = [self.resolve(subdomain) for subdomain in subdomains]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        result_dict = {}
        for subdomain, result in zip(subdomains, results):
            if isinstance(result, Exception):
                result_dict[subdomain] = DNSCacheEntry(
                    subdomain=subdomain,
                    resolved=False,
                    error=str(result)
                )
            else:
                result_dict[subdomain] = result

        return result_dict

    def get_stats(self) -> Dict[str, int]:
        """Get cache statistics"""
        resolved_count = sum(1 for e in self._cache.values() if e.resolved)
        unresolved_count = sum(1 for e in self._cache.values() if not e.resolved)
        
        return {
            "total_entries": len(self._cache),
            "resolved": resolved_count,
            "unresolved": unresolved_count
        }

    def get_cache_hash(self) -> str:
        """
        Generate a hash of cached DNS results for determinism verification.
        
        Returns:
            MD5 hash of cache contents
        """
        cache_data = sorted([
            (k, tuple(sorted(v.ipv4_addresses)), v.resolved)
            for k, v in self._cache.items()
        ])
        return hashlib.md5(str(cache_data).encode()).hexdigest()

    def clear(self):
        """Clear the DNS cache"""
        self._cache.clear()


class DNSCacheManager:
    """
    Global manager for per-scan DNS caches.
    Ensures each scan has its own isolated DNS cache.
    """

    def __init__(self):
        self._caches: Dict[str, DNSCache] = {}
        self._lock = asyncio.Lock()

    async def get_cache(self, scan_id: str, ttl_seconds: int = 300) -> DNSCache:
        """
        Get or create a DNS cache for a specific scan.
        
        Args:
            scan_id: Unique scan identifier
            ttl_seconds: TTL for cache entries
            
        Returns:
            DNSCache instance for the scan
        """
        async with self._lock:
            if scan_id not in self._caches:
                self._caches[scan_id] = DNSCache(scan_id, ttl_seconds)
            return self._caches[scan_id]

    async def remove_cache(self, scan_id: str):
        """
        Remove DNS cache for a completed scan.
        
        Args:
            scan_id: Scan ID to remove
        """
        async with self._lock:
            if scan_id in self._caches:
                del self._caches[scan_id]

    def get_all_cache_stats(self) -> Dict[str, Dict[str, int]]:
        """Get statistics for all active caches"""
        return {
            scan_id: cache.get_stats()
            for scan_id, cache in self._caches.items()
        }


# Global DNS cache manager instance
dns_cache_manager = DNSCacheManager()
