"""
Check Evaluator
===============
Safely evaluates RESPONSE_CHECKS expressions from DATA.txt WITHOUT using eval().

Supported primitives:
  status==<N>
  body_contains("text")
  body_regex("pattern")
  body_magic("MAGIC")     — checks body starts with MAGIC
  body_len><N>            — checks len(body) > N

Supported operators (top-level only):
  &&   (AND, evaluated left-to-right)
  ||   (OR,  evaluated left-to-right)
  ()   grouping
"""

import re
from typing import Optional


def evaluate_checks(checks: str, body: str, status: int = 200) -> bool:
    """
    Evaluate a RESPONSE_CHECKS expression safely.

    Returns True if the conditions are satisfied, False otherwise.
    Never raises; on any parse error returns False.
    """
    try:
        return _eval_expr(checks.strip(), body, status)
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _eval_expr(expr: str, body: str, status: int) -> bool:
    expr = expr.strip()
    if not expr:
        return False

    # Try top-level OR first (lowest precedence)
    parts_or = _split_top_level(expr, "||")
    if len(parts_or) > 1:
        return any(_eval_expr(p.strip(), body, status) for p in parts_or)

    # Try top-level AND
    parts_and = _split_top_level(expr, "&&")
    if len(parts_and) > 1:
        return all(_eval_expr(p.strip(), body, status) for p in parts_and)

    # Strip matching outer parentheses
    if expr.startswith("(") and expr.endswith(")") and _paren_depth(expr[1:-1]) == 0:
        return _eval_expr(expr[1:-1].strip(), body, status)

    # ---- primitive checks ----

    # status==N
    if expr.startswith("status=="):
        try:
            val = int(expr[len("status=="):].strip())
            return status == val
        except ValueError:
            return False

    # body_contains("text")
    if expr.startswith("body_contains("):
        text = _extract_string_arg(expr, "body_contains")
        return text is not None and text in body

    # body_regex("pattern")
    if expr.startswith("body_regex("):
        pattern = _extract_string_arg(expr, "body_regex")
        if pattern is None:
            return False
        try:
            return bool(re.search(pattern, body, re.MULTILINE))
        except re.error:
            return False

    # body_magic("MAGIC") — body starts with the magic string
    if expr.startswith("body_magic("):
        magic = _extract_string_arg(expr, "body_magic")
        return magic is not None and body.startswith(magic)

    # body_len>N
    m = re.fullmatch(r"body_len\s*>\s*(\d+)", expr)
    if m:
        return len(body) > int(m.group(1))

    return False


def _split_top_level(expr: str, op: str) -> list:
    """
    Split expr on op, but only when at depth 0 (not inside parens or strings).
    """
    parts = []
    depth = 0
    in_str = False
    str_char = ""
    i = 0
    start = 0
    op_len = len(op)

    while i < len(expr):
        c = expr[i]

        if in_str:
            if c == str_char and (i == 0 or expr[i - 1] != "\\"):
                in_str = False
        elif c in ('"', "'"):
            in_str = True
            str_char = c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        elif depth == 0 and not in_str and expr[i : i + op_len] == op:
            parts.append(expr[start:i])
            i += op_len
            start = i
            continue

        i += 1

    parts.append(expr[start:])
    return parts


def _paren_depth(expr: str) -> int:
    """Return net parenthesis depth of expr (should be 0 for balanced)."""
    depth = 0
    in_str = False
    str_char = ""
    for i, c in enumerate(expr):
        if in_str:
            if c == str_char and (i == 0 or expr[i - 1] != "\\"):
                in_str = False
        elif c in ('"', "'"):
            in_str = True
            str_char = c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
    return depth


def _extract_string_arg(expr: str, func_name: str) -> Optional[str]:
    """
    Extract the first string argument from  func_name("arg")  or  func_name('arg').
    Returns the raw content between the quotes, or None if parsing fails.
    """
    prefix = f"{func_name}("
    if not expr.startswith(prefix):
        return None

    inner = expr[len(prefix):]
    # Strip trailing closing paren
    if inner.endswith(")"):
        inner = inner[:-1]
    inner = inner.strip()

    if len(inner) >= 2 and inner[0] in ('"', "'") and inner[-1] == inner[0]:
        return inner[1:-1]

    # Unquoted — return as-is (should not normally happen)
    return inner if inner else None
