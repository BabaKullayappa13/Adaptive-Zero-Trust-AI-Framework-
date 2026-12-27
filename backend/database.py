"""
Universal Database Manager for Adaptive Zero Trust AI Framework
Supports both PostgreSQL (Neon / cloud) and local SQLite fallback for 100% zero-config execution.
"""

import os
import asyncio
import json
import uuid
import datetime
import re
import sqlite3
import threading
from typing import Optional, List, Dict, Any, Tuple, Union
from contextlib import asynccontextmanager

import sys
from urllib.parse import urlparse
from dotenv import load_dotenv, find_dotenv
from neon_network import resolve_host, classify_neon_error
from env_config import clean_env_value

# Load environment variables from .env (checks current directory and parent directories)
load_dotenv(find_dotenv())

if sys.platform == "win32":
    try:
        import asyncio
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    except Exception:
        pass

DATABASE_URL = next(
    (
        clean_env_value(os.getenv(name))
        for name in (
            "DATABASE_URL",
            "DATABASE_URL_3",
            "POSTGRES_URL",
            "POSTGRES_PRISMA_URL",
            "POSTGRES_URL_NON_POOLING",
        )
        if clean_env_value(os.getenv(name))
    ),
    None,
)

IS_POSTGRES = bool(DATABASE_URL and DATABASE_URL.startswith(("postgres://", "postgresql://")))

# SQLite database file path when not using PostgreSQL
SQLITE_DB_PATH = os.getenv("SQLITE_DB_PATH", os.path.join(os.path.dirname(__file__), "zero_trust.db"))


class DatabaseConnection:
    """Unified interface wrapping PostgreSQL or SQLite async connection"""

    def __init__(self, raw_conn, is_postgres: bool = True):
        self.raw_conn = raw_conn
        self.is_postgres = is_postgres

    def _convert_query(self, query: str) -> str:
        """Convert PostgreSQL syntax/placeholders to SQLite if running in SQLite mode or vice versa"""
        if self.is_postgres:
            converted = re.sub(r"is_active\s*=\s*1\b", "is_active = TRUE", query, flags=re.IGNORECASE)
            converted = re.sub(r"is_active\s*=\s*0\b", "is_active = FALSE", converted, flags=re.IGNORECASE)
            converted = re.sub(r"step_up_required\s*=\s*1\b", "step_up_required = TRUE", converted, flags=re.IGNORECASE)
            converted = re.sub(r"step_up_required\s*=\s*0\b", "step_up_required = FALSE", converted, flags=re.IGNORECASE)
            converted = re.sub(r"mfa_enabled\s*=\s*1\b", "mfa_enabled = TRUE", converted, flags=re.IGNORECASE)
            converted = re.sub(r"mfa_enabled\s*=\s*0\b", "mfa_enabled = FALSE", converted, flags=re.IGNORECASE)
            return converted
        
        # In SQLite, replace %s with ?
        converted = query.replace("%s", "?")
        # Replace TRUE/FALSE literals with 1/0
        converted = re.sub(r"\bTRUE\b", "1", converted, flags=re.IGNORECASE)
        converted = re.sub(r"\bFALSE\b", "0", converted, flags=re.IGNORECASE)
        # Replace INTERVAL expressions BEFORE converting NOW() so both NOW() and CURRENT_TIMESTAMP match
        def _interval_repl(match: re.Match) -> str:
            sign = "+" if match.group(1) == "+" else "-"
            amount = match.group(2)
            unit = match.group(3).lower()
            if not unit.endswith("s"):
                unit += "s"
            return f"datetime('now', '{sign}{amount} {unit}')"

        converted = re.sub(
            r"(?:NOW\(\)|CURRENT_TIMESTAMP)\s*([+-])\s*INTERVAL\s*'(\d+)\s*(seconds?|minutes?|hours?|days?)'",
            _interval_repl,
            converted,
            flags=re.IGNORECASE,
        )
        # Replace remaining NOW() with CURRENT_TIMESTAMP
        converted = re.sub(r"\bNOW\(\)", "CURRENT_TIMESTAMP", converted, flags=re.IGNORECASE)
        # Remove JSON cast like '{}'::jsonb or %s::jsonb
        converted = re.sub(r"::jsonb?", "", converted)
        return converted

    def _convert_params(self, params: Optional[Union[Tuple, List]]) -> Optional[Tuple]:
        if not params:
            return ()
        processed = []
        for p in params:
            if isinstance(p, (dict, list)):
                processed.append(json.dumps(p))
            elif isinstance(p, uuid.UUID):
                processed.append(str(p))
            elif isinstance(p, datetime.datetime):
                processed.append(p.isoformat() if not self.is_postgres else p)
            elif isinstance(p, bool):
                processed.append(p if self.is_postgres else (1 if p else 0))
            else:
                if hasattr(p, "obj"):
                    processed.append(json.dumps(p.obj))
                else:
                    processed.append(p)
        return tuple(processed)

    def _convert_query_postgres(self, query: str) -> str:
        """Normalize boolean comparisons for PostgreSQL to prevent operator does not exist: boolean = integer"""
        converted = re.sub(r"\bis_active\s*=\s*1\b", "is_active = TRUE", query, flags=re.IGNORECASE)
        converted = re.sub(r"\bis_active\s*=\s*0\b", "is_active = FALSE", converted, flags=re.IGNORECASE)
        converted = re.sub(r"\bemail_verified\s*=\s*1\b", "email_verified = TRUE", converted, flags=re.IGNORECASE)
        converted = re.sub(r"\bemail_verified\s*=\s*0\b", "email_verified = FALSE", converted, flags=re.IGNORECASE)
        converted = re.sub(r"\bsecure_pin_configured\s*=\s*1\b", "secure_pin_configured = TRUE", converted, flags=re.IGNORECASE)
        converted = re.sub(r"\bsecure_pin_configured\s*=\s*0\b", "secure_pin_configured = FALSE", converted, flags=re.IGNORECASE)
        return converted

    async def execute(self, query: str, params: Optional[Union[Tuple, List]] = None):
        """Execute a query and return a cursor with fetch methods"""
        converted_query = self._convert_query(query)
        converted_params = self._convert_params(params)

        if self.is_postgres:
            pg_query = self._convert_query_postgres(query)
            cursor = await self.raw_conn.execute(pg_query, converted_params)
            return cursor
        else:
            if not converted_params:
                try:
                    cursor = await self.raw_conn.execute(converted_query)
                    return SQLiteCursorWrapper(cursor)
                except sqlite3.ProgrammingError as e:
                    if "You can only execute one statement at a time" in str(e):
                        cursor = await self.raw_conn.executescript(converted_query)
                        return SQLiteCursorWrapper(cursor)
                    raise
            else:
                cursor = await self.raw_conn.execute(converted_query, converted_params)
                return SQLiteCursorWrapper(cursor)

    async def executescript(self, script: str):
        """Execute multiple SQL statements in a script across PostgreSQL or SQLite"""
        converted_script = self._convert_query(script)
        if self.is_postgres:
            pg_query = self._convert_query_postgres(script)
            cursor = await self.raw_conn.execute(pg_query)
            return cursor
        else:
            cursor = await self.raw_conn.executescript(converted_script)
            return SQLiteCursorWrapper(cursor)

    async def commit(self):
        await self.raw_conn.commit()

    async def rollback(self):
        await self.raw_conn.rollback()


class SQLiteCursorWrapper:
    """Wraps an aiosqlite cursor to mimic psycopg cursor fetch operations"""

    def __init__(self, cursor):
        self.cursor = cursor

    async def fetchone(self):
        row = await self.cursor.fetchone()
        if row is None:
            return None
        return list(row)

    async def fetchall(self):
        rows = await self.cursor.fetchall()
        return [list(r) for r in rows]

    @property
    def rowcount(self):
        return self.cursor.rowcount

    @property
    def lastrowid(self):
        return self.cursor.lastrowid


class _ThreadPsycopgCursor:
    """Async wrapper around sync psycopg.Cursor for Windows ProactorEventLoop compatibility."""

    def __init__(self, cursor, lock: threading.Lock):
        self._cursor = cursor
        self._lock = lock

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def execute(self, query: str, params=None):
        def _run():
            with self._lock:
                self._cursor.execute(query, params)
        await asyncio.to_thread(_run)
        return self

    async def fetchone(self):
        def _run():
            with self._lock:
                return self._cursor.fetchone()
        return await asyncio.to_thread(_run)

    async def fetchall(self):
        def _run():
            with self._lock:
                return self._cursor.fetchall()
        return await asyncio.to_thread(_run)

    async def close(self):
        def _run():
            with self._lock:
                self._cursor.close()
        await asyncio.to_thread(_run)

    @property
    def rowcount(self):
        return self._cursor.rowcount


class _ThreadPsycopgConn:
    """Async wrapper around sync psycopg.Connection when running under Windows ProactorEventLoop."""

    def __init__(self, sync_conn):
        self._conn = sync_conn
        self._lock = threading.Lock()

    async def execute(self, query: str, params=None):
        def _run():
            with self._lock:
                return self._conn.execute(query, params)
        cur = await asyncio.to_thread(_run)
        return _ThreadPsycopgCursor(cur, self._lock)

    def cursor(self):
        return _ThreadPsycopgCursor(self._conn.cursor(), self._lock)

    async def commit(self):
        def _run():
            with self._lock:
                self._conn.commit()
        await asyncio.to_thread(_run)

    async def rollback(self):
        def _run():
            with self._lock:
                self._conn.rollback()
        await asyncio.to_thread(_run)

    async def close(self):
        def _run():
            with self._lock:
                self._conn.close()
        await asyncio.to_thread(_run)

    @property
    def broken(self):
        return getattr(self._conn, "broken", False)

    @property
    def closed(self):
        return getattr(self._conn, "closed", False)


def _is_proactor_loop() -> bool:
    try:
        proactor_cls = getattr(asyncio, "ProactorEventLoop", None)
        if proactor_cls is None:
            return False
        return isinstance(asyncio.get_running_loop(), proactor_cls)
    except RuntimeError:
        return False


class DatabaseManager:
    """Manages pool/connections and schema initialization with zero-leak async queue"""

    def __init__(self):
        self.is_postgres = IS_POSTGRES
        self._pool_queue: Optional[asyncio.Queue] = None
        self._max_size = int(os.getenv("DB_POOL_MAX_SIZE", "10"))
        self._initialized = False
        self._initializing = False
        self._pg_dns_source: Optional[str] = None
        self._pg_last_error: Optional[Dict[str, str]] = None
        if self.is_postgres and DATABASE_URL:
            if any(h in DATABASE_URL for h in ("neon.tech", "neon.database")) and "sslmode=" not in DATABASE_URL:
                self._conn_url = DATABASE_URL + ("&sslmode=require" if "?" in DATABASE_URL else "?sslmode=require")
            else:
                self._conn_url = DATABASE_URL
        else:
            self._conn_url = None

    async def _create_pg_connection(self):
        """Create a single healthy psycopg connection with DoH hostaddr fallback and ProactorEventLoop compatibility."""
        import psycopg
        use_thread_sync = _is_proactor_loop()

        async def _connect(**extra_kwargs):
            if use_thread_sync:
                sync_conn = await asyncio.to_thread(
                    psycopg.connect,
                    self._conn_url,
                    connect_timeout=15,
                    autocommit=True,
                    **extra_kwargs,
                )
                return _ThreadPsycopgConn(sync_conn)
            return await psycopg.AsyncConnection.connect(
                self._conn_url,
                connect_timeout=15,
                autocommit=True,
                **extra_kwargs,
            )

        try:
            conn = await _connect()
            self._pg_dns_source = self._pg_dns_source or "system_dns"
            self._pg_last_error = None
            return conn
        except Exception as exc:
            low = str(exc).lower()
            is_dns_err = "11001" in low or "getaddrinfo" in low or "name or service not known" in low or "could not translate host name" in low
            if is_dns_err and self._conn_url:
                parsed = urlparse(self._conn_url)
                host = parsed.hostname
                port = parsed.port or 5432
                if host:
                    resolved_ip, dns_source = resolve_host(host, port, force_refresh=True)
                    self._pg_dns_source = dns_source
                    conn = await _connect(hostaddr=resolved_ip)
                    self._pg_last_error = None
                    return conn
            self._pg_last_error = classify_neon_error(exc, self._conn_url or "")
            raise

    async def initialize(self):
        """Initialize database connection pool and schema"""
        if self._initialized or self._initializing:
            return
        self._initializing = True
        try:
            if self.is_postgres and DATABASE_URL:
                try:
                    import psycopg
                    if any(h in DATABASE_URL for h in ("neon.tech", "neon.database")) and "sslmode=" not in DATABASE_URL:
                        self._conn_url = DATABASE_URL + ("&sslmode=require" if "?" in DATABASE_URL else "?sslmode=require")
                    else:
                        self._conn_url = DATABASE_URL

                    # Test initial connection
                    test_conn = await self._create_pg_connection()
                    async with test_conn.cursor() as cur:
                        await cur.execute("SELECT 1;")
                    
                    self._pool_queue = asyncio.Queue(maxsize=self._max_size)
                    await self._pool_queue.put(test_conn)
                    print(f"[Database] Connected to PostgreSQL (Neon Cloud) successfully (dns={self._pg_dns_source or 'system_dns'}).")
                except Exception as e:
                    self._pg_last_error = classify_neon_error(e, self._conn_url or "")
                    env = (os.getenv("ENVIRONMENT") or os.getenv("APP_ENV") or "development").strip().lower()
                    if env in ("production", "prod"):
                        raise RuntimeError(f"[Database] FATAL: PostgreSQL connection failed in production ({self._pg_last_error['message']}). Failing closed.")
                    print(f"[Database] PostgreSQL connection failed ({self._pg_last_error['category']}: {e}). Falling back to local SQLite.")
                    self.is_postgres = False

            if not self.is_postgres:
                env = (os.getenv("ENVIRONMENT") or os.getenv("APP_ENV") or "development").strip().lower()
                if env in ("production", "prod"):
                    raise RuntimeError("[Database] FATAL: Local SQLite database cannot be used in production. PostgreSQL is required.")
                import aiosqlite
                os.makedirs(os.path.dirname(os.path.abspath(SQLITE_DB_PATH)), exist_ok=True)
                print(f"[Database] Using SQLite at: {SQLITE_DB_PATH}")

            # Run schema migrations / table setup
            await self._ensure_tables()
        finally:
            self._initializing = False

    async def close(self):
        """Close all connections in pool"""
        if self.is_postgres and self._pool_queue:
            while not self._pool_queue.empty():
                try:
                    conn = self._pool_queue.get_nowait()
                    await conn.close()
                except Exception:
                    pass

    @asynccontextmanager
    async def get_connection(self):
        """Context manager for acquiring and returning a database connection"""
        if not self._initialized and not self._initializing:
            await self.initialize()
        if self.is_postgres and self._conn_url:
            raw_conn = None
            try:
                if self._pool_queue and not self._pool_queue.empty():
                    raw_conn = self._pool_queue.get_nowait()
                
                if raw_conn:
                    try:
                        # Validate live connection quickly (handles stale Neon sockets without 20s TCP hang)
                        await asyncio.wait_for(raw_conn.execute("SELECT 1"), timeout=3.0)
                    except Exception:
                        try:
                            await raw_conn.close()
                        except Exception:
                            pass
                        raw_conn = None

                if not raw_conn or getattr(raw_conn, 'broken', False) or getattr(raw_conn, 'closed', False):
                    raw_conn = await self._create_pg_connection()

                yield DatabaseConnection(raw_conn, is_postgres=True)

                if self._pool_queue and not self._pool_queue.full() and not getattr(raw_conn, 'broken', False) and not raw_conn.closed:
                    self._pool_queue.put_nowait(raw_conn)
                else:
                    await raw_conn.close()
            except Exception as e:
                if raw_conn and not getattr(raw_conn, 'closed', False):
                    try:
                        await raw_conn.close()
                    except Exception:
                        pass
                raise e
        else:
            import aiosqlite
            async with aiosqlite.connect(SQLITE_DB_PATH, timeout=30.0) as raw_conn:
                raw_conn.row_factory = aiosqlite.Row
                await raw_conn.execute("PRAGMA journal_mode=WAL;")
                await raw_conn.execute("PRAGMA busy_timeout=15000;")
                yield DatabaseConnection(raw_conn, is_postgres=False)

    async def check_health(self) -> Dict[str, Any]:
        """Safe database health check without leaking credentials"""
        raw_url = os.getenv("DATABASE_URL")
        if not raw_url or not raw_url.strip():
            return {
                "status": "unhealthy",
                "database": "DATABASE_URL missing",
                "connected": False,
                "error_category": "unconfigured",
            }
        try:
            async with self.get_connection() as conn:
                cur = await conn.execute("SELECT 1;")
                await cur.fetchone()
            return {
                "status": "healthy",
                "database": "connected",
                "engine": "postgresql" if self.is_postgres else "sqlite",
                "dns_source": self._pg_dns_source if self.is_postgres else "local",
                "fallback_reason": self._pg_last_error.get("category") if (not self.is_postgres and self._pg_last_error) else None,
                "connected": True,
            }
        except Exception as e:
            diag = classify_neon_error(e, self._conn_url or "")
            return {
                "status": "unhealthy",
                "database": diag["message"],
                "error_category": diag["category"],
                "dns_source": self._pg_dns_source,
                "connected": False,
            }

    async def _ensure_tables(self):
        """Create all required tables, indexes, and initial records"""
        if getattr(self, "_initialized", False):
            return

        async with self.get_connection() as conn:
            if self.is_postgres:
                await conn.execute("""
                    CREATE EXTENSION IF NOT EXISTS pgcrypto;
                    
                    CREATE TABLE IF NOT EXISTS users (
                        id UUID PRIMARY KEY,
                        email VARCHAR(320) NOT NULL UNIQUE,
                        password_hash TEXT NOT NULL,
                        pin_hash TEXT,
                        pin_failed_attempts INTEGER DEFAULT 0,
                        pin_locked_until TIMESTAMPTZ,
                        name VARCHAR(255),
                        mfa_enabled BOOLEAN NOT NULL DEFAULT FALSE,
                        mfa_secret TEXT,
                        secure_pin_configured BOOLEAN DEFAULT FALSE,
                        pin_created_at TIMESTAMPTZ DEFAULT NOW(),
                        pin_updated_at TIMESTAMPTZ DEFAULT NOW(),
                        email_verified BOOLEAN DEFAULT TRUE,
                        email_verified_at TIMESTAMPTZ,
                        last_login TIMESTAMPTZ,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS email_verification_tokens (
                        id SERIAL PRIMARY KEY,
                        user_id UUID REFERENCES users(id) ON DELETE CASCADE,
                        email VARCHAR(320) NOT NULL,
                        token_hash TEXT NOT NULL,
                        verification_code VARCHAR(10),
                        expires_at TIMESTAMPTZ NOT NULL,
                        verified_at TIMESTAMPTZ,
                        created_at TIMESTAMPTZ DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS pin_reset_tokens (
                        id SERIAL PRIMARY KEY,
                        user_id UUID REFERENCES users(id) ON DELETE CASCADE,
                        email VARCHAR(320) NOT NULL,
                        token_hash TEXT NOT NULL,
                        recovery_code TEXT,
                        purpose VARCHAR(64) NOT NULL DEFAULT 'SECURE_PIN_RESET',
                        otp_hash TEXT,
                        attempts INTEGER NOT NULL DEFAULT 0,
                        verified_at TIMESTAMPTZ,
                        expires_at TIMESTAMPTZ NOT NULL,
                        used_at TIMESTAMPTZ,
                        created_at TIMESTAMPTZ DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS password_reset_tokens (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                        token_hash TEXT NOT NULL UNIQUE,
                        expires_at TIMESTAMPTZ NOT NULL,
                        used_at TIMESTAMPTZ,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );

                    DROP TABLE IF EXISTS captcha_challenges;
                    DROP TABLE IF EXISTS otp_challenges;

                    CREATE TABLE IF NOT EXISTS auth_sessions (
                        id UUID PRIMARY KEY,
                        user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                        token_hash TEXT NOT NULL,
                        ip_address VARCHAR(100),
                        user_agent TEXT,
                        expires_at TIMESTAMPTZ NOT NULL,
                        revoked_at TIMESTAMPTZ,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS user_devices (
                        id SERIAL PRIMARY KEY,
                        user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                        device_fingerprint VARCHAR(255),
                        device_name VARCHAR(255),
                        browser_name VARCHAR(100),
                        browser_version VARCHAR(100),
                        os_name VARCHAR(100),
                        os_version VARCHAR(100),
                        screen_resolution VARCHAR(50),
                        language_setting VARCHAR(20),
                        timezone VARCHAR(100),
                        is_trusted BOOLEAN DEFAULT FALSE,
                        trust_score FLOAT DEFAULT 50,
                        last_seen TIMESTAMPTZ,
                        created_at TIMESTAMPTZ DEFAULT NOW(),
                        updated_at TIMESTAMPTZ DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS user_sessions (
                        id SERIAL PRIMARY KEY,
                        user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                        session_token VARCHAR(500) NOT NULL UNIQUE,
                        device_id INTEGER REFERENCES user_devices(id) ON DELETE CASCADE,
                        ip_address VARCHAR(100),
                        country VARCHAR(100),
                        state_region VARCHAR(100),
                        city VARCHAR(100),
                        latitude DECIMAL(10, 8),
                        longitude DECIMAL(11, 8),
                        vpn_detected BOOLEAN DEFAULT FALSE,
                        trust_score FLOAT DEFAULT 50,
                        risk_score FLOAT DEFAULT 50,
                        is_active BOOLEAN DEFAULT TRUE,
                        step_up_required BOOLEAN DEFAULT FALSE,
                        last_activity TIMESTAMPTZ,
                        created_at TIMESTAMPTZ DEFAULT NOW(),
                        expires_at TIMESTAMPTZ
                    );

                    CREATE TABLE IF NOT EXISTS behavioral_patterns (
                        id SERIAL PRIMARY KEY,
                        user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                        session_id INTEGER REFERENCES user_sessions(id) ON DELETE CASCADE,
                        keystroke_speed_avg FLOAT DEFAULT 0,
                        keystroke_speed_variance FLOAT DEFAULT 0,
                        mouse_speed_avg FLOAT DEFAULT 0,
                        mouse_distance_traveled FLOAT DEFAULT 0,
                        click_frequency INTEGER DEFAULT 0,
                        scroll_events INTEGER DEFAULT 0,
                        navigation_count INTEGER DEFAULT 0,
                        time_on_page_avg FLOAT DEFAULT 0,
                        idle_time_seconds INTEGER DEFAULT 0,
                        behavior_score FLOAT DEFAULT 50,
                        pattern_anomaly_detected BOOLEAN DEFAULT FALSE,
                        created_at TIMESTAMPTZ DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS login_history (
                        id SERIAL PRIMARY KEY,
                        user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                        ip_address VARCHAR(100),
                        device_id INTEGER,
                        success BOOLEAN,
                        failure_reason VARCHAR(255),
                        login_time TIMESTAMPTZ DEFAULT NOW(),
                        login_method VARCHAR(50)
                    );

                    CREATE TABLE IF NOT EXISTS audit_logs (
                        id UUID PRIMARY KEY,
                        user_id UUID REFERENCES users(id) ON DELETE SET NULL,
                        action_type VARCHAR(100) NOT NULL,
                        resource_type VARCHAR(100),
                        resource_id VARCHAR(255),
                        details JSONB,
                        status VARCHAR(50),
                        risk_level VARCHAR(50),
                        trust_level VARCHAR(50),
                        ip_address VARCHAR(100),
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS trust_score_history (
                        id SERIAL PRIMARY KEY,
                        user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                        session_id INTEGER REFERENCES user_sessions(id) ON DELETE CASCADE,
                        trust_score FLOAT NOT NULL,
                        contributing_factors JSONB NOT NULL DEFAULT '{}'::jsonb,
                        calculated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS risk_score_history (
                        id SERIAL PRIMARY KEY,
                        user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                        session_id INTEGER REFERENCES user_sessions(id) ON DELETE CASCADE,
                        risk_score FLOAT NOT NULL,
                        risk_level VARCHAR(50) NOT NULL,
                        risk_factors JSONB NOT NULL DEFAULT '{}'::jsonb,
                        calculated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS policy_decisions (
                        id SERIAL PRIMARY KEY,
                        user_id UUID REFERENCES users(id) ON DELETE CASCADE,
                        session_id INTEGER,
                        decision VARCHAR(50) NOT NULL,
                        trust_score FLOAT,
                        risk_score FLOAT,
                        reason TEXT,
                        action_required VARCHAR(100),
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS trust_policies (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(255) NOT NULL,
                        description TEXT,
                        policy_type VARCHAR(100),
                        priority INTEGER DEFAULT 10,
                        enabled BOOLEAN DEFAULT TRUE,
                        created_by VARCHAR(255),
                        created_at TIMESTAMPTZ DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS policy_rules (
                        id SERIAL PRIMARY KEY,
                        policy_id INTEGER REFERENCES trust_policies(id) ON DELETE CASCADE,
                        rule_name VARCHAR(255) NOT NULL,
                        condition_type VARCHAR(100) NOT NULL,
                        condition_value TEXT NOT NULL,
                        action VARCHAR(100) NOT NULL,
                        severity VARCHAR(50) NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS policy_evaluations (
                        id SERIAL PRIMARY KEY,
                        user_id UUID REFERENCES users(id) ON DELETE CASCADE,
                        policy_id INTEGER REFERENCES trust_policies(id) ON DELETE CASCADE,
                        trust_score FLOAT,
                        decision VARCHAR(50),
                        evaluated_at TIMESTAMPTZ DEFAULT NOW(),
                        reason TEXT
                    );

                    CREATE TABLE IF NOT EXISTS federated_rounds (
                        id SERIAL PRIMARY KEY,
                        round_number INTEGER NOT NULL,
                        model_version VARCHAR(100) NOT NULL,
                        target_accuracy FLOAT DEFAULT 0.95,
                        minimum_participants INTEGER DEFAULT 2,
                        status VARCHAR(50) DEFAULT 'pending',
                        created_at TIMESTAMPTZ DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS federated_participants (
                        id SERIAL PRIMARY KEY,
                        round_id INTEGER REFERENCES federated_rounds(id) ON DELETE CASCADE,
                        org_id VARCHAR(100) NOT NULL,
                        local_accuracy FLOAT,
                        local_loss FLOAT,
                        data_samples_count INTEGER,
                        uploaded_at TIMESTAMPTZ,
                        created_at TIMESTAMPTZ DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS federated_models (
                        id SERIAL PRIMARY KEY,
                        round_id INTEGER REFERENCES federated_rounds(id) ON DELETE CASCADE,
                        round_number INTEGER,
                        model_version VARCHAR(100),
                        participating_clients INTEGER,
                        version VARCHAR(100) NOT NULL,
                        global_accuracy FLOAT NOT NULL,
                        global_loss FLOAT NOT NULL,
                        aggregated_at TIMESTAMPTZ DEFAULT NOW(),
                        model_type VARCHAR(50) DEFAULT 'fedavg'
                    );

                    CREATE TABLE IF NOT EXISTS cloud_configurations (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(255) NOT NULL,
                        cloud_type VARCHAR(50) NOT NULL,
                        provider VARCHAR(100) NOT NULL,
                        region VARCHAR(100) NOT NULL,
                        endpoint VARCHAR(500) NOT NULL,
                        api_key_encrypted TEXT,
                        is_primary BOOLEAN DEFAULT FALSE,
                        status VARCHAR(50) DEFAULT 'active',
                        created_at TIMESTAMPTZ DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS cloud_sync_logs (
                        id SERIAL PRIMARY KEY,
                        cloud_id INTEGER REFERENCES cloud_configurations(id) ON DELETE CASCADE,
                        sync_type VARCHAR(100),
                        status VARCHAR(50),
                        records_synced INTEGER,
                        duration_ms FLOAT,
                        last_synced_at TIMESTAMPTZ,
                        created_at TIMESTAMPTZ DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS cloud_health_metrics (
                        id SERIAL PRIMARY KEY,
                        cloud_id INTEGER REFERENCES cloud_configurations(id) ON DELETE CASCADE,
                        latency_ms FLOAT,
                        availability_percent FLOAT,
                        throughput_mbps FLOAT,
                        error_rate FLOAT,
                        last_check_at TIMESTAMPTZ,
                        created_at TIMESTAMPTZ DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS performance_metrics (
                        id SERIAL PRIMARY KEY,
                        operation_type VARCHAR(100) NOT NULL,
                        duration_ms FLOAT NOT NULL,
                        endpoint VARCHAR(255),
                        status_code INTEGER,
                        recorded_at TIMESTAMPTZ DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS policy_audit_logs (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        user_id VARCHAR(255),
                        session_id INTEGER,
                        requested_resource VARCHAR(255),
                        policy_id INTEGER,
                        policy_name VARCHAR(255),
                        policy_version VARCHAR(50) DEFAULT 'v1.0.0',
                        input_context JSONB DEFAULT '{}'::jsonb,
                        risk_score FLOAT DEFAULT 0.0,
                        decision VARCHAR(50) NOT NULL,
                        reason TEXT,
                        mfa_status VARCHAR(50),
                        device_status VARCHAR(50),
                        gateway_environment VARCHAR(50) DEFAULT 'public',
                        result VARCHAR(50),
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS xai_decision_records (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        event_id VARCHAR(255),
                        user_id VARCHAR(255),
                        session_id INTEGER,
                        model_version VARCHAR(100) DEFAULT 'XAI-IsolationForest-GBM-v2.1',
                        input_features JSONB DEFAULT '{}'::jsonb,
                        risk_score FLOAT DEFAULT 0.0,
                        confidence_score FLOAT DEFAULT 0.0,
                        prediction VARCHAR(100),
                        explanation JSONB DEFAULT '{}'::jsonb,
                        decision VARCHAR(50),
                        dominant_risk_factor VARCHAR(100),
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS gateway_requests (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        user_id VARCHAR(255),
                        session_id INTEGER,
                        resource_id VARCHAR(255),
                        resource_name VARCHAR(255),
                        destination_environment VARCHAR(50) DEFAULT 'public',
                        endpoint_url VARCHAR(500),
                        identity_verified BOOLEAN DEFAULT TRUE,
                        mfa_status VARCHAR(50),
                        device_trust_score FLOAT DEFAULT 50.0,
                        risk_score FLOAT DEFAULT 0.0,
                        policy_result VARCHAR(50),
                        gateway_decision VARCHAR(50) NOT NULL,
                        latency_ms FLOAT DEFAULT 0.0,
                        status_code INTEGER DEFAULT 200,
                        is_simulation BOOLEAN DEFAULT FALSE,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS image_inference_records (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        filename VARCHAR(255) NOT NULL,
                        file_size_bytes INTEGER NOT NULL,
                        image_format VARCHAR(50) NOT NULL,
                        width INTEGER NOT NULL,
                        height INTEGER NOT NULL,
                        channels VARCHAR(50) NOT NULL,
                        entropy FLOAT DEFAULT 0.0,
                        mean_intensity FLOAT DEFAULT 0.0,
                        inference_latency_ms FLOAT DEFAULT 0.0,
                        analysis_status VARCHAR(50) DEFAULT 'PROCESSED',
                        details JSONB DEFAULT '{}'::jsonb,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS threat_indicators (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        indicator_type VARCHAR(100) NOT NULL,
                        severity VARCHAR(50) NOT NULL,
                        user_id VARCHAR(255),
                        session_id INTEGER,
                        source_ip VARCHAR(100),
                        details JSONB DEFAULT '{}'::jsonb,
                        status VARCHAR(50) DEFAULT 'ACTIVE',
                        detected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        resolved_at TIMESTAMPTZ
                    );

                    CREATE TABLE IF NOT EXISTS mfa_challenges (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                        challenge_type VARCHAR(50) NOT NULL,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        expires_at TIMESTAMPTZ NOT NULL,
                        attempt_count INTEGER NOT NULL DEFAULT 0,
                        max_attempts INTEGER NOT NULL DEFAULT 5,
                        consumed_at TIMESTAMPTZ,
                        status VARCHAR(50) NOT NULL DEFAULT 'PENDING'
                    );

                    CREATE TABLE IF NOT EXISTS webauthn_credentials (
                        id VARCHAR(255) PRIMARY KEY,
                        user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                        public_key TEXT NOT NULL,
                        sign_count INTEGER NOT NULL DEFAULT 0,
                        transports TEXT,
                        nickname VARCHAR(255) DEFAULT 'Biometric Passkey',
                        aaguid VARCHAR(100),
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        last_used_at TIMESTAMPTZ
                    );

                    CREATE TABLE IF NOT EXISTS webauthn_challenges (
                        id VARCHAR(255) PRIMARY KEY,
                        user_id TEXT,
                        challenge TEXT NOT NULL,
                        ceremony_type VARCHAR(50) NOT NULL,
                        expires_at TIMESTAMPTZ NOT NULL,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS rate_limit_buckets (
                        bucket_key VARCHAR(255) PRIMARY KEY,
                        request_count INTEGER NOT NULL DEFAULT 0,
                        window_start TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        blocked_until TIMESTAMPTZ,
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS admin_sessions (
                        session_id VARCHAR(255) PRIMARY KEY,
                        token_jti VARCHAR(128) NOT NULL,
                        is_active BOOLEAN NOT NULL DEFAULT TRUE,
                        expires_at TIMESTAMPTZ NOT NULL,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );

                    CREATE TABLE IF NOT EXISTS revoked_tokens (
                        jti VARCHAR(128) PRIMARY KEY,
                        expires_at TIMESTAMPTZ NOT NULL,
                        revoked_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );
                """)
            else:
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                        id TEXT PRIMARY KEY,
                        email TEXT NOT NULL UNIQUE,
                        password_hash TEXT NOT NULL,
                        pin_hash TEXT,
                        pin_failed_attempts INTEGER DEFAULT 0,
                        pin_locked_until TEXT,
                        name TEXT,
                        mfa_enabled INTEGER NOT NULL DEFAULT 0,
                        mfa_secret TEXT,
                        secure_pin_configured INTEGER DEFAULT 0,
                        pin_created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        pin_updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        email_verified INTEGER DEFAULT 1,
                        email_verified_at TEXT,
                        last_login TEXT,
                        last_failed_login TEXT,
                        last_failed_login_reason TEXT,
                        role TEXT DEFAULT 'operator',
                        is_active INTEGER DEFAULT 1,
                        is_suspended INTEGER DEFAULT 0,
                        suspended_until TEXT,
                        suspension_reason TEXT,
                        is_blocked INTEGER DEFAULT 0,
                        block_reason TEXT,
                        passkey_enrolled INTEGER DEFAULT 0,
                        face_enrolled INTEGER DEFAULT 0,
                        face_enrolled_at TEXT,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS email_verification_tokens (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT,
                        email TEXT NOT NULL,
                        token_hash TEXT NOT NULL,
                        verification_code TEXT,
                        expires_at TEXT NOT NULL,
                        verified_at TEXT,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS pin_reset_tokens (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT,
                        email TEXT NOT NULL,
                        token_hash TEXT NOT NULL,
                        recovery_code TEXT,
                        purpose TEXT NOT NULL DEFAULT 'SECURE_PIN_RESET',
                        otp_hash TEXT,
                        attempts INTEGER NOT NULL DEFAULT 0,
                        verified_at TEXT,
                        expires_at TEXT NOT NULL,
                        used_at TEXT,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS password_reset_tokens (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL,
                        token_hash TEXT NOT NULL UNIQUE,
                        expires_at TEXT NOT NULL,
                        used_at TEXT,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                    );
                """)

                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS auth_sessions (
                        id TEXT PRIMARY KEY,
                        user_id TEXT NOT NULL,
                        token_hash TEXT NOT NULL,
                        ip_address TEXT,
                        user_agent TEXT,
                        expires_at TEXT NOT NULL,
                        revoked_at TEXT,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS user_devices (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL,
                        device_fingerprint TEXT,
                        device_name TEXT,
                        browser_name TEXT,
                        browser_version TEXT,
                        os_name TEXT,
                        os_version TEXT,
                        screen_resolution TEXT,
                        language_setting TEXT,
                        timezone TEXT,
                        is_trusted INTEGER DEFAULT 0,
                        trust_score REAL DEFAULT 50,
                        platform TEXT DEFAULT 'Desktop Client',
                        browser TEXT DEFAULT 'Browser Session',
                        last_used TEXT,
                        last_seen TEXT,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS user_sessions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL,
                        session_token TEXT NOT NULL UNIQUE,
                        device_id INTEGER,
                        ip_address TEXT,
                        country TEXT,
                        state_region TEXT,
                        city TEXT,
                        latitude REAL,
                        longitude REAL,
                        vpn_detected INTEGER DEFAULT 0,
                        trust_score REAL DEFAULT 50,
                        risk_score REAL DEFAULT 50,
                        is_active INTEGER DEFAULT 1,
                        step_up_required INTEGER DEFAULT 0,
                        last_activity TEXT,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        expires_at TEXT,
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS behavioral_patterns (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL,
                        session_id INTEGER,
                        keystroke_speed_avg REAL DEFAULT 0,
                        keystroke_speed_variance REAL DEFAULT 0,
                        mouse_speed_avg REAL DEFAULT 0,
                        mouse_distance_traveled REAL DEFAULT 0,
                        click_frequency INTEGER DEFAULT 0,
                        scroll_events INTEGER DEFAULT 0,
                        navigation_count INTEGER DEFAULT 0,
                        time_on_page_avg REAL DEFAULT 0,
                        idle_time_seconds INTEGER DEFAULT 0,
                        behavior_score REAL DEFAULT 50,
                        pattern_anomaly_detected INTEGER DEFAULT 0,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS login_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL,
                        ip_address TEXT,
                        device_id INTEGER,
                        success INTEGER,
                        failure_reason TEXT,
                        login_time TEXT DEFAULT CURRENT_TIMESTAMP,
                        login_method TEXT,
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS audit_logs (
                        id TEXT PRIMARY KEY,
                        user_id TEXT,
                        action_type TEXT NOT NULL,
                        resource_type TEXT,
                        resource_id TEXT,
                        details TEXT,
                        status TEXT,
                        risk_level TEXT,
                        trust_level TEXT,
                        ip_address TEXT,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS trust_score_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL,
                        session_id INTEGER,
                        trust_score REAL NOT NULL,
                        contributing_factors TEXT DEFAULT '{}',
                        calculated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS risk_score_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL,
                        session_id INTEGER,
                        risk_score REAL NOT NULL,
                        risk_level TEXT NOT NULL,
                        risk_factors TEXT DEFAULT '{}',
                        calculated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS policy_decisions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT,
                        session_id INTEGER,
                        decision TEXT NOT NULL,
                        trust_score REAL,
                        risk_score REAL,
                        reason TEXT,
                        action_required TEXT,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS trust_policies (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        description TEXT,
                        policy_type TEXT,
                        priority INTEGER DEFAULT 10,
                        enabled INTEGER DEFAULT 1,
                        is_active INTEGER DEFAULT 1,
                        min_trust_score REAL DEFAULT 60.0,
                        max_risk_score REAL DEFAULT 40.0,
                        version TEXT DEFAULT 'v1.0.0',
                        status TEXT DEFAULT 'active',
                        effective_date TEXT,
                        updated_at TEXT,
                        created_by TEXT,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS policy_rules (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        policy_id INTEGER,
                        rule_name TEXT NOT NULL,
                        condition_type TEXT NOT NULL,
                        condition_value TEXT NOT NULL,
                        action TEXT NOT NULL,
                        severity TEXT NOT NULL,
                        FOREIGN KEY (policy_id) REFERENCES trust_policies(id) ON DELETE CASCADE
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS policy_evaluations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT,
                        policy_id INTEGER,
                        trust_score REAL,
                        decision TEXT,
                        evaluated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        reason TEXT
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS federated_rounds (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        round_number INTEGER NOT NULL,
                        model_version TEXT NOT NULL,
                        target_accuracy REAL DEFAULT 0.95,
                        minimum_participants INTEGER DEFAULT 2,
                        status TEXT DEFAULT 'pending',
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS federated_participants (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        round_id INTEGER,
                        org_id TEXT NOT NULL,
                        local_accuracy REAL,
                        local_loss REAL,
                        data_samples_count INTEGER,
                        uploaded_at TEXT,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (round_id) REFERENCES federated_rounds(id) ON DELETE CASCADE
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS federated_models (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        round_id INTEGER,
                        round_number INTEGER,
                        model_version TEXT,
                        participating_clients INTEGER,
                        version TEXT NOT NULL,
                        global_accuracy REAL NOT NULL,
                        global_loss REAL NOT NULL,
                        aggregated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        model_type TEXT DEFAULT 'fedavg',
                        FOREIGN KEY (round_id) REFERENCES federated_rounds(id) ON DELETE CASCADE
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS cloud_configurations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        cloud_type TEXT NOT NULL,
                        provider TEXT NOT NULL,
                        region TEXT NOT NULL,
                        endpoint TEXT NOT NULL,
                        api_key_encrypted TEXT,
                        is_primary INTEGER DEFAULT 0,
                        status TEXT DEFAULT 'active',
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS cloud_sync_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        cloud_id INTEGER,
                        sync_type TEXT,
                        status TEXT,
                        records_synced INTEGER,
                        duration_ms REAL,
                        last_synced_at TEXT,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (cloud_id) REFERENCES cloud_configurations(id) ON DELETE CASCADE
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS cloud_health_metrics (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        cloud_id INTEGER,
                        latency_ms REAL,
                        availability_percent REAL,
                        throughput_mbps REAL,
                        error_rate REAL,
                        last_check_at TEXT,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (cloud_id) REFERENCES cloud_configurations(id) ON DELETE CASCADE
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS performance_metrics (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        operation_type TEXT NOT NULL,
                        duration_ms REAL NOT NULL,
                        endpoint TEXT,
                        status_code INTEGER,
                        recorded_at TEXT DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS policy_audit_logs (
                        id TEXT PRIMARY KEY,
                        timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        user_id TEXT,
                        session_id INTEGER,
                        requested_resource TEXT,
                        policy_id INTEGER,
                        policy_name TEXT,
                        policy_version TEXT DEFAULT 'v1.0.0',
                        input_context TEXT DEFAULT '{}',
                        risk_score REAL DEFAULT 0,
                        decision TEXT NOT NULL,
                        reason TEXT,
                        mfa_status TEXT,
                        device_status TEXT,
                        gateway_environment TEXT DEFAULT 'public',
                        result TEXT,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS xai_decision_records (
                        id TEXT PRIMARY KEY,
                        event_id TEXT,
                        user_id TEXT,
                        session_id INTEGER,
                        model_version TEXT DEFAULT 'XAI-IsolationForest-GBM-v2.1',
                        input_features TEXT DEFAULT '{}',
                        risk_score REAL DEFAULT 0,
                        confidence_score REAL DEFAULT 0,
                        prediction TEXT,
                        explanation TEXT DEFAULT '{}',
                        decision TEXT,
                        dominant_risk_factor TEXT,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS gateway_requests (
                        id TEXT PRIMARY KEY,
                        user_id TEXT,
                        session_id INTEGER,
                        resource_id TEXT,
                        resource_name TEXT,
                        destination_environment TEXT DEFAULT 'public',
                        endpoint_url TEXT,
                        identity_verified INTEGER DEFAULT 1,
                        mfa_status TEXT,
                        device_trust_score REAL DEFAULT 50,
                        risk_score REAL DEFAULT 0,
                        policy_result TEXT,
                        gateway_decision TEXT NOT NULL,
                        latency_ms REAL DEFAULT 0,
                        status_code INTEGER DEFAULT 200,
                        is_simulation INTEGER DEFAULT 0,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS image_inference_records (
                        id TEXT PRIMARY KEY,
                        filename TEXT NOT NULL,
                        file_size_bytes INTEGER NOT NULL,
                        image_format TEXT NOT NULL,
                        width INTEGER NOT NULL,
                        height INTEGER NOT NULL,
                        channels TEXT NOT NULL,
                        entropy REAL DEFAULT 0,
                        mean_intensity REAL DEFAULT 0,
                        inference_latency_ms REAL DEFAULT 0,
                        analysis_status TEXT DEFAULT 'PROCESSED',
                        details TEXT DEFAULT '{}',
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS threat_indicators (
                        id TEXT PRIMARY KEY,
                        indicator_type TEXT NOT NULL,
                        severity TEXT NOT NULL,
                        user_id TEXT,
                        session_id INTEGER,
                        source_ip TEXT,
                        details TEXT DEFAULT '{}',
                        status TEXT DEFAULT 'ACTIVE',
                        detected_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        resolved_at TEXT
                    );
                """)
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS mfa_challenges (
                        id TEXT PRIMARY KEY,
                        user_id TEXT NOT NULL,
                        challenge_type TEXT NOT NULL,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        expires_at TEXT NOT NULL,
                        attempt_count INTEGER DEFAULT 0,
                        max_attempts INTEGER DEFAULT 5,
                        consumed_at TEXT,
                        status TEXT DEFAULT 'PENDING',
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                    );
                """)

                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS webauthn_credentials (
                        id TEXT PRIMARY KEY,
                        user_id TEXT NOT NULL,
                        public_key TEXT NOT NULL,
                        sign_count INTEGER NOT NULL DEFAULT 0,
                        transports TEXT,
                        nickname TEXT DEFAULT 'Biometric Passkey',
                        aaguid TEXT,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        last_used_at TEXT,
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                    );
                """)

                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS webauthn_challenges (
                        id TEXT PRIMARY KEY,
                        user_id TEXT,
                        challenge TEXT NOT NULL,
                        ceremony_type TEXT NOT NULL,
                        expires_at TEXT NOT NULL,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP
                    );
                """)

                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS rate_limit_buckets (
                        bucket_key TEXT PRIMARY KEY,
                        request_count INTEGER NOT NULL DEFAULT 0,
                        window_start TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        blocked_until TEXT,
                        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    );
                """)

                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS admin_sessions (
                        session_id TEXT PRIMARY KEY,
                        token_jti TEXT NOT NULL,
                        is_active INTEGER NOT NULL DEFAULT 1,
                        expires_at TEXT NOT NULL,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    );
                """)

                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS revoked_tokens (
                        jti TEXT PRIMARY KEY,
                        expires_at TEXT NOT NULL,
                        revoked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    );
                """)

            if self.is_postgres:
                migration_statements = [
                    "CREATE TABLE IF NOT EXISTS webauthn_credentials (id VARCHAR(255) PRIMARY KEY, user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE, public_key TEXT NOT NULL, sign_count INTEGER NOT NULL DEFAULT 0, transports TEXT, nickname VARCHAR(255) DEFAULT 'Biometric Passkey', aaguid VARCHAR(100), created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), last_used_at TIMESTAMPTZ)",
                    "CREATE TABLE IF NOT EXISTS webauthn_challenges (id VARCHAR(255) PRIMARY KEY, user_id TEXT, challenge TEXT NOT NULL, ceremony_type VARCHAR(50) NOT NULL, expires_at TIMESTAMPTZ NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())",
                    "CREATE TABLE IF NOT EXISTS rate_limit_buckets (bucket_key VARCHAR(255) PRIMARY KEY, request_count INTEGER NOT NULL DEFAULT 0, window_start TIMESTAMPTZ NOT NULL DEFAULT NOW(), blocked_until TIMESTAMPTZ, updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW())",
                    "CREATE TABLE IF NOT EXISTS admin_sessions (session_id VARCHAR(255) PRIMARY KEY, token_jti VARCHAR(128) NOT NULL, is_active BOOLEAN NOT NULL DEFAULT TRUE, expires_at TIMESTAMPTZ NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())",
                    "CREATE TABLE IF NOT EXISTS revoked_tokens (jti VARCHAR(128) PRIMARY KEY, expires_at TIMESTAMPTZ NOT NULL, revoked_at TIMESTAMPTZ NOT NULL DEFAULT NOW())",
                    "ALTER TABLE user_sessions ADD COLUMN IF NOT EXISTS refresh_jti VARCHAR(128)",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS pin_hash TEXT",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS pin_failed_attempts INTEGER DEFAULT 0",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS pin_locked_until TIMESTAMPTZ",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS name VARCHAR(255)",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS mfa_enabled BOOLEAN DEFAULT FALSE",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS mfa_secret TEXT",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS last_login TIMESTAMPTZ",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS role VARCHAR(50) DEFAULT 'operator'",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT TRUE",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS secure_pin_configured BOOLEAN DEFAULT FALSE",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS email_verified BOOLEAN DEFAULT TRUE",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS email_verified_at TIMESTAMPTZ",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS pin_created_at TIMESTAMPTZ DEFAULT NOW()",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS pin_updated_at TIMESTAMPTZ DEFAULT NOW()",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS last_failed_login TIMESTAMPTZ",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS last_failed_login_reason VARCHAR(255)",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS is_suspended BOOLEAN DEFAULT FALSE",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS suspended_until TIMESTAMPTZ",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS suspension_reason TEXT",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS is_blocked BOOLEAN DEFAULT FALSE",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS block_reason TEXT",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS passkey_enrolled BOOLEAN DEFAULT FALSE",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS face_enrolled BOOLEAN DEFAULT FALSE",
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS face_enrolled_at TIMESTAMPTZ",
                    
                    "ALTER TABLE user_sessions ADD COLUMN IF NOT EXISTS step_up_required BOOLEAN DEFAULT FALSE",
                    "ALTER TABLE user_sessions ADD COLUMN IF NOT EXISTS trust_score FLOAT DEFAULT 50",
                    "ALTER TABLE user_sessions ADD COLUMN IF NOT EXISTS risk_score FLOAT DEFAULT 50",
                    "ALTER TABLE user_sessions ADD COLUMN IF NOT EXISTS session_status VARCHAR(50) DEFAULT 'ACTIVE'",
                    "ALTER TABLE user_sessions ADD COLUMN IF NOT EXISTS locked_at TIMESTAMPTZ",
                    "ALTER TABLE user_sessions ADD COLUMN IF NOT EXISTS inactivity_threshold_seconds INTEGER DEFAULT 600",
                    "ALTER TABLE user_devices ADD COLUMN IF NOT EXISTS platform VARCHAR(100) DEFAULT 'Desktop Client'",
                    "ALTER TABLE user_devices ADD COLUMN IF NOT EXISTS browser VARCHAR(100) DEFAULT 'Browser Session'",
                    "ALTER TABLE user_devices ADD COLUMN IF NOT EXISTS last_used TIMESTAMPTZ DEFAULT NOW()",

                    "ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS risk_level VARCHAR(50) DEFAULT 'LOW'",
                    "ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS trust_level VARCHAR(50) DEFAULT 'NORMAL'",
                    "ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS details JSONB",
                    "ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS ip_address VARCHAR(100)",
                    "ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS is_simulation BOOLEAN DEFAULT FALSE",

                    "ALTER TABLE federated_models ADD COLUMN IF NOT EXISTS round_id INTEGER",
                    "ALTER TABLE federated_models ADD COLUMN IF NOT EXISTS round_number INTEGER",
                    "ALTER TABLE federated_models ADD COLUMN IF NOT EXISTS model_version VARCHAR(100)",
                    "ALTER TABLE federated_models ADD COLUMN IF NOT EXISTS participating_clients INTEGER",
                    "ALTER TABLE federated_models ADD COLUMN IF NOT EXISTS version VARCHAR(100)",
                    "ALTER TABLE federated_models ADD COLUMN IF NOT EXISTS global_accuracy FLOAT",
                    "ALTER TABLE federated_models ADD COLUMN IF NOT EXISTS global_loss FLOAT",
                    "ALTER TABLE federated_models ADD COLUMN IF NOT EXISTS aggregated_at TIMESTAMPTZ DEFAULT NOW()",
                    "ALTER TABLE federated_models ADD COLUMN IF NOT EXISTS model_type VARCHAR(50) DEFAULT 'fedavg'",

                    "ALTER TABLE federated_rounds ADD COLUMN IF NOT EXISTS round_number INTEGER",
                    "ALTER TABLE federated_rounds ADD COLUMN IF NOT EXISTS model_version VARCHAR(100)",
                    "ALTER TABLE federated_rounds ADD COLUMN IF NOT EXISTS target_accuracy FLOAT DEFAULT 0.95",
                    "ALTER TABLE federated_rounds ADD COLUMN IF NOT EXISTS minimum_participants INTEGER DEFAULT 2",
                    "ALTER TABLE federated_rounds ADD COLUMN IF NOT EXISTS status VARCHAR(50) DEFAULT 'completed'",
                    "ALTER TABLE federated_rounds ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT NOW()",

                    "ALTER TABLE federated_participants DROP CONSTRAINT IF EXISTS federated_participants_org_id_fkey",
                    "ALTER TABLE federated_participants ALTER COLUMN org_id TYPE VARCHAR(255) USING org_id::text",
                    "ALTER TABLE federated_participants ADD COLUMN IF NOT EXISTS round_id INTEGER",
                    "ALTER TABLE federated_participants ADD COLUMN IF NOT EXISTS local_accuracy FLOAT",
                    "ALTER TABLE federated_participants ADD COLUMN IF NOT EXISTS local_loss FLOAT",
                    "ALTER TABLE federated_participants ADD COLUMN IF NOT EXISTS data_samples_count INTEGER",
                    "ALTER TABLE federated_participants ADD COLUMN IF NOT EXISTS uploaded_at TIMESTAMPTZ",

                    "ALTER TABLE cloud_configurations ADD COLUMN IF NOT EXISTS is_primary BOOLEAN DEFAULT FALSE",
                    "ALTER TABLE cloud_configurations ADD COLUMN IF NOT EXISTS status VARCHAR(50) DEFAULT 'active'",
                    "ALTER TABLE cloud_configurations ADD COLUMN IF NOT EXISTS endpoint VARCHAR(500)",
                    "ALTER TABLE cloud_configurations ADD COLUMN IF NOT EXISTS api_key_encrypted TEXT",
                    "ALTER TABLE cloud_configurations ADD COLUMN IF NOT EXISTS region VARCHAR(100)",
                    "ALTER TABLE cloud_configurations ADD COLUMN IF NOT EXISTS provider VARCHAR(100)",

                    "ALTER TABLE cloud_sync_logs ADD COLUMN IF NOT EXISTS cloud_id INTEGER",
                    "ALTER TABLE cloud_sync_logs ADD COLUMN IF NOT EXISTS sync_type VARCHAR(100)",
                    "ALTER TABLE cloud_sync_logs ADD COLUMN IF NOT EXISTS records_synced INTEGER",
                    "ALTER TABLE cloud_sync_logs ADD COLUMN IF NOT EXISTS duration_ms FLOAT",
                    "ALTER TABLE cloud_sync_logs ADD COLUMN IF NOT EXISTS last_synced_at TIMESTAMPTZ",

                    "ALTER TABLE cloud_health_metrics ADD COLUMN IF NOT EXISTS cloud_id INTEGER",
                    "ALTER TABLE cloud_health_metrics ADD COLUMN IF NOT EXISTS latency_ms FLOAT",
                    "ALTER TABLE cloud_health_metrics ADD COLUMN IF NOT EXISTS availability_percent FLOAT",
                    "ALTER TABLE cloud_health_metrics ADD COLUMN IF NOT EXISTS throughput_mbps FLOAT",
                    "ALTER TABLE cloud_health_metrics ADD COLUMN IF NOT EXISTS error_rate FLOAT",
                    "ALTER TABLE cloud_health_metrics ADD COLUMN IF NOT EXISTS last_check_at TIMESTAMPTZ",

                    "ALTER TABLE trust_policies ADD COLUMN IF NOT EXISTS priority INTEGER DEFAULT 10",
                    "ALTER TABLE trust_policies ADD COLUMN IF NOT EXISTS policy_type VARCHAR(50) DEFAULT 'adaptive_mfa'",
                    "ALTER TABLE trust_policies ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT TRUE",
                    "ALTER TABLE trust_policies ADD COLUMN IF NOT EXISTS min_trust_score FLOAT DEFAULT 60.0",
                    "ALTER TABLE trust_policies ADD COLUMN IF NOT EXISTS max_risk_score FLOAT DEFAULT 40.0",
                    "ALTER TABLE trust_policies ADD COLUMN IF NOT EXISTS version VARCHAR(50) DEFAULT 'v1.0.0'",
                    "ALTER TABLE trust_policies ADD COLUMN IF NOT EXISTS status VARCHAR(50) DEFAULT 'active'",
                    "ALTER TABLE trust_policies ADD COLUMN IF NOT EXISTS effective_date TIMESTAMPTZ DEFAULT NOW()",
                    "ALTER TABLE trust_policies ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ DEFAULT NOW()",
                    "ALTER TABLE pin_reset_tokens ADD COLUMN IF NOT EXISTS purpose VARCHAR(64) NOT NULL DEFAULT 'SECURE_PIN_RESET'",
                    "ALTER TABLE pin_reset_tokens ADD COLUMN IF NOT EXISTS otp_hash TEXT",
                    "ALTER TABLE pin_reset_tokens ADD COLUMN IF NOT EXISTS attempts INTEGER NOT NULL DEFAULT 0",
                    "ALTER TABLE pin_reset_tokens ADD COLUMN IF NOT EXISTS verified_at TIMESTAMPTZ",
                    # Recovery markers ("NEON_RECOVERY_OTP_PENDING"/"NEON_RECOVERY_OTP_VERIFIED") exceed the legacy VARCHAR(10).
                    "ALTER TABLE pin_reset_tokens ALTER COLUMN recovery_code TYPE TEXT"
                ]
                for stmt in migration_statements:
                    try:
                        await conn.execute(stmt)
                    except Exception as e:
                        # In Postgres, IF NOT EXISTS avoids errors; log any unexpected issue
                        print(f"[Database Migration] Notice on statement '{stmt[:40]}...': {e}")
            else:
                sqlite_migrations = [
                    "ALTER TABLE users ADD COLUMN secure_pin_configured INTEGER DEFAULT 0",
                    "ALTER TABLE users ADD COLUMN is_active INTEGER DEFAULT 1",
                    "ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'operator'",
                    "ALTER TABLE users ADD COLUMN email_verified INTEGER DEFAULT 1",
                    "ALTER TABLE users ADD COLUMN email_verified_at TEXT",
                    "ALTER TABLE users ADD COLUMN pin_created_at TEXT",
                    "ALTER TABLE users ADD COLUMN pin_updated_at TEXT",
                    "ALTER TABLE users ADD COLUMN last_failed_login TEXT",
                    "ALTER TABLE users ADD COLUMN last_failed_login_reason TEXT",
                    "ALTER TABLE user_sessions ADD COLUMN session_status TEXT DEFAULT 'ACTIVE'",
                    "ALTER TABLE user_sessions ADD COLUMN locked_at TEXT",
                    "ALTER TABLE user_sessions ADD COLUMN inactivity_threshold_seconds INTEGER DEFAULT 600",
                    "ALTER TABLE trust_policies ADD COLUMN version TEXT DEFAULT 'v1.0.0'",
                    "ALTER TABLE trust_policies ADD COLUMN status TEXT DEFAULT 'active'",
                    "ALTER TABLE trust_policies ADD COLUMN effective_date TEXT",
                    "ALTER TABLE trust_policies ADD COLUMN updated_at TEXT",
                    "ALTER TABLE audit_logs ADD COLUMN is_simulation INTEGER DEFAULT 0",
                    "ALTER TABLE users ADD COLUMN is_suspended INTEGER DEFAULT 0",
                    "ALTER TABLE users ADD COLUMN suspended_until TEXT",
                    "ALTER TABLE users ADD COLUMN suspension_reason TEXT",
                    "ALTER TABLE users ADD COLUMN is_blocked INTEGER DEFAULT 0",
                    "ALTER TABLE users ADD COLUMN block_reason TEXT",
                    "ALTER TABLE users ADD COLUMN passkey_enrolled INTEGER DEFAULT 0",
                    "ALTER TABLE users ADD COLUMN face_enrolled INTEGER DEFAULT 0",
                    "ALTER TABLE users ADD COLUMN face_enrolled_at TEXT",
                    "CREATE TABLE IF NOT EXISTS webauthn_credentials (id TEXT PRIMARY KEY, user_id TEXT NOT NULL, public_key TEXT NOT NULL, sign_count INTEGER DEFAULT 0, transports TEXT, nickname TEXT DEFAULT 'Biometric Passkey', aaguid TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, last_used_at TEXT, FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE)",
                    "CREATE TABLE IF NOT EXISTS webauthn_challenges (id TEXT PRIMARY KEY, user_id TEXT, challenge TEXT NOT NULL, ceremony_type TEXT NOT NULL, expires_at TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)",
                    "CREATE TABLE IF NOT EXISTS password_reset_tokens (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL, token_hash TEXT NOT NULL UNIQUE, expires_at TEXT NOT NULL, used_at TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE)",
                    "CREATE TABLE IF NOT EXISTS rate_limit_buckets (bucket_key TEXT PRIMARY KEY, request_count INTEGER NOT NULL DEFAULT 0, window_start TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, blocked_until TEXT, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)",
                    "CREATE TABLE IF NOT EXISTS admin_sessions (session_id TEXT PRIMARY KEY, token_jti TEXT NOT NULL, is_active INTEGER NOT NULL DEFAULT 1, expires_at TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)",
                    "CREATE TABLE IF NOT EXISTS revoked_tokens (jti TEXT PRIMARY KEY, expires_at TEXT NOT NULL, revoked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)",
                    "ALTER TABLE user_sessions ADD COLUMN refresh_jti TEXT",
                    "ALTER TABLE federated_models ADD COLUMN round_id INTEGER",
                    "ALTER TABLE federated_models ADD COLUMN round_number INTEGER",
                    "ALTER TABLE federated_models ADD COLUMN model_version TEXT",
                    "ALTER TABLE federated_models ADD COLUMN participating_clients INTEGER",
                    "ALTER TABLE federated_models ADD COLUMN model_type TEXT DEFAULT 'fedavg'",
                    "ALTER TABLE user_devices ADD COLUMN platform TEXT DEFAULT 'Desktop Client'",
                    "ALTER TABLE user_devices ADD COLUMN browser TEXT DEFAULT 'Browser Session'",
                    "ALTER TABLE user_devices ADD COLUMN last_used TEXT",
                    "ALTER TABLE trust_policies ADD COLUMN is_active INTEGER DEFAULT 1",
                    "ALTER TABLE trust_policies ADD COLUMN min_trust_score REAL DEFAULT 60.0",
                    "ALTER TABLE trust_policies ADD COLUMN max_risk_score REAL DEFAULT 40.0",
                    "ALTER TABLE pin_reset_tokens ADD COLUMN purpose TEXT NOT NULL DEFAULT 'SECURE_PIN_RESET'",
                    "ALTER TABLE pin_reset_tokens ADD COLUMN otp_hash TEXT",
                    "ALTER TABLE pin_reset_tokens ADD COLUMN attempts INTEGER NOT NULL DEFAULT 0",
                    "ALTER TABLE pin_reset_tokens ADD COLUMN verified_at TEXT"
                ]
                for stmt in sqlite_migrations:
                    try:
                        await conn.execute(stmt)
                    except Exception as e:
                        # Duplicate column name errors are expected in SQLite when already migrated
                        if "duplicate column" not in str(e).lower():
                            print(f"[Database Migration SQLite] Notice: {e}")

            try:
                await conn.commit()
            except Exception as e:
                print(f"[Database Migration] Commit error: {e}")

            try:
                await self._seed_defaults(conn)
            except Exception as e:
                print(f"[Database] Notice in seed defaults: {e}")
            self._initialized = True

    async def _seed_defaults(self, conn: DatabaseConnection):
        """
        Seed baseline policies and cloud topologies.
        CRITICAL DATA INTEGRITY:
        - NEVER seeds fake users, fake login history, fake security events, or fake federated results.
        - Initial admin account is created ONLY if explicit bootstrap environment variables are configured.
        """
        from security import hash_password, hash_secret_pin

        # 1. Environment-driven administrator bootstrap (no hardcoded passwords or PINs)
        bootstrap_email = os.getenv("BOOTSTRAP_ADMIN_EMAIL")
        bootstrap_pwd = os.getenv("BOOTSTRAP_ADMIN_PASSWORD")
        bootstrap_pin = os.getenv("BOOTSTRAP_ADMIN_PIN")

        if bootstrap_email and bootstrap_pwd:
            clean_email = bootstrap_email.strip().lower()
            check_user = await conn.execute("SELECT id FROM users WHERE email = %s", (clean_email,))
            if not await check_user.fetchone():
                admin_id = str(uuid.uuid4())
                admin_pwd_hash = hash_password(bootstrap_pwd.strip())
                admin_pin_hash = hash_secret_pin(bootstrap_pin.strip()) if bootstrap_pin else None
                await conn.execute(
                    """INSERT INTO users (id, email, password_hash, pin_hash, name, mfa_enabled, role, secure_pin_configured, created_at, updated_at)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())""",
                    (admin_id, clean_email, admin_pwd_hash, admin_pin_hash, "System Administrator", bool(admin_pin_hash), "admin", bool(admin_pin_hash))
                )
                print(f"[Database] Bootstrapped administrator account from environment: {clean_email}")

        # 2. Baseline Access Policies (System configuration rules - no fake events)
        check_policy = await conn.execute("SELECT id FROM trust_policies LIMIT 1")
        if not await check_policy.fetchone():
            await conn.execute("""
                INSERT INTO trust_policies (name, description, policy_type, priority, enabled, version, status, created_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, ("Default Zero Trust Access Policy", "Baseline adaptive access policy evaluating device trust, behavioral cadence, and anomaly scores.", "adaptive_mfa", 1, True, "v2.0.0", "active", "system"))

            p_id_res = await conn.execute("SELECT id FROM trust_policies WHERE name = %s", ("Default Zero Trust Access Policy",))
            p_row = await p_id_res.fetchone()
            if p_row:
                p_id = p_row[0]
                await conn.execute("""
                    INSERT INTO policy_rules (policy_id, rule_name, condition_type, condition_value, action, severity)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (p_id, "High Risk Anomaly Rule", "risk_score_threshold", "60", "REQUIRE_STEP_UP_PIN", "high"))
                await conn.execute("""
                    INSERT INTO policy_rules (policy_id, rule_name, condition_type, condition_value, action, severity)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (p_id, "Critical Threat Isolation", "risk_score_threshold", "80", "REVOKE_SESSION", "critical"))
                await conn.execute("""
                    INSERT INTO policy_rules (policy_id, rule_name, condition_type, condition_value, action, severity)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (p_id, "Unrecognized Device Check", "device_mismatch", "true", "CHALLENGE_PIN", "medium"))

        # 3. Hybrid Cloud Topology Endpoints (Configuration endpoints)
        check_clouds = await conn.execute("SELECT id FROM cloud_configurations LIMIT 1")
        if not await check_clouds.fetchone():
            await conn.execute("""
                INSERT INTO cloud_configurations (name, cloud_type, provider, region, endpoint, is_primary, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, ("Private Identity Datacenter", "private", "On-Premises VMware/K8s", "us-west-priv-1", "https://id-private.internal.cloud", True, "active"))
            await conn.execute("""
                INSERT INTO cloud_configurations (name, cloud_type, provider, region, endpoint, is_primary, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, ("Public Edge Application Gateway", "public", "AWS us-east-1", "us-east-1", "https://edge.aws.zerotrust.io", True, "active"))
            await conn.execute("""
                INSERT INTO cloud_configurations (name, cloud_type, provider, region, endpoint, is_primary, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, ("Public Analytics & Compute Cluster", "public", "GCP us-central1", "us-central1", "https://compute.gcp.zerotrust.io", False, "active"))

        # NOTE: Federated rounds, simulation participants, fake events, and fake telemetry
        # are NEVER seeded! If no real data exists, UI displays "No data available" honestly.
        await conn.commit()


# Singleton instance
db_manager = DatabaseManager()


async def get_db():
    """Dependency for FastAPI route handlers"""
    async with db_manager.get_connection() as conn:
        yield conn
