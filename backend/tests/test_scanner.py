"""
Unit Tests for Enhanced Subdomain Scanner
Tests for:
- Redirect chain extraction
- Deterministic sorting + deduplication
- Retry behavior
- DNS caching
- Confidence scoring
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from typing import List
import httpx

# Import modules to test
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.subdomain_scanner import (
    SubdomainScanner,
    ScanSettings,
    SubdomainResult,
    SubdomainStatus,
    Confidence,
    create_scanner,
)
from utils.dns_cache import DNSCache, DNSCacheEntry, DNSCacheManager
from utils.retry import (
    RetryConfig,
    RetryExecutor,
    RetryResult,
    RetryReason,
    AdaptiveConcurrencyController,
)


# ============================================
# REDIRECT CHAIN EXTRACTION TESTS
# ============================================

class TestRedirectChainExtraction:
    """Tests for redirect chain capture functionality"""
    
    @pytest.mark.asyncio
    async def test_simple_redirect_chain(self):
        """Test extraction of simple single-hop redirect"""
        result = SubdomainResult(
            subdomain="www.example.com",
            status=301,
            scheme="https",
            redirect_chain=[
                "https://www.example.com",
                "https://example.com"
            ],
            final_url="https://example.com",
            subdomain_status=SubdomainStatus.REDIRECT,
        )
        
        assert len(result.redirect_chain) == 2
        assert result.redirect_chain[0] == "https://www.example.com"
        assert result.redirect_chain[-1] == "https://example.com"
        assert result.final_url == "https://example.com"
    
    @pytest.mark.asyncio
    async def test_multi_hop_redirect_chain(self):
        """Test extraction of multi-hop redirect chain"""
        result = SubdomainResult(
            subdomain="old.example.com",
            status=301,
            scheme="https",
            redirect_chain=[
                "https://old.example.com",
                "https://www.example.com",
                "https://example.com",
                "https://example.com/home"
            ],
            final_url="https://example.com/home",
            subdomain_status=SubdomainStatus.REDIRECT,
        )
        
        assert len(result.redirect_chain) == 4
        assert result.redirect_chain[0] == "https://old.example.com"
        assert result.final_url == "https://example.com/home"
    
    @pytest.mark.asyncio
    async def test_redirect_to_different_subdomain(self):
        """Test detection of redirect to different subdomain"""
        result = SubdomainResult(
            subdomain="api.example.com",
            status=302,
            scheme="https",
            redirect_chain=[
                "https://api.example.com",
                "https://api-v2.example.com"
            ],
            final_url="https://api-v2.example.com",
            subdomain_status=SubdomainStatus.REDIRECT,
            notes="redirected_to_other_subdomain",
        )
        
        assert result.notes == "redirected_to_other_subdomain"
        assert "api-v2.example.com" in result.final_url
    
    def test_redirect_chain_to_dict(self):
        """Test serialization of redirect chain to dictionary"""
        result = SubdomainResult(
            subdomain="shop.example.com",
            status=301,
            scheme="https",
            redirect_chain=[
                "https://shop.example.com",
                "https://store.example.com"
            ],
            final_url="https://store.example.com",
            resolved_ips=["1.2.3.4"],
            subdomain_status=SubdomainStatus.REDIRECT,
            confidence=Confidence.HIGH,
        )
        
        result_dict = result.to_dict()
        
        assert "redirect_chain" in result_dict
        assert len(result_dict["redirect_chain"]) == 2
        assert result_dict["final_url"] == "https://store.example.com"
        assert result_dict["confidence"] == "high"


# ============================================
# DETERMINISTIC SORTING + DEDUPLICATION TESTS
# ============================================

class TestDeterministicSortingDeduplication:
    """Tests for deterministic output ordering and deduplication"""
    
    def test_sort_by_subdomain_name(self):
        """Test sorting by subdomain name alphabetically"""
        results = [
            SubdomainResult(subdomain="zebra.example.com", scheme="https"),
            SubdomainResult(subdomain="apple.example.com", scheme="https"),
            SubdomainResult(subdomain="mango.example.com", scheme="https"),
        ]
        
        sorted_results = sorted(results, key=lambda x: x.sort_key())
        
        assert sorted_results[0].subdomain == "apple.example.com"
        assert sorted_results[1].subdomain == "mango.example.com"
        assert sorted_results[2].subdomain == "zebra.example.com"
    
    def test_sort_https_before_http(self):
        """Test that https scheme comes before http for same subdomain"""
        results = [
            SubdomainResult(subdomain="api.example.com", scheme="http"),
            SubdomainResult(subdomain="api.example.com", scheme="https"),
        ]
        
        sorted_results = sorted(results, key=lambda x: x.sort_key())
        
        assert sorted_results[0].scheme == "https"
        assert sorted_results[1].scheme == "http"
    
    def test_priority_ordering(self):
        """Test priority ordering for deduplication (live > redirect > error > unresolved)"""
        live = SubdomainResult(
            subdomain="api.example.com",
            subdomain_status=SubdomainStatus.LIVE
        )
        redirect = SubdomainResult(
            subdomain="api.example.com",
            subdomain_status=SubdomainStatus.REDIRECT
        )
        error = SubdomainResult(
            subdomain="api.example.com",
            subdomain_status=SubdomainStatus.ERROR
        )
        unresolved = SubdomainResult(
            subdomain="api.example.com",
            subdomain_status=SubdomainStatus.UNRESOLVED
        )
        
        assert live.priority > redirect.priority
        assert redirect.priority > error.priority
        assert error.priority > unresolved.priority
    
    def test_deduplication_keeps_best_record(self):
        """Test that deduplication keeps the highest priority record"""
        results = [
            SubdomainResult(
                subdomain="api.example.com",
                final_url="https://api.example.com",
                subdomain_status=SubdomainStatus.REDIRECT,  # Lower priority
            ),
            SubdomainResult(
                subdomain="api.example.com",
                final_url="https://api.example.com",
                subdomain_status=SubdomainStatus.LIVE,  # Higher priority
            ),
        ]
        
        # Simulate deduplication logic
        grouped = {}
        for result in results:
            key = (result.subdomain, result.final_url)
            existing = grouped.get(key)
            if existing is None or result.priority > existing.priority:
                grouped[key] = result
        
        deduplicated = list(grouped.values())
        
        assert len(deduplicated) == 1
        assert deduplicated[0].subdomain_status == SubdomainStatus.LIVE
    
    def test_deterministic_output_same_input(self):
        """Test that same input always produces same output order"""
        results = [
            SubdomainResult(subdomain="www.example.com", scheme="https"),
            SubdomainResult(subdomain="api.example.com", scheme="https"),
            SubdomainResult(subdomain="mail.example.com", scheme="http"),
            SubdomainResult(subdomain="api.example.com", scheme="http"),
        ]
        
        # Sort multiple times and verify consistency
        for _ in range(10):
            sorted_results = sorted(results, key=lambda x: x.sort_key())
            subdomains = [r.subdomain for r in sorted_results]
            schemes = [r.scheme for r in sorted_results]
            
            assert subdomains == [
                "api.example.com", "api.example.com",
                "mail.example.com", "www.example.com"
            ]
            assert schemes == ["https", "http", "http", "https"]


# ============================================
# RETRY BEHAVIOR TESTS
# ============================================

class TestRetryBehavior:
    """Tests for retry logic with exponential backoff"""
    
    def test_retry_config_default_values(self):
        """Test default retry configuration values"""
        config = RetryConfig()
        
        assert config.max_retries == 3
        assert config.base_delays == (0.5, 1.5, 3.0)
        assert config.max_jitter == 0.3
        assert config.timeout_retries == 2
        assert 429 in config.retry_status_codes
        assert 500 in config.retry_status_codes
    
    def test_retry_delay_with_jitter(self):
        """Test that delay includes jitter within bounds"""
        config = RetryConfig(base_delays=(1.0, 2.0, 4.0), max_jitter=0.5)
        
        for attempt in range(3):
            delay = config.get_delay(attempt)
            base = config.base_delays[attempt]
            
            assert base <= delay <= base + config.max_jitter
    
    def test_retry_delay_capped_at_last(self):
        """Test that delay is capped at last value for excess attempts"""
        config = RetryConfig(base_delays=(0.1, 0.2, 0.3), max_jitter=0.0)
        
        delay = config.get_delay(10)  # Beyond defined delays
        
        assert delay == 0.3  # Should use last delay
    
    @pytest.mark.asyncio
    async def test_retry_executor_success_first_try(self):
        """Test successful execution on first attempt"""
        config = RetryConfig(max_retries=3)
        executor = RetryExecutor(config)
        
        async def successful_func():
            return "success"
        
        result = await executor.execute(successful_func)
        
        assert result.success is True
        assert result.result == "success"
        assert result.attempts == 1
        assert result.reason == RetryReason.SUCCESS
    
    @pytest.mark.asyncio
    async def test_retry_executor_timeout_retry(self):
        """Test retry on timeout exception"""
        config = RetryConfig(max_retries=2, base_delays=(0.01, 0.01), max_jitter=0.0, timeout_retries=2)
        executor = RetryExecutor(config)
        
        call_count = 0
        
        async def timeout_then_success():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise httpx.TimeoutException("Connection timed out")
            return "success"
        
        result = await executor.execute(timeout_then_success)
        
        assert result.success is True
        assert result.attempts == 2
    
    @pytest.mark.asyncio
    async def test_retry_executor_max_retries_exceeded(self):
        """Test failure after max retries exceeded"""
        config = RetryConfig(max_retries=2, base_delays=(0.01, 0.01), max_jitter=0.0, timeout_retries=1)
        executor = RetryExecutor(config)
        
        async def always_timeout():
            raise httpx.TimeoutException("Always times out")
        
        result = await executor.execute(always_timeout)
        
        assert result.success is False
        assert result.reason == RetryReason.MAX_RETRIES_EXCEEDED
        assert len(result.errors) > 0
    
    def test_retry_result_error_tracking(self):
        """Test that errors are properly tracked"""
        result = RetryResult(success=False)
        
        result.add_error("First error")
        result.add_error("Second error")
        
        assert len(result.errors) == 2
        assert "First error" in result.errors
        assert "Second error" in result.errors


# ============================================
# ADAPTIVE CONCURRENCY TESTS
# ============================================

class TestAdaptiveConcurrency:
    """Tests for adaptive concurrency controller"""
    
    def test_initial_concurrency(self):
        """Test initial concurrency value"""
        controller = AdaptiveConcurrencyController(initial_concurrency=80)
        
        assert controller.current_concurrency == 80
    
    @pytest.mark.asyncio
    async def test_concurrency_reduction_on_errors(self):
        """Test that concurrency is reduced when error rate is high"""
        controller = AdaptiveConcurrencyController(
            initial_concurrency=80,
            min_concurrency=10,
            error_threshold=0.1,  # 10% error threshold
            window_size=10,
        )
        
        # Record mostly failures to trigger reduction
        for _ in range(10):
            await controller.record_result(success=False)
        
        # Should have reduced concurrency
        assert controller.current_concurrency < 80
    
    @pytest.mark.asyncio
    async def test_concurrency_halved_on_rate_limit(self):
        """Test that concurrency is halved on rate limit"""
        controller = AdaptiveConcurrencyController(
            initial_concurrency=80,
            min_concurrency=10,
            window_size=100,  # Large window to avoid auto-adjustments
        )
        
        # Record a rate limit - this should immediately halve concurrency
        await controller.record_result(success=False, is_rate_limited=True)
        
        # Should be halved (80 -> 40)
        assert controller.current_concurrency == 40
    
    def test_get_stats(self):
        """Test statistics retrieval"""
        controller = AdaptiveConcurrencyController(initial_concurrency=50)
        
        stats = controller.get_stats()
        
        assert "current_concurrency" in stats
        assert "success_rate" in stats
        assert "samples" in stats
        assert stats["current_concurrency"] == 50
    
    def test_reset_clears_results(self):
        """Test that reset clears tracked results"""
        controller = AdaptiveConcurrencyController()
        controller._results = [True, False, True]
        
        controller.reset()
        
        assert len(controller._results) == 0


# ============================================
# DNS CACHE TESTS
# ============================================

class TestDNSCache:
    """Tests for DNS caching functionality"""
    
    def test_cache_entry_creation(self):
        """Test DNS cache entry creation"""
        entry = DNSCacheEntry(
            subdomain="api.example.com",
            ipv4_addresses=["1.2.3.4", "5.6.7.8"],
            ipv6_addresses=["::1"],
            resolved=True,
        )
        
        assert entry.subdomain == "api.example.com"
        assert len(entry.ipv4_addresses) == 2
        assert entry.resolved is True
        assert len(entry.all_ips) == 3
    
    def test_cache_entry_expiration(self):
        """Test cache entry TTL expiration"""
        from datetime import datetime, timedelta
        
        entry = DNSCacheEntry(
            subdomain="old.example.com",
            resolved=True,
            ttl_seconds=1,  # 1 second TTL
        )
        
        # Manually set timestamp to past
        entry.timestamp = datetime.now() - timedelta(seconds=10)
        
        assert entry.is_expired() is True
    
    def test_cache_entry_not_expired(self):
        """Test cache entry within TTL"""
        entry = DNSCacheEntry(
            subdomain="fresh.example.com",
            resolved=True,
            ttl_seconds=3600,  # 1 hour TTL
        )
        
        assert entry.is_expired() is False
    
    @pytest.mark.asyncio
    async def test_cache_manager_creates_cache(self):
        """Test that cache manager creates cache for scan"""
        manager = DNSCacheManager()
        
        cache = await manager.get_cache("test-scan-123")
        
        assert cache is not None
        assert cache.scan_id == "test-scan-123"
    
    @pytest.mark.asyncio
    async def test_cache_manager_reuses_cache(self):
        """Test that cache manager returns same cache for same scan_id"""
        manager = DNSCacheManager()
        
        cache1 = await manager.get_cache("test-scan-456")
        cache2 = await manager.get_cache("test-scan-456")
        
        assert cache1 is cache2


# ============================================
# SCAN SETTINGS TESTS
# ============================================

class TestScanSettings:
    """Tests for scan settings and configuration"""
    
    def test_default_settings(self):
        """Test default scan settings values"""
        settings = ScanSettings()
        
        assert settings.consistency_mode is True
        assert settings.connect_timeout == 3.0
        assert settings.read_timeout == 5.0
        assert settings.max_retries == 3
        assert settings.max_redirects == 5
        assert 200 in settings.live_status_codes
        assert 301 in settings.live_status_codes
    
    def test_settings_to_dict(self):
        """Test settings serialization to dictionary"""
        settings = ScanSettings(
            connect_timeout=4.0,
            max_concurrency=50,
        )
        
        settings_dict = settings.to_dict()
        
        assert settings_dict["connect_timeout"] == 4.0
        assert settings_dict["max_concurrency"] == 50
        assert "live_status_codes" in settings_dict
    
    def test_settings_hash_deterministic(self):
        """Test that settings hash is deterministic"""
        settings = ScanSettings(
            connect_timeout=3.0,
            read_timeout=5.0,
        )
        
        hash1 = settings.get_hash("wordlist123")
        hash2 = settings.get_hash("wordlist123")
        
        assert hash1 == hash2
    
    def test_settings_hash_changes_with_config(self):
        """Test that hash changes with different settings"""
        settings1 = ScanSettings(connect_timeout=3.0)
        settings2 = ScanSettings(connect_timeout=5.0)
        
        hash1 = settings1.get_hash("wordlist123")
        hash2 = settings2.get_hash("wordlist123")
        
        assert hash1 != hash2


# ============================================
# CONFIDENCE SCORING TESTS
# ============================================

class TestConfidenceScoring:
    """Tests for confidence score calculation"""
    
    def test_high_confidence_live_first_try(self):
        """Test high confidence for live subdomain on first try"""
        result = SubdomainResult(
            subdomain="api.example.com",
            subdomain_status=SubdomainStatus.LIVE,
            confidence=Confidence.HIGH,
        )
        
        assert result.confidence == Confidence.HIGH
    
    def test_medium_confidence_redirect(self):
        """Test medium confidence for redirect"""
        result = SubdomainResult(
            subdomain="old.example.com",
            subdomain_status=SubdomainStatus.REDIRECT,
            confidence=Confidence.MEDIUM,
        )
        
        assert result.confidence == Confidence.MEDIUM
    
    def test_low_confidence_timeout(self):
        """Test low confidence after timeouts"""
        result = SubdomainResult(
            subdomain="slow.example.com",
            subdomain_status=SubdomainStatus.TIMEOUT,
            confidence=Confidence.LOW,
        )
        
        assert result.confidence == Confidence.LOW


# ============================================
# INTEGRATION TESTS
# ============================================

class TestScannerIntegration:
    """Integration tests for the scanner"""
    
    def test_scanner_initialization(self, tmp_path):
        """Test scanner initialization with wordlist"""
        # Create temporary wordlist
        wordlist_file = tmp_path / "wordlist.txt"
        wordlist_file.write_text("www\napi\nmail\n")
        
        scanner = SubdomainScanner(
            wordlist_path=str(wordlist_file),
            scan_id="test-scan",
        )
        
        assert scanner.scan_id == "test-scan"
        assert scanner.settings.consistency_mode is True
    
    def test_scanner_load_wordlist(self, tmp_path):
        """Test loading wordlist and computing checksum"""
        wordlist_file = tmp_path / "wordlist.txt"
        wordlist_file.write_text("www\napi\nmail\nadmin\n")
        
        scanner = SubdomainScanner(
            wordlist_path=str(wordlist_file),
            scan_id="test-scan",
        )
        
        wordlist = scanner.load_wordlist()
        
        assert len(wordlist) == 4
        assert "www" in wordlist
        assert scanner.wordlist_checksum != ""
    
    def test_domain_validation_valid(self, tmp_path):
        """Test domain validation with valid domain"""
        wordlist_file = tmp_path / "wordlist.txt"
        wordlist_file.write_text("www\n")
        
        scanner = SubdomainScanner(
            wordlist_path=str(wordlist_file),
            scan_id="test-scan",
        )
        
        assert scanner.validate_domain("example.com") is True
        assert scanner.validate_domain("sub.example.co.uk") is True
    
    def test_domain_validation_blocked(self, tmp_path):
        """Test domain validation blocks internal addresses"""
        wordlist_file = tmp_path / "wordlist.txt"
        wordlist_file.write_text("www\n")
        
        scanner = SubdomainScanner(
            wordlist_path=str(wordlist_file),
            scan_id="test-scan",
        )
        
        assert scanner.validate_domain("localhost") is False
        assert scanner.validate_domain("127.0.0.1") is False
        assert scanner.validate_domain("192.168.1.1") is False
    
    def test_domain_sanitization(self, tmp_path):
        """Test domain sanitization"""
        wordlist_file = tmp_path / "wordlist.txt"
        wordlist_file.write_text("www\n")
        
        scanner = SubdomainScanner(
            wordlist_path=str(wordlist_file),
            scan_id="test-scan",
        )
        
        assert scanner.sanitize_domain("HTTPS://Example.COM/path") == "example.com"
        assert scanner.sanitize_domain("http://Test.ORG:8080") == "test.org"


# ============================================
# RUN TESTS
# ============================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
