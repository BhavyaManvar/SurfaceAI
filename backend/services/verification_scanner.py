"""
Verification Scanner
====================
Inline rule-based verification of HTTP 200 endpoints against DATA.txt rules.

Usage
-----
Create one VerificationScanner per scan.  After the EndpointScanner finds a
200-OK URL, call:

    await verifier.check_endpoint(url, response_body, queue)

The verifier will:
  1. Match the URL path against every rule in DATA.txt.
  2. Evaluate the rule's RESPONSE_CHECKS expression against the body.
  3. Emit a ``verified_finding`` SSE event for each matching rule.
  4. Accumulate findings in ``self.findings`` for later persistence.
"""

import asyncio
from typing import Any, Dict, List, Set
from urllib.parse import urlparse

from utils.rule_parser import Rule, load_rules
from utils.check_evaluator import evaluate_checks


# ---------------------------------------------------------------------------
# Module-level rule cache (loaded once per process)
# ---------------------------------------------------------------------------

_RULES: List[Rule] = []


def _get_rules() -> List[Rule]:
    global _RULES
    if not _RULES:
        _RULES = load_rules()
        print(f"[VerificationScanner] Loaded {len(_RULES)} rules from DATA.txt")
    return _RULES


# ---------------------------------------------------------------------------
# VerificationScanner
# ---------------------------------------------------------------------------

class VerificationScanner:
    """
    Stateful verifier for a single scan session.

    Parameters
    ----------
    subdomain : Hostname context for this scanner instance.  Included in
                every emitted SSE event so the frontend and scoring engine
                can group findings by subdomain.
    """

    def __init__(self, subdomain: str = "") -> None:
        self.subdomain = subdomain
        self.rules: List[Rule] = _get_rules()
        self._seen: Set[str] = set()
        self.findings: List[Dict[str, Any]] = []

    async def check_endpoint(
        self,
        url: str,
        body: str,
        queue: asyncio.Queue,
        subdomain: str = "",
    ) -> None:
        """
        Check a single HTTP-200 endpoint against all matching rules.

        For each rule whose PATH matches the endpoint path AND whose
        RESPONSE_CHECKS evaluate to True, emit a ``verified_finding``
        SSE event and store the finding locally.

        Parameters
        ----------
        url       : Full URL that returned 200 OK.
        body      : Response body text (decoded with error replacement).
        queue     : SSE event queue for the current scan.
        subdomain : Hostname context (overrides self.subdomain when provided).
        """
        effective_subdomain = subdomain or self.subdomain
        path = urlparse(url).path

        for rule in self.rules:
            # Path must match exactly
            if rule.path != path:
                continue

            # Per-scan dedup: (url, rule_id)
            dedup_key = f"{url}|{rule.id}"
            if dedup_key in self._seen:
                continue

            # Evaluate RESPONSE_CHECKS safely
            if not evaluate_checks(rule.checks, body, status=200):
                continue

            self._seen.add(dedup_key)

            finding: Dict[str, Any] = {
                "endpoint": url,
                "status": 200,
                "finding": rule.finding,
                "rule_id": rule.id,
                "subdomain": effective_subdomain,
            }
            self.findings.append(finding)

            await queue.put({
                "type": "verified_finding",
                **finding,
            })
