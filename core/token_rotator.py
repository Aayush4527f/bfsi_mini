"""
Thread-safe Round-Robin Token Rotator for production LLM workloads.

Distributes API calls across multiple tokens to avoid rate-limits
and maximise throughput.  Supports HuggingFace and Gemini token pools
independently.
"""

import logging
import threading
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class _TokenHealth:
    """Tracks per-token health so we can skip temporarily broken keys."""
    token: str
    index: int
    consecutive_failures: int = 0
    last_failure_ts: float = 0.0
    total_calls: int = 0
    total_failures: int = 0

    # After this many consecutive failures the token is temporarily
    # removed from rotation for `cooldown_seconds`.
    MAX_CONSECUTIVE_FAILURES: int = field(default=5, repr=False)
    COOLDOWN_SECONDS: float = field(default=120.0, repr=False)

    @property
    def is_healthy(self) -> bool:
        if self.consecutive_failures < self.MAX_CONSECUTIVE_FAILURES:
            return True
        # Allow retry after cooldown
        return (time.time() - self.last_failure_ts) >= self.COOLDOWN_SECONDS

    def record_success(self) -> None:
        self.total_calls += 1
        self.consecutive_failures = 0

    def record_failure(self) -> None:
        self.total_calls += 1
        self.total_failures += 1
        self.consecutive_failures += 1
        self.last_failure_ts = time.time()


class TokenRotator:
    """
    Round-robin rotator over a list of API tokens.

    Thread-safe: every call to `next()` atomically increments an
    internal counter and returns the next healthy token.

    Usage
    -----
    >>> rotator = TokenRotator(tokens=["tok_a", "tok_b", "tok_c"], provider="hf")
    >>> token = rotator.next()        # "tok_a"
    >>> token = rotator.next()        # "tok_b"
    >>> rotator.report_success(token)
    """

    def __init__(self, tokens: List[str], provider: str = "unknown") -> None:
        if not tokens:
            raise ValueError(f"[{provider}] TokenRotator requires at least one token.")

        self._provider = provider
        self._lock = threading.Lock()
        self._index = 0
        self._tokens: List[_TokenHealth] = [
            _TokenHealth(token=t, index=i) for i, t in enumerate(tokens)
        ]
        logger.info(
            "[%s] TokenRotator initialised with %d token(s)", provider, len(tokens)
        )

    # ── public API ────────────────────────────────────────────────

    def next(self) -> str:
        """Return the next healthy token in round-robin order.

        Raises ``RuntimeError`` if every token is currently unhealthy
        (all are in cooldown).
        """
        with self._lock:
            pool_size = len(self._tokens)
            # Try every slot once to find a healthy token
            for _ in range(pool_size):
                th = self._tokens[self._index % pool_size]
                self._index += 1
                if th.is_healthy:
                    masked = th.token[:6] + "..." + th.token[-4:] if len(th.token) > 12 else "***"
                    logger.debug(
                        "[%s] Serving token #%d (%s)  |  total_calls=%d",
                        self._provider,
                        th.index,
                        masked,
                        th.total_calls,
                    )
                    return th.token

            # All tokens unhealthy — force the next one anyway
            th = self._tokens[self._index % pool_size]
            self._index += 1
            logger.warning(
                "[%s] All tokens cooling down; forcing token #%d", self._provider, th.index
            )
            return th.token

    def report_success(self, token: str) -> None:
        """Record a successful API call for *token*."""
        with self._lock:
            for th in self._tokens:
                if th.token == token:
                    th.record_success()
                    return

    def report_failure(self, token: str) -> None:
        """Record a failed API call for *token*.

        After ``MAX_CONSECUTIVE_FAILURES`` the token enters cooldown.
        """
        with self._lock:
            for th in self._tokens:
                if th.token == token:
                    th.record_failure()
                    if th.consecutive_failures >= th.MAX_CONSECUTIVE_FAILURES:
                        logger.warning(
                            "[%s] Token #%d entered cooldown after %d consecutive failures",
                            self._provider,
                            th.index,
                            th.consecutive_failures,
                        )
                    return

    @property
    def pool_size(self) -> int:
        return len(self._tokens)

    def stats(self) -> List[Dict]:
        """Return per-token usage statistics (tokens are masked)."""
        with self._lock:
            return [
                {
                    "index": th.index,
                    "token_masked": th.token[:6] + "..." + th.token[-4:]
                    if len(th.token) > 12
                    else "***",
                    "total_calls": th.total_calls,
                    "total_failures": th.total_failures,
                    "consecutive_failures": th.consecutive_failures,
                    "healthy": th.is_healthy,
                }
                for th in self._tokens
            ]


# ── Module-level singletons ──────────────────────────────────────

_hf_rotator: Optional[TokenRotator] = None
_gemini_rotator: Optional[TokenRotator] = None
_init_lock = threading.Lock()


def _build_rotator(env_prefix: str, count: int, provider: str) -> Optional[TokenRotator]:
    """Build a rotator from environment variables like HF_TOKEN_1 … HF_TOKEN_4."""
    import os

    tokens: List[str] = []
    for i in range(1, count + 1):
        val = os.getenv(f"{env_prefix}_{i}", "").strip()
        if val:
            tokens.append(val)

    if not tokens:
        # Fall back to single-token env var (backward compat)
        fallback_key = env_prefix.replace("_POOL", "")  # HF_TOKEN_POOL → HF_TOKEN
        single = os.getenv(fallback_key, "").strip()
        if single:
            tokens.append(single)

    if tokens:
        return TokenRotator(tokens=tokens, provider=provider)
    return None


def get_hf_rotator() -> Optional[TokenRotator]:
    """Get or create the global HF token rotator (5 slots)."""
    global _hf_rotator
    if _hf_rotator is None:
        with _init_lock:
            if _hf_rotator is None:
                _hf_rotator = _build_rotator("HF_TOKEN_POOL", 5, provider="HuggingFace")
    return _hf_rotator


def get_gemini_rotator() -> Optional[TokenRotator]:
    """Get or create the global Gemini token rotator (5 slots)."""
    global _gemini_rotator
    if _gemini_rotator is None:
        with _init_lock:
            if _gemini_rotator is None:
                _gemini_rotator = _build_rotator(
                    "GEMINI_API_KEY_POOL", 5, provider="Gemini"
                )
    return _gemini_rotator


def reset_rotators() -> None:
    """Reset rotators (useful after settings/env change at runtime)."""
    global _hf_rotator, _gemini_rotator
    with _init_lock:
        _hf_rotator = None
        _gemini_rotator = None
