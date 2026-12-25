import email
import email.policy
import json
import os
import shutil
import socketserver
import subprocess
import sys
import threading
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE_DIR = ROOT / "testing" / "evidence"
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
BACKEND_LOG = EVIDENCE_DIR / "backend-e2e.log"
FRONTEND_LOG = EVIDENCE_DIR / "frontend-e2e.log"
CAPTURED_EMAILS_PATH = EVIDENCE_DIR / "e2e-captured-emails.jsonl"
_EMAIL_WRITE_LOCK = threading.Lock()


class _SmtpCaptureHandler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        self.wfile.write(b"220 localhost ZeroTrust-E2E-SMTP ready\r\n")
        self.wfile.flush()
        rcpts: list[str] = []
        in_data = False
        data_lines: list[bytes] = []

        while True:
            raw_line = self.rfile.readline(65536)
            if not raw_line:
                break

            if in_data:
                if raw_line in (b".\r\n", b".\n"):
                    in_data = False
                    raw_msg = b"".join(data_lines)
                    data_lines.clear()
                    msg = email.message_from_bytes(raw_msg, policy=email.policy.default)
                    text_body = ""
                    html_body = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            ctype = part.get_content_type()
                            if ctype == "text/plain" and not text_body:
                                text_body = str(part.get_content())
                            elif ctype == "text/html" and not html_body:
                                html_body = str(part.get_content())
                    else:
                        text_body = str(msg.get_content())

                    record = {
                        "to": str(msg.get("To", "") or (", ".join(rcpts))),
                        "from": str(msg.get("From", "")),
                        "subject": str(msg.get("Subject", "")),
                        "text": text_body,
                        "html": html_body,
                    }
                    with _EMAIL_WRITE_LOCK:
                        with open(CAPTURED_EMAILS_PATH, "a", encoding="utf-8") as fh:
                            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
                            fh.flush()

                    self.wfile.write(b"250 2.0.0 Ok: queued\r\n")
                    self.wfile.flush()
                else:
                    line = raw_line[1:] if raw_line.startswith(b"..") else raw_line
                    data_lines.append(line)
                continue

            cmd = raw_line.decode("utf-8", errors="replace").strip()
            upper = cmd.upper()
            if upper.startswith(("EHLO", "HELO")):
                self.wfile.write(b"250-localhost\r\n250 OK\r\n")
            elif upper.startswith("MAIL FROM:"):
                rcpts.clear()
                self.wfile.write(b"250 2.1.0 Ok\r\n")
            elif upper.startswith("RCPT TO:"):
                rcpts.append(cmd.split(":", 1)[1].strip(" <>"))
                self.wfile.write(b"250 2.1.5 Ok\r\n")
            elif upper == "DATA":
                in_data = True
                data_lines.clear()
                self.wfile.write(b"354 End data with <CR><LF>.<CR><LF>\r\n")
            elif upper in ("RSET", "NOOP"):
                if upper == "RSET":
                    rcpts.clear()
                self.wfile.write(b"250 2.0.0 Ok\r\n")
            elif upper == "QUIT":
                self.wfile.write(b"221 2.0.0 Bye\r\n")
                self.wfile.flush()
                break
            else:
                self.wfile.write(b"250 Ok\r\n")
            self.wfile.flush()


class _ThreadedSMTPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def start_smtp_capture_server():
    CAPTURED_EMAILS_PATH.write_text("", encoding="utf-8")
    server = _ThreadedSMTPServer(("127.0.0.1", 0), _SmtpCaptureHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, port


def wait_ready(url: str, timeout_s: float = 60.0):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            r = httpx.get(url, timeout=3.0)
            if r.status_code == 200:
                return r
        except Exception:
            pass
        time.sleep(0.5)
    raise RuntimeError(f"Server did not become ready at {url} within {timeout_s}s")


def main() -> int:
    admin_key = os.environ.get("E2E_ADMIN_KEY") or "TempVerifyAdminKey_2026!"
    session_secret = os.environ.get("ADMIN_SESSION_SECRET") or "TempVerifySessionSecret_2026!"

    smtp_server, smtp_port = start_smtp_capture_server()
    print(f"E2E SMTP capture server listening on 127.0.0.1:{smtp_port} -> {CAPTURED_EMAILS_PATH}")

    backend_env = os.environ.copy()
    backend_env["PYTHONUNBUFFERED"] = "1"
    backend_env["ADMIN_ACCESS_KEY"] = admin_key
    backend_env["ADMIN_SESSION_SECRET"] = session_secret
    backend_env["SMTP_HOST"] = "127.0.0.1"
    backend_env["SMTP_PORT"] = str(smtp_port)
    backend_env["SMTP_USERNAME"] = "e2e-smtp"
    backend_env["SMTP_PASSWORD"] = "e2e-smtp"
    backend_env["SMTP_FROM_EMAIL"] = "security@zerotrust.local"
    backend_env["SMTP_STARTTLS"] = "false"
    backend_env["SMTP_SKIP_AUTH"] = "true"
    backend_env.pop("RESEND_API_KEY", None)

    frontend_env = os.environ.copy()
    frontend_env["BACKEND_API_URL"] = "http://127.0.0.1:8011"
    frontend_env["NEXT_PUBLIC_API_URL"] = "http://127.0.0.1:8011"
    frontend_env["ADMIN_ACCESS_KEY"] = admin_key
    frontend_env["ADMIN_SESSION_SECRET"] = session_secret

    playwright_env = os.environ.copy()
    playwright_env["E2E_BASE_URL"] = "http://127.0.0.1:3011"
    playwright_env["E2E_ADMIN_KEY"] = admin_key

    b_log = open(BACKEND_LOG, "w", encoding="utf-8")
    f_log = open(FRONTEND_LOG, "w", encoding="utf-8")
    backend_proc = None
    frontend_proc = None

    try:
        build_res = subprocess.run(
            ["cmd", "/c", "npm", "run", "build"],
            cwd=str(ROOT / "frontend"),
            env=frontend_env,
            stdout=f_log,
            stderr=subprocess.STDOUT,
        )
        if build_res.returncode != 0:
            print("Frontend build failed; inspect testing/evidence/frontend-e2e.log")
            return build_res.returncode

        backend_proc = subprocess.Popen(
            [
                str(ROOT / "backend" / ".venv" / "Scripts" / "python.exe"),
                "-m",
                "uvicorn",
                "main:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8011",
            ],
            cwd=str(ROOT / "backend"),
            env=backend_env,
            stdout=b_log,
            stderr=subprocess.STDOUT,
        )
        frontend_proc = subprocess.Popen(
            ["cmd", "/c", "npm", "run", "start", "--", "-p", "3011", "-H", "127.0.0.1"],
            cwd=str(ROOT / "frontend"),
            env=frontend_env,
            stdout=f_log,
            stderr=subprocess.STDOUT,
        )

        b_health = wait_ready("http://127.0.0.1:8011/api/health", timeout_s=90.0)
        f_health = wait_ready("http://127.0.0.1:3011/api/health", timeout_s=90.0)
        b_json = b_health.json()
        print("Backend Health (8011):", b_json)
        print("Frontend Proxy Health (3011):", f_health.json())
        if b_json.get("database") != "connected":
            print("Aborting E2E suite: backend did not connect to Neon PostgreSQL (database != connected).")
            return 2

        test_results_dir = EVIDENCE_DIR / "test-results"
        if test_results_dir.exists():
            shutil.rmtree(test_results_dir, ignore_errors=True)

        res = subprocess.run(
            ["cmd", "/c", "npx", "playwright", "test"],
            cwd=str(ROOT),
            env=playwright_env,
        )
        return res.returncode
    finally:
        for proc in (frontend_proc, backend_proc):
            if proc is not None:
                try:
                    subprocess.run(
                        ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                except Exception:
                    pass
        try:
            smtp_server.shutdown()
            smtp_server.server_close()
        except Exception:
            pass
        b_log.close()
        f_log.close()


if __name__ == "__main__":
    sys.exit(main())
