"""
Helper utilities for Axiom.
"""

from datetime import datetime
from typing import Any, Optional
import json


def format_currency(amount: Optional[float], currency: str = "USD") -> str:
    """Format a currency amount."""
    if amount is None:
        return "N/A"
    if currency == "USD":
        return f"${amount:,.2f}"
    return f"{amount:,.2f} {currency}"


def format_datetime(dt: Optional[datetime], fmt: str = "%Y-%m-%d %H:%M") -> str:
    """Format a datetime object."""
    if dt is None:
        return "N/A"
    return dt.strftime(fmt)


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to a maximum length."""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def safe_json_dumps(obj: Any, **kwargs) -> str:
    """Safely serialize an object to JSON."""
    def default_serializer(o):
        if isinstance(o, datetime):
            return o.isoformat()
        if hasattr(o, "model_dump"):
            return o.model_dump()
        if hasattr(o, "__dict__"):
            return o.__dict__
        return str(o)
    
    kwargs.setdefault("default", default_serializer)
    kwargs.setdefault("indent", 2)
    return json.dumps(obj, **kwargs)


def extract_json_from_text(text: str, expected_keys: set | None = None) -> Optional[dict]:
    """Robustly extract the first valid top-level JSON object from LLM output.

    Handles:
    - Markdown fenced code blocks (```json … ```)
    - CoT reasoning text that contains stray curly braces
    - Multiple JSON fragments (picks the one with *expected_keys* if given)

    Args:
        text: Raw LLM output that may contain reasoning, markdown, etc.
        expected_keys: If provided, prefer a JSON object that contains at least
                       one of these keys.

    Returns:
        Parsed dict, or None if no valid JSON object was found.
    """
    import re as _re

    # 1. Try markdown code-fenced JSON first  (```json ... ``` or ``` ... ```)
    fence_pattern = _re.compile(r"```(?:json)?\s*\n?\s*(\{.*?\})\s*\n?\s*```", _re.DOTALL)
    for m in fence_pattern.finditer(text):
        try:
            obj = json.loads(m.group(1))
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            continue

    # 2. Brace-matching: walk the string and collect every top-level { … }
    candidates: list[str] = []
    depth = 0
    start = -1
    in_string = False
    escape = False
    for i, ch in enumerate(text):
        if escape:
            escape = False
            continue
        if ch == '\\' and in_string:
            escape = True
            continue
        if ch == '"' and not escape:
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch == '{':
            if depth == 0:
                start = i
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0 and start != -1:
                candidates.append(text[start:i + 1])
                start = -1

    # Pick the best candidate — prefer one that has our expected keys
    if expected_keys:
        for c in candidates:
            try:
                obj = json.loads(c)
                if isinstance(obj, dict) and expected_keys & obj.keys():
                    return obj
            except json.JSONDecodeError:
                continue

    # Fallback: return the first parseable dict candidate
    for c in candidates:
        try:
            obj = json.loads(c)
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            continue

    return None
