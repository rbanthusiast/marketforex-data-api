import secrets
import time
from collections import defaultdict, deque

from fastapi import Header, HTTPException, Request, status

from app.config import settings


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    if not x_api_key or not secrets.compare_digest(x_api_key, settings.api_key):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or missing X-API-Key")


class RateLimiter:
    """In-memory sliding-window limiter per client IP.

    Good for a single instance; swap for Redis when running multiple replicas.
    """

    def __init__(self, limit: int, window_s: float = 60.0):
        self.limit, self.window = limit, window_s
        self.hits: dict[str, deque[float]] = defaultdict(deque)

    def __call__(self, request: Request) -> None:
        key = request.client.host if request.client else "unknown"
        now = time.monotonic()
        q = self.hits[key]
        while q and now - q[0] > self.window:
            q.popleft()
        if len(q) >= self.limit:
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Rate limit exceeded")
        q.append(now)


rate_limiter = RateLimiter(settings.rate_limit_per_minute)
