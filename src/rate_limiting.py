from collections import defaultdict, deque
import threading
import time
from fastapi import Request

from .templates import templates


class RateLimitExceeded(Exception):
    pass


_lock = threading.Lock()
_buckets: dict[tuple[str, str], deque[float]] = defaultdict(deque)


def _get_client_ip(request: Request) -> str:
    xfwd = request.headers.get("X-Forwarded-For")
    if xfwd:
        return xfwd.split(",")[0].strip()
    return request.client.host if request.client else "0.0.0.0"


def rate_limit(max_requests: int, window_seconds: int = 3600):
    def dependency(request: Request):
        now = time.monotonic()
        cutoff = now - window_seconds
        key = (request.url.path, _get_client_ip(request))

        with _lock:
            timestamps = _buckets[key]
            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()

            if len(timestamps) >= max_requests:
                raise RateLimitExceeded()

            timestamps.append(now)

    return dependency


async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    messages = {
        "/shorten": "You can create at most 20 URLs per hour.",
        "/admin-stats": "You can view stats at most 60 times per hour.",
    }

    return templates.TemplateResponse(
        "rate_limit.html",
        {
            "request": request,
            "message": messages.get(request.url.path, "Too many requests."),
        },
        status_code=429,
    )