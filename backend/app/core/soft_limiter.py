from __future__ import annotations

from collections import defaultdict, deque
import time

from fastapi import Request
from app.core import local_state
from app.core.config import settings


def get_client_ip(request: Request) -> str:
    real_ip = request.headers.get("x-real-ip", "").strip()
    if real_ip:
        return real_ip
    forwarded = request.headers.get("x-forwarded-for", "").strip()
    if forwarded:
        parts = [p.strip() for p in forwarded.split(",") if p.strip()]
        if parts:
            # Nginx appends $remote_addr at the end via $proxy_add_x_forwarded_for
            return parts[-1]
    if request.client and request.client.host:
        return request.client.host
    return "127.0.0.1"


class SoftLimiter:
    """In-memory sliding-window guard for AI budget lock and flood protection.

    - Paid AI calls: <= 20/hr/IP; exceeding smoothly degrades to local rule_fallback (HTTP 200).
    - Uploads & claims: <= 30/hr/IP flood protection.
    """

    def __init__(self) -> None:
        self._ai_hits: dict[str, deque[float]] = defaultdict(deque)
        self._upload_hits: dict[str, deque[float]] = defaultdict(deque)
        self._claim_hits: dict[str, deque[float]] = defaultdict(deque)

    def _allow_sliding(self, buckets: dict[str, deque[float]], key: str, limit: int, window_sec: int) -> bool:
        now = time.time()
        if len(buckets) > 500:
            stale = [
                k for k, dq in list(buckets.items())
                if not dq or (now - dq[-1] > window_sec)
            ]
            for k in stale:
                buckets.pop(k, None)
        q = buckets[key]
        while q and now - q[0] > window_sec:
            q.popleft()
        if len(q) >= limit:
            return False
        q.append(now)
        return True

    def allow_ai_live(self, ip: str, *, limit: int = 20, window_sec: int = 3600) -> bool:
        if settings.shared_rate_limits:
            return local_state.allow("ai", ip, limit, window_sec)
        return self._allow_sliding(self._ai_hits, ip, limit, window_sec)

    def allow_upload(self, ip: str, *, limit: int = 30, window_sec: int = 3600) -> bool:
        if settings.shared_rate_limits:
            return local_state.allow("upload", ip, limit, window_sec)
        return self._allow_sliding(self._upload_hits, ip, limit, window_sec)

    def allow_claim(self, ip: str, *, limit: int = 30, window_sec: int = 3600) -> bool:
        if settings.shared_rate_limits:
            return local_state.allow("claim", ip, limit, window_sec)
        return self._allow_sliding(self._claim_hits, ip, limit, window_sec)

    def reset(self) -> None:
        self._ai_hits.clear()
        self._upload_hits.clear()
        self._claim_hits.clear()


soft_limiter = SoftLimiter()
