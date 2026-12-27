"""
Shared Rate Limiter & Persistent Brute-Force Lockout Manager
Supports:
1. Redis (`REDIS_URL`) when available for multi-instance distributed rate limiting
2. Database (`rate_limit_buckets` table) as durable shared fallback across restarts & workers
3. In-memory fallback only if DB/Redis are unavailable during isolated initialization
"""

import asyncio
import os
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from time import time
from typing import Dict, Optional, Tuple

from fastapi import HTTPException

LIMITS: Dict[str, Tuple[int, int]] = {
    "auth": (10, 60),
    "login": (8, 60),
    "register": (5, 3600),
    "forgot_password": (5, 300),
    "reset_password": (8, 300),
    "verify_email": (12, 300),
    "pin": (10, 300),
    "mfa": (10, 300),
    "admin_login": (10, 300),
    "api": (100, 60),
    "policy_eval": (50, 60),
}


def _parse_dt(val) -> Optional[datetime]:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
    if isinstance(val, str):
        try:
            dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except Exception:
            return None
    return None


class RateLimiter:
    """Shared rate limiter & brute-force lockout store (Redis -> DB -> Memory)."""

    def __init__(self):
        self.requests: Dict[str, list] = defaultdict(list)
        self.lockouts: Dict[str, Tuple[int, float]] = {}
        self.cooldowns: Dict[str, float] = {}
        self.lock = asyncio.Lock()
        self._redis_client = None
        self._redis_checked = False

    async def _get_redis(self):
        if self._redis_checked:
            return self._redis_client
        self._redis_checked = True
        redis_url = (os.getenv("REDIS_URL") or "").strip()
        if not redis_url:
            return None
        try:
            import redis.asyncio as aioredis
            client = aioredis.from_url(redis_url, decode_responses=True, socket_connect_timeout=2)
            await client.ping()
            self._redis_client = client
        except Exception:
            self._redis_client = None
        return self._redis_client

    async def check_and_increment(
        self,
        key: str,
        max_requests: int = 100,
        window_seconds: int = 60,
        block_seconds: int = 0,
    ) -> Tuple[bool, int]:
        """
        Check whether `key` is within its quota and record 1 hit.
        Returns (allowed: bool, retry_after_seconds: int).
        """
        # 1. Distributed Redis backend
        redis_client = await self._get_redis()
        if redis_client is not None:
            try:
                block_key = f"rl:block:{key}"
                ttl_block = await redis_client.ttl(block_key)
                if ttl_block and int(ttl_block) > 0:
                    return False, int(ttl_block)

                cnt_key = f"rl:cnt:{key}"
                current = await redis_client.incr(cnt_key)
                if int(current) == 1:
                    await redis_client.expire(cnt_key, window_seconds)
                if int(current) > max_requests:
                    if block_seconds > 0:
                        await redis_client.setex(block_key, block_seconds, "1")
                        return False, block_seconds
                    ttl = await redis_client.ttl(cnt_key)
                    return False, max(1, int(ttl) if ttl and int(ttl) > 0 else window_seconds)
                return True, 0
            except Exception:
                pass

        # 2. Persistent DB shared backend
        try:
            from database import db_manager

            if db_manager._initialized:
                now = datetime.now(timezone.utc)
                async with db_manager.get_connection() as conn:
                    res = await conn.execute(
                        "SELECT request_count, window_start, blocked_until FROM rate_limit_buckets WHERE bucket_key = %s",
                        (key,),
                    )
                    row = await res.fetchone()
                    if row:
                        count = int(row[0] or 0)
                        w_start = _parse_dt(row[1]) or now
                        b_until = _parse_dt(row[2])

                        if b_until and b_until > now:
                            return False, max(1, int((b_until - now).total_seconds()))

                        if (now - w_start).total_seconds() >= window_seconds:
                            count = 1
                            w_start = now
                            b_until = None
                        else:
                            count += 1

                        allowed = count <= max_requests
                        if not allowed and block_seconds > 0:
                            b_until = now + timedelta(seconds=block_seconds)
                        retry_after = 0
                        if not allowed:
                            retry_after = (
                                max(1, int((b_until - now).total_seconds()))
                                if b_until and b_until > now
                                else max(1, int(window_seconds - (now - w_start).total_seconds()))
                            )

                        await conn.execute(
                            """UPDATE rate_limit_buckets
                               SET request_count = %s, window_start = %s, blocked_until = %s, updated_at = NOW()
                               WHERE bucket_key = %s""",
                            (count, w_start, b_until, key),
                        )
                        await conn.commit()
                        return allowed, retry_after
                    else:
                        await conn.execute(
                            """INSERT INTO rate_limit_buckets (bucket_key, request_count, window_start, blocked_until, updated_at)
                               VALUES (%s, 1, %s, NULL, NOW())""",
                            (key, now),
                        )
                        await conn.commit()
                        return True, 0
        except Exception:
            pass

        # 3. In-memory fallback
        async with self.lock:
            now_ts = time()
            self.requests[key] = [t for t in self.requests[key] if now_ts - t < window_seconds]
            if len(self.requests[key]) >= max_requests:
                oldest = self.requests[key][0]
                retry_after = max(1, int(window_seconds - (now_ts - oldest)))
                return False, retry_after
            self.requests[key].append(now_ts)
            return True, 0

    async def is_allowed(self, key: str, max_requests: int = 100, window_seconds: int = 60) -> bool:
        allowed, _ = await self.check_and_increment(key, max_requests=max_requests, window_seconds=window_seconds)
        return allowed

    async def get_lockout_remaining(self, key: str) -> int:
        """Return remaining lockout seconds for `key`, or 0 if not locked out."""
        lock_key = f"lockout:{key}"
        redis_client = await self._get_redis()
        if redis_client is not None:
            try:
                ttl = await redis_client.ttl(f"rl:block:{lock_key}")
                if ttl and int(ttl) > 0:
                    return int(ttl)
            except Exception:
                pass

        try:
            from database import db_manager

            if db_manager._initialized:
                now = datetime.now(timezone.utc)
                async with db_manager.get_connection() as conn:
                    res = await conn.execute(
                        "SELECT blocked_until FROM rate_limit_buckets WHERE bucket_key = %s",
                        (lock_key,),
                    )
                    row = await res.fetchone()
                    if row and row[0]:
                        b_until = _parse_dt(row[0])
                        if b_until and b_until > now:
                            return max(1, int((b_until - now).total_seconds()))
        except Exception:
            pass

        async with self.lock:
            fails, until_ts = self.lockouts.get(lock_key, (0, 0.0))
            now_ts = time()
            if until_ts > now_ts:
                return max(1, int(until_ts - now_ts))
        return 0

    async def record_failed_attempt(
        self,
        key: str,
        max_attempts: int = 5,
        lockout_seconds: int = 900,
    ) -> Tuple[int, int]:
        """Increment failure counter and engage persistent lockout upon reaching max_attempts."""
        lock_key = f"lockout:{key}"
        redis_client = await self._get_redis()
        if redis_client is not None:
            try:
                cnt_key = f"rl:fail:{lock_key}"
                attempts = int(await redis_client.incr(cnt_key))
                await redis_client.expire(cnt_key, lockout_seconds)
                if attempts >= max_attempts:
                    await redis_client.setex(f"rl:block:{lock_key}", lockout_seconds, "1")
                    return attempts, lockout_seconds
                return attempts, 0
            except Exception:
                pass

        try:
            from database import db_manager

            if db_manager._initialized:
                now = datetime.now(timezone.utc)
                async with db_manager.get_connection() as conn:
                    res = await conn.execute(
                        "SELECT request_count, blocked_until FROM rate_limit_buckets WHERE bucket_key = %s",
                        (lock_key,),
                    )
                    row = await res.fetchone()
                    attempts = 1
                    b_until = None
                    if row:
                        prev_block = _parse_dt(row[1])
                        if prev_block and prev_block <= now:
                            attempts = 1
                        else:
                            attempts = int(row[0] or 0) + 1
                        if attempts >= max_attempts:
                            b_until = now + timedelta(seconds=lockout_seconds)
                        await conn.execute(
                            """UPDATE rate_limit_buckets
                               SET request_count = %s, window_start = %s, blocked_until = %s, updated_at = NOW()
                               WHERE bucket_key = %s""",
                            (attempts, now, b_until, lock_key),
                        )
                    else:
                        if attempts >= max_attempts:
                            b_until = now + timedelta(seconds=lockout_seconds)
                        await conn.execute(
                            """INSERT INTO rate_limit_buckets (bucket_key, request_count, window_start, blocked_until, updated_at)
                               VALUES (%s, %s, %s, %s, NOW())""",
                            (lock_key, attempts, now, b_until),
                        )
                    await conn.commit()
                    rem = max(1, int((b_until - now).total_seconds())) if b_until and b_until > now else 0
                    return attempts, rem
        except Exception:
            pass

        async with self.lock:
            fails, until_ts = self.lockouts.get(lock_key, (0, 0.0))
            now_ts = time()
            if until_ts and until_ts <= now_ts:
                fails = 0
            fails += 1
            new_until = (now_ts + lockout_seconds) if fails >= max_attempts else 0.0
            self.lockouts[lock_key] = (fails, new_until)
            return fails, (lockout_seconds if new_until > now_ts else 0)

    async def clear_failed_attempts(self, key: str) -> None:
        lock_key = f"lockout:{key}"
        redis_client = await self._get_redis()
        if redis_client is not None:
            try:
                await redis_client.delete(f"rl:fail:{lock_key}", f"rl:block:{lock_key}")
            except Exception:
                pass

        try:
            from database import db_manager

            if db_manager._initialized:
                async with db_manager.get_connection() as conn:
                    await conn.execute("DELETE FROM rate_limit_buckets WHERE bucket_key = %s", (lock_key,))
                    await conn.commit()
        except Exception:
            pass

        async with self.lock:
            self.lockouts.pop(lock_key, None)

    async def get_cooldown_remaining(self, key: str) -> int:
        """Return remaining cooldown seconds for `key` without consuming or extending it."""
        redis_client = await self._get_redis()
        if redis_client is not None:
            try:
                ttl = await redis_client.ttl(f"rl:cd:{key}")
                return max(0, int(ttl)) if ttl and int(ttl) > 0 else 0
            except Exception:
                pass

        try:
            from database import db_manager

            if db_manager._initialized:
                now = datetime.now(timezone.utc)
                async with db_manager.get_connection() as conn:
                    res = await conn.execute(
                        "SELECT blocked_until FROM rate_limit_buckets WHERE bucket_key = %s",
                        (key,),
                    )
                    row = await res.fetchone()
                    if row and row[0]:
                        b_until = _parse_dt(row[0])
                        if b_until and b_until > now:
                            return max(1, int((b_until - now).total_seconds()))
                return 0
        except Exception:
            pass

        async with self.lock:
            remaining = self.cooldowns.get(key, 0.0) - time()
            return max(0, int(remaining)) if remaining > 0 else 0

    async def acquire_cooldown(self, key: str, seconds: int) -> Tuple[bool, int]:
        """Atomically reserve a cooldown slot. Returns (acquired, remaining_seconds)."""
        seconds = max(1, int(seconds))
        redis_client = await self._get_redis()
        if redis_client is not None:
            try:
                redis_key = f"rl:cd:{key}"
                acquired = await redis_client.set(redis_key, "1", nx=True, ex=seconds)
                if acquired:
                    return True, 0
                ttl = await redis_client.ttl(redis_key)
                return False, max(1, int(ttl) if ttl and int(ttl) > 0 else seconds)
            except Exception:
                pass

        try:
            from database import db_manager

            if db_manager._initialized:
                now = datetime.now(timezone.utc)
                until = now + timedelta(seconds=seconds)
                async with db_manager.get_connection() as conn:
                    updated = await conn.execute(
                        """UPDATE rate_limit_buckets
                           SET request_count = 1, window_start = %s, blocked_until = %s, updated_at = NOW()
                           WHERE bucket_key = %s AND (blocked_until IS NULL OR blocked_until <= %s)""",
                        (now, until, key, now),
                    )
                    if getattr(updated, "rowcount", 0) == 1:
                        await conn.commit()
                        return True, 0

                    inserted = await conn.execute(
                        """INSERT INTO rate_limit_buckets (bucket_key, request_count, window_start, blocked_until, updated_at)
                           VALUES (%s, 1, %s, %s, NOW())
                           ON CONFLICT (bucket_key) DO NOTHING""",
                        (key, now, until),
                    )
                    if getattr(inserted, "rowcount", 0) == 1:
                        await conn.commit()
                        return True, 0

                    res = await conn.execute(
                        "SELECT blocked_until FROM rate_limit_buckets WHERE bucket_key = %s",
                        (key,),
                    )
                    row = await res.fetchone()
                    await conn.commit()
                    if row and row[0]:
                        b_until = _parse_dt(row[0])
                        if b_until and b_until > now:
                            return False, max(1, int((b_until - now).total_seconds()))
                    return False, seconds
        except Exception:
            pass

        async with self.lock:
            now_ts = time()
            until_ts = self.cooldowns.get(key, 0.0)
            if until_ts > now_ts:
                return False, max(1, int(until_ts - now_ts))
            self.cooldowns[key] = now_ts + seconds
            return True, 0

    async def set_cooldown(self, key: str, seconds: int) -> None:
        """Start or refresh a cooldown for `key` (call only after the guarded action succeeds)."""
        seconds = max(1, int(seconds))
        redis_client = await self._get_redis()
        if redis_client is not None:
            try:
                await redis_client.set(f"rl:cd:{key}", "1", ex=seconds)
                return
            except Exception:
                pass

        try:
            from database import db_manager

            if db_manager._initialized:
                now = datetime.now(timezone.utc)
                until = now + timedelta(seconds=seconds)
                async with db_manager.get_connection() as conn:
                    updated = await conn.execute(
                        """UPDATE rate_limit_buckets
                           SET request_count = 1, window_start = %s, blocked_until = %s, updated_at = NOW()
                           WHERE bucket_key = %s""",
                        (now, until, key),
                    )
                    if getattr(updated, "rowcount", 0) != 1:
                        await conn.execute(
                            """INSERT INTO rate_limit_buckets (bucket_key, request_count, window_start, blocked_until, updated_at)
                               VALUES (%s, 1, %s, %s, NOW())
                               ON CONFLICT (bucket_key) DO UPDATE SET
                                   request_count = 1,
                                   window_start = excluded.window_start,
                                   blocked_until = excluded.blocked_until,
                                   updated_at = NOW()""",
                            (key, now, until),
                        )
                    await conn.commit()
                return
        except Exception:
            pass

        async with self.lock:
            self.cooldowns[key] = time() + seconds

    async def clear_cooldown(self, key: str) -> None:
        """Release a reserved cooldown/lock so a failed action can be retried immediately."""
        redis_client = await self._get_redis()
        if redis_client is not None:
            try:
                await redis_client.delete(f"rl:cd:{key}")
            except Exception:
                pass

        try:
            from database import db_manager

            if db_manager._initialized:
                async with db_manager.get_connection() as conn:
                    await conn.execute("DELETE FROM rate_limit_buckets WHERE bucket_key = %s", (key,))
                    await conn.commit()
        except Exception:
            pass

        async with self.lock:
            self.cooldowns.pop(key, None)


# Global rate limiter instance
rate_limiter = RateLimiter()


async def check_rate_limit(key: str, limit_type: str = "api") -> bool:
    """Check if request is within rate limits."""
    max_requests, window = LIMITS.get(limit_type, (100, 60))
    return await rate_limiter.is_allowed(key, max_requests, window)


async def enforce_rate_limit(
    key: str,
    limit_type: str = "api",
    max_requests: Optional[int] = None,
    window_seconds: Optional[int] = None,
    detail: Optional[str] = None,
) -> None:
    """Enforce rate limit and raise HTTP 429 with Retry-After when exceeded."""
    default_max, default_win = LIMITS.get(limit_type, (100, 60))
    limit_max = max_requests if max_requests is not None else default_max
    limit_win = window_seconds if window_seconds is not None else default_win
    allowed, retry_after = await rate_limiter.check_and_increment(key, max_requests=limit_max, window_seconds=limit_win)
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail=detail or f"Too many requests. Please try again in {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)},
        )
