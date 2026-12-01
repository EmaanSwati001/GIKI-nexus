"""
Lightweight in-memory rate limiting for GIKI Nexus.

Sliding-window limits per client IP, grouped into buckets:
- "assistant": POST /api/v1/assistant/ask (each call may hit a paid LLM)
- "auth": POST /api/v1/auth/* (sign-in attempts)
- "write": any POST/PUT/PATCH/DELETE under /api/v1/teammates
           (also slows down ownership-key guessing)

This is per-process memory, which suits the single-server deployment this
project uses. Behind several workers or a load balancer, swap it for a shared
store such as Redis.
"""

import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional, Tuple

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from backend.app.core.config import settings

WINDOW_SECONDS = 60.0
WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


class SlidingWindowLimiter:
    """Thread-safe sliding-window counter keyed by (bucket, client)."""

    def __init__(self, window_seconds: float = WINDOW_SECONDS):
        self.window = window_seconds
        self._hits: Dict[Tuple[str, str], Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def hit(self, bucket: str, client: str, limit: int, now: Optional[float] = None) -> Optional[int]:
        """
        Record one request. Returns None if allowed, or the number of seconds
        to wait before retrying if the limit is exceeded.
        """
        now = time.monotonic() if now is None else now
        key = (bucket, client)
        with self._lock:
            hits = self._hits[key]
            cutoff = now - self.window
            while hits and hits[0] <= cutoff:
                hits.popleft()
            if len(hits) >= limit:
                return max(1, int(hits[0] + self.window - now) + 1)
            hits.append(now)
            return None

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


def bucket_for(method: str, path: str) -> Optional[Tuple[str, int]]:
    """Return (bucket name, per-minute limit) for a request, or None if unlimited."""
    prefix = settings.API_V1_PREFIX
    if method == "POST" and path == f"{prefix}/assistant/ask":
        return "assistant", settings.RATE_LIMIT_ASSISTANT_PER_MIN
    if method == "POST" and path.startswith(f"{prefix}/auth/"):
        return "auth", settings.RATE_LIMIT_AUTH_PER_MIN
    if method in WRITE_METHODS and path.startswith(f"{prefix}/teammates"):
        return "write", settings.RATE_LIMIT_WRITE_PER_MIN
    return None


limiter = SlidingWindowLimiter()


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if settings.RATE_LIMIT_ENABLED:
            match = bucket_for(request.method, request.url.path)
            if match:
                bucket, limit = match
                client = request.client.host if request.client else "unknown"
                retry_after = limiter.hit(bucket, client, limit)
                if retry_after is not None:
                    return JSONResponse(
                        status_code=429,
                        content={"detail": "Too many requests. Please wait a moment and try again."},
                        headers={"Retry-After": str(retry_after)},
                    )
        return await call_next(request)
