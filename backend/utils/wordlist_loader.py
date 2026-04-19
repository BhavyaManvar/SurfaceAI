"""
Wordlist Loader Utility
=======================
Loads and deduplicates endpoint path wordlists based on scan size.

NOTE: Scan sizes (small / medium / large) apply ONLY to endpoint path wordlists.
Subdomain scanning always uses its own dedicated wordlist
(backend/wordlists/subdomains-top1million-20000.txt) regardless of size.

Size -> Files mapping:
  small  => file/common.txt
  medium => file/raft-medium-files.txt
  large  => file/raft-medium-directories.txt  +  file/common.txt (merged + deduped)

Ordering: entries are deduplicated in stable file order, then sorted ascending
for fully deterministic output across runs.
"""

from pathlib import Path
from typing import Dict, List, Set

# `file/` directory lives at the project root (two levels above backend/utils/)
FILES_DIR = Path(__file__).resolve().parent.parent.parent / "file"

# Ordered list of filenames per size
WORDLIST_MAP: Dict[str, List[str]] = {
    "small":  ["common.txt"],
    "medium": ["raft-medium-files.txt"],
    "large":  ["raft-medium-directories.txt", "common.txt"],
}


def _stream_lines(path: Path):
    """Yield non-empty, non-comment stripped lines from a file."""
    if not path.exists():
        return
    with open(path, "r", encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                yield stripped


def load_paths(size: str) -> List[str]:
    """
    Load, normalize, deduplicate and sort endpoint paths for the given scan size.

    Args:
        size: One of "small", "medium", "large" (case-insensitive).
              Unrecognised values fall back to "small".

    Returns:
        Sorted, deduplicated list of path strings, each starting with "/".

    Normalisation rules applied to every raw entry:
      - Strip leading/trailing whitespace
      - Skip empty lines and lines starting with "#"
      - Ensure path starts with "/"
      - Deduplicate across all files for this size (stable insertion order
        across files, then ascending sort at the end)
    """
    size_key = size.lower() if size else "small"
    file_names = WORDLIST_MAP.get(size_key, WORDLIST_MAP["small"])

    seen: Set[str] = set()
    paths: List[str] = []

    for fname in file_names:
        for raw in _stream_lines(FILES_DIR / fname):
            normalized = raw if raw.startswith("/") else f"/{raw}"
            if normalized not in seen:
                seen.add(normalized)
                paths.append(normalized)

    paths.sort()
    return paths


def available_sizes() -> List[str]:
    """Return the list of supported size names."""
    return list(WORDLIST_MAP.keys())
