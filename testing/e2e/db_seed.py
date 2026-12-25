import argparse
import asyncio
import json
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
load_dotenv(ROOT / "backend" / ".env")

from database import db_manager
from security import create_challenge_token, hash_password, hash_secret_pin


async def create_user(args):
    await db_manager.initialize()
    uid = str(uuid.uuid4())
    email = args.email.strip().lower()
    pin_hash = hash_secret_pin(args.pin) if args.pin else None
    pin_configured = bool(args.pin)
    now = datetime.now(timezone.utc)

    async with db_manager.get_connection() as conn:
        await conn.execute(
            """INSERT INTO users
               (id, email, password_hash, pin_hash, secure_pin_configured, name, role,
                is_active, email_verified, email_verified_at, created_at, updated_at)
               VALUES (%s, %s, %s, %s, %s, %s, 'operator', TRUE, %s, %s, %s, %s)""",
            (
                uid,
                email,
                hash_password(args.password),
                pin_hash,
                pin_configured,
                args.name,
                args.verified,
                now if args.verified else None,
                now,
                now,
            ),
        )
        if args.with_audit:
            await conn.execute(
                """INSERT INTO audit_logs
                   (id, user_id, action_type, status, risk_level, trust_level, details, created_at)
                   VALUES (%s, %s, 'SECURE_PIN_CONFIGURED', 'SUCCESS', 'LOW', 'TRUSTED', %s, NOW())""",
                (str(uuid.uuid4()), uid, json.dumps({"status": "Initial PIN configured"})),
            )
            await conn.execute(
                """INSERT INTO audit_logs
                   (id, user_id, action_type, status, risk_level, trust_level, details, created_at)
                   VALUES (%s, %s, 'ADMIN_INTERNAL_MARKER', 'SUCCESS', 'LOW', 'TRUSTED', %s, NOW())""",
                (str(uuid.uuid4()), uid, json.dumps({"internal": "should_be_hidden_in_user_scope"})),
            )
        await conn.commit()

    out = {"id": uid, "email": email}
    if args.expired_pin_token:
        cid = str(uuid.uuid4())
        exp_dt = now - timedelta(minutes=2)
        async with db_manager.get_connection() as conn:
            await conn.execute(
                """INSERT INTO mfa_challenges
                   (id, user_id, challenge_type, expires_at, attempt_count, max_attempts, status, created_at)
                   VALUES (%s, %s, 'PIN_SETUP', %s, 0, 5, 'PENDING', NOW())""",
                (cid, uid, exp_dt),
            )
            await conn.commit()
        out["expired_pin_setup_token"] = create_challenge_token(
            user_id=uid,
            email=email,
            challenge_id=cid,
            challenge_type="PIN_SETUP",
            expires_delta=timedelta(minutes=-2),
        )
    print(json.dumps(out))


async def cleanup(args):
    await db_manager.initialize()
    pattern = args.prefix + "%"
    async with db_manager.get_connection() as conn:
        await conn.execute(
            """DELETE FROM audit_logs
               WHERE user_id IN (SELECT id FROM users WHERE email LIKE %s)
                  OR CAST(details AS TEXT) LIKE %s""",
            (pattern, f"%{args.prefix}%"),
        )
        for tbl in (
            "mfa_challenges",
            "user_sessions",
            "user_devices",
            "risk_assessments",
            "policy_evaluations",
            "policy_audit_logs",
            "behavioral_baselines",
        ):
            try:
                await conn.execute(
                    f"DELETE FROM {tbl} WHERE user_id IN (SELECT id FROM users WHERE email LIKE %s)",
                    (pattern,),
                )
            except Exception:
                pass
        await conn.execute("DELETE FROM users WHERE email LIKE %s", (pattern,))
        await conn.commit()
    print(json.dumps({"cleaned_prefix": args.prefix}))


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("create")
    c.add_argument("--email", required=True)
    c.add_argument("--password", required=True)
    c.add_argument("--name", default="Playwright E2E Operator")
    c.add_argument("--pin", default="")
    c.add_argument("--verified", action="store_true")
    c.add_argument("--with-audit", action="store_true")
    c.add_argument("--expired-pin-token", action="store_true")

    d = sub.add_parser("cleanup")
    d.add_argument("--prefix", default="pw_e2e_")

    args = parser.parse_args()
    if args.cmd == "create":
        asyncio.run(create_user(args))
    elif args.cmd == "cleanup":
        asyncio.run(cleanup(args))


if __name__ == "__main__":
    main()
