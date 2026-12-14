from __future__ import annotations

from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
import time

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.db_models import InspectLog, Tenant

CST = timezone(timedelta(hours=8))


class SoftLimiter:
    """Dual-layer non-blocking soft limiter:
    1) Per-device signed ak_did daily limit & per-session limit (backed by SQL inspect_logs + in-memory ask counters)
    2) Per-IP budget lock (20 paid AI calls / hour / IP; 120 req/min flood protection on /resolve)
    Never blocks buyers with 429 or CAPTCHA — degrades smoothly to MANUAL_CS HTTP 200.
    """

    def __init__(self) -> None:
        self._session_asks: dict[str, int] = defaultdict(int)
        self._ip_paid_hits: dict[str, deque[float]] = defaultdict(deque)
        self._ip_resolve_hits: dict[str, deque[float]] = defaultdict(deque)

    def current_ym(self) -> str:
        return datetime.now(CST).strftime("%Y-%m")

    def allow_resolve_ip(self, ip: str) -> bool:
        now = time.time()
        q = self._ip_resolve_hits[ip]
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= 120:
            return False
        q.append(now)
        return True

    def _allow_paid_ip(self, ip: str) -> bool:
        now = time.time()
        q = self._ip_paid_hits[ip]
        while q and now - q[0] > 3600:
            q.popleft()
        if len(q) >= 20:
            return False
        q.append(now)
        return True

    async def consume_tenant_ai_quota(self, db: AsyncSession, tenant_id: str, cost_fen: int = 1) -> tuple[bool, Tenant | None]:
        """Lazy atomic cross-month quota reset (Beijing time natural month) + AI cost ledger accounting."""
        res = await db.execute(select(Tenant).where(Tenant.id == tenant_id))
        tenant = res.scalar_one_or_none()
        if not tenant:
            return False, None

        now_ym = self.current_ym()
        if tenant.quota_ym != now_ym:
            tenant.quota_ym = now_ym
            tenant.used_ai_count = 0

        if tenant.expires_at and tenant.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
            await db.commit()
            return False, tenant

        if tenant.used_ai_count >= tenant.monthly_ai_quota:
            await db.commit()
            return False, tenant

        tenant.used_ai_count += 1
        tenant.ai_cost_fen_total += cost_fen
        await db.commit()
        return True, tenant

    async def check_and_consume_ask(
        self,
        db: AsyncSession,
        *,
        sid: str,
        tenant_id: str,
        ip: str,
    ) -> tuple[bool, int]:
        if self._session_asks[sid] >= settings.max_session_asks:
            return False, 0
        if not self._allow_paid_ip(ip):
            return False, 0
        ok, _ = await self.consume_tenant_ai_quota(db, tenant_id, cost_fen=1)
        if not ok:
            return False, 0
        self._session_asks[sid] += 1
        return True, max(settings.max_session_asks - self._session_asks[sid], 0)

    async def check_inspect_eligibility(
        self,
        db: AsyncSession,
        *,
        sid: str,
        did_hash: str,
        tenant_id: str,
        ip: str,
    ) -> tuple[bool, int]:
        day_start = datetime.now(CST).replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
        res = await db.execute(
            select(InspectLog.id).where(
                InspectLog.device_fp_hash == did_hash,
                InspectLog.verdict != "MANUAL_EVIDENCE",
                InspectLog.created_at >= day_start,
            )
        )
        device_count = len(res.all())
        if device_count >= settings.max_session_inspects:
            return False, 0

        sess_res = await db.execute(
            select(InspectLog.id).where(
                InspectLog.session_id == sid,
                InspectLog.verdict != "MANUAL_EVIDENCE",
            )
        )
        sess_count = len(sess_res.all())
        if sess_count >= settings.max_session_inspects:
            return False, 0

        if not self._allow_paid_ip(ip):
            return False, 0

        ok, _ = await self.consume_tenant_ai_quota(db, tenant_id, cost_fen=2)
        if not ok:
            return False, 0

        remaining = max(settings.max_session_inspects - max(device_count, sess_count) - 1, 0)
        return True, remaining

    def reset(self) -> None:
        self._session_asks.clear()
        self._ip_paid_hits.clear()
        self._ip_resolve_hits.clear()


soft_limiter = SoftLimiter()
