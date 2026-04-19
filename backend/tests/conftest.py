"""
Pytest Configuration and Fixtures
"""

import pytest
import asyncio
import sys
from pathlib import Path

# Add backend to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def sample_wordlist(tmp_path):
    """Create a sample wordlist file for testing"""
    wordlist = tmp_path / "test_wordlist.txt"
    content = """www
api
mail
admin
dev
staging
test
beta
app
portal
dashboard
login
secure
cdn
static
assets
images
media
files
download"""
    wordlist.write_text(content)
    return str(wordlist)


@pytest.fixture
def mock_dns_response():
    """Create mock DNS response data"""
    from utils.dns_cache import DNSCacheEntry
    
    return DNSCacheEntry(
        subdomain="api.example.com",
        ipv4_addresses=["93.184.216.34"],
        ipv6_addresses=["2606:2800:220:1:248:1893:25c8:1946"],
        resolved=True,
    )


@pytest.fixture
def mock_scan_settings():
    """Create mock scan settings for testing"""
    from services.subdomain_scanner import ScanSettings
    
    return ScanSettings(
        connect_timeout=3.0,
        read_timeout=5.0,
        max_retries=2,
        timeout_retries=1,
        max_redirects=3,
        base_concurrency=10,
        min_concurrency=5,
        max_concurrency=20,
        consistency_mode=True,
    )
