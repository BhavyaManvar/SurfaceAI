"""
Rule Parser
===========
Loads and parses DATA.txt rules for verification checks.

Rule format (pipe-separated):
  ID | METHOD | PATH | RESPONSE_CHECKS | FINDING | EVIDENCE_TEMPLATE
"""

from dataclasses import dataclass
from pathlib import Path
from typing import List


# DATA.txt lives in  <project_root>/file/DATA.txt
_DATA_TXT = Path(__file__).resolve().parent.parent.parent / "file" / "DATA.txt"


@dataclass
class Rule:
    id: str
    method: str
    path: str
    checks: str          # raw RESPONSE_CHECKS expression
    finding: str
    evidence: str


def load_rules() -> List[Rule]:
    """
    Parse DATA.txt and return a list of Rule objects.

    Skips the header line and any blank/malformed lines.
    """
    rules: List[Rule] = []

    if not _DATA_TXT.exists():
        print(f"[WARN] DATA.txt not found at {_DATA_TXT}")
        return rules

    with open(_DATA_TXT, encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            # Skip header row
            if line.startswith("ID"):
                continue

            parts = [p.strip() for p in line.split("|")]
            if len(parts) < 5:
                continue

            rules.append(Rule(
                id=parts[0],
                method=parts[1],
                path=parts[2],
                checks=parts[3],
                finding=parts[4],
                evidence=parts[5] if len(parts) > 5 else "",
            ))

    return rules
