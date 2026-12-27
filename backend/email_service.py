"""Backend-only transactional email delivery using SMTP or Resend HTTPS API.

Credentials are read exclusively from the backend environment. OTPs and reset
secrets are never logged or returned by this module.
"""

import asyncio
import html as _html
import os
import smtplib
from email.message import EmailMessage

import httpx

from env_config import normalize_origin, normalize_url_list


class EmailDeliveryError(RuntimeError):
    pass


def _smtp_configured() -> bool:
    return all(os.getenv(name) for name in ("SMTP_HOST", "SMTP_USERNAME", "SMTP_PASSWORD", "SMTP_FROM_EMAIL"))


def _resend_configured() -> bool:
    return bool(
        os.getenv("RESEND_API_KEY")
        and (
            os.getenv("SECURE_PIN_RESET_FROM_EMAIL")
            or os.getenv("RESEND_FROM_EMAIL")
            or os.getenv("SMTP_FROM_EMAIL")
        )
    )


def email_service_configured() -> bool:
    return _resend_configured() or _smtp_configured()


def _send_message(message: EmailMessage) -> None:
    host = os.environ["SMTP_HOST"]
    port = int(os.getenv("SMTP_PORT", "587"))
    username = os.environ["SMTP_USERNAME"]
    password = os.environ["SMTP_PASSWORD"]
    use_ssl = os.getenv("SMTP_USE_SSL", "false").lower() == "true"
    use_starttls = os.getenv("SMTP_STARTTLS", "true").lower() == "true"

    client = smtplib.SMTP_SSL(host, port, timeout=15) if use_ssl else smtplib.SMTP(host, port, timeout=15)
    try:
        if not use_ssl and use_starttls:
            client.starttls()
        if username and password and os.getenv("SMTP_SKIP_AUTH", "false").lower() != "true":
            client.login(username, password)
        client.send_message(message)
    finally:
        client.quit()


async def send_email(
    *,
    recipient: str,
    subject: str,
    text: str,
    html: str | None = None,
    from_email: str | None = None,
) -> None:
    if not email_service_configured():
        raise EmailDeliveryError("Email service is not configured")

    if _resend_configured():
        resolved_from = (
            from_email
            or os.getenv("RESEND_FROM_EMAIL")
            or os.getenv("SECURE_PIN_RESET_FROM_EMAIL")
            or os.environ["SMTP_FROM_EMAIL"]
        )
        from_name = os.getenv("SMTP_FROM_NAME", "Adaptive Zero Trust AI")
        payload = {
            "from": f"{from_name} <{resolved_from}>",
            "to": [recipient],
            "subject": subject,
            "text": text,
        }
        if html:
            payload["html"] = html
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    "https://api.resend.com/emails",
                    headers={
                        "Authorization": f"Bearer {os.environ['RESEND_API_KEY']}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                if resp.status_code not in (200, 201, 202):
                    raise EmailDeliveryError(f"Email provider returned HTTP {resp.status_code}")
            return
        except EmailDeliveryError:
            raise
        except Exception as exc:
            raise EmailDeliveryError("Email provider rejected the message") from exc

    smtp_from = from_email or os.environ["SMTP_FROM_EMAIL"]
    message = EmailMessage()
    message["From"] = os.getenv("SMTP_FROM_NAME", "Adaptive Zero Trust AI") + f" <{smtp_from}>"
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(text)
    if html:
        message.add_alternative(html, subtype="html")

    try:
        await asyncio.to_thread(_send_message, message)
    except Exception as exc:
        raise EmailDeliveryError("Email provider rejected the message") from exc


def pin_reset_email_content(*, user_name: str, recipient: str, otp: str) -> tuple[str, str, str]:
    display_name = (user_name or "").strip() or recipient.split("@")[0] or "User"
    subject = "Secure PIN Reset Verification Code – Adaptive Zero Trust AI Framework"
    text = (
        f"Hello {display_name},\n\n"
        "We received a request to reset your Secure PIN for your Adaptive Zero Trust AI Framework account.\n\n"
        "Your Secure PIN Reset verification code is:\n\n"
        f"{otp}\n\n"
        "Enter this verification code on the Secure PIN Reset page to continue resetting your Secure PIN.\n\n"
        "Security Information:\n"
        "- This code is exclusively for Secure PIN Reset.\n"
        "- It is valid for 5 minutes.\n"
        "- Do not share this code with anyone.\n"
        "- If you did not request this reset, please ignore this email and secure your account.\n\n"
        "Regards,\n"
        "Adaptive Zero Trust AI Framework Security Team."
    )
    esc_name = _html.escape(display_name)
    esc_otp = _html.escape(otp)
    html_body = (
        f"<p>Hello {esc_name},</p>"
        "<p>We received a request to reset your Secure PIN for your Adaptive Zero Trust AI Framework account.</p>"
        "<p>Your Secure PIN Reset verification code is:</p>"
        f"<p style=\"font-size:24px;font-weight:bold;letter-spacing:4px;font-family:monospace;\"><strong>{esc_otp}</strong></p>"
        "<p>Enter this verification code on the Secure PIN Reset page to continue resetting your Secure PIN.</p>"
        "<p><strong>Security Information:</strong></p>"
        "<ul>"
        "<li>This code is exclusively for Secure PIN Reset.</li>"
        "<li>It is valid for 5 minutes.</li>"
        "<li>Do not share this code with anyone.</li>"
        "<li>If you did not request this reset, please ignore this email and secure your account.</li>"
        "</ul>"
        "<p>Regards,<br/>Adaptive Zero Trust AI Framework Security Team.</p>"
    )
    return subject, text, html_body


async def send_pin_reset_email(*, user_name: str, recipient: str, otp: str) -> None:
    """Dispatch purpose-specific Secure PIN Reset OTP email; never logs or returns the OTP."""
    subject, text, html_body = pin_reset_email_content(user_name=user_name, recipient=recipient, otp=otp)
    pin_from = (
        os.getenv("SECURE_PIN_RESET_FROM_EMAIL")
        or os.getenv("RESEND_FROM_EMAIL")
        or os.getenv("SMTP_FROM_EMAIL")
    )
    await send_email(recipient=recipient, subject=subject, text=text, html=html_body, from_email=pin_from)


def _configured_frontend_base_url() -> str:
    """Return the first usable frontend origin, tolerating comma-separated env values."""
    origins: list[str] = []
    for name in ("FRONTEND_URL", "APP_URL"):
        for raw in normalize_url_list(os.getenv(name)):
            origin = normalize_origin(raw)
            if origin and origin not in origins:
                origins.append(origin)
    if not origins:
        return ""
    production = (os.getenv("ENVIRONMENT") or os.getenv("APP_ENV") or "").strip().lower() in ("production", "prod")
    if production:
        for origin in origins:
            if origin.startswith("https://") and "localhost" not in origin and "127.0.0.1" not in origin:
                return origin
    return origins[0]


def reset_email_content(*, recipient: str, token: str) -> tuple[str, str, str]:
    frontend_url = _configured_frontend_base_url()
    if not frontend_url:
        raise EmailDeliveryError("FRONTEND_URL is not configured or invalid")
    link = f"{frontend_url}/auth/reset-password?email={recipient}&token={token}"
    subject = "Your Adaptive Zero Trust password reset"
    text = (
        "Hello,\n\n"
        "Use the secure link below to reset your password. This link expires in one hour.\n\n"
        f"{link}\n\n"
        "If you did not request this, ignore this email. Never share this link with anyone."
    )
    html = f"<p>Hello,</p><p>Use the secure link below to reset your password. This link expires in one hour.</p><p><a href=\"{link}\">Reset your password</a></p><p>If you did not request this, ignore this email. Never share this link with anyone.</p>"
    return subject, text, html


async def send_password_reset_email(*, recipient: str, token: str) -> None:
    subject, text, html = reset_email_content(recipient=recipient, token=token)
    await send_email(recipient=recipient, subject=subject, text=text, html=html)


def email_status() -> str:
    return "configured" if email_service_configured() else "unconfigured"


async def send_verification_email(*, recipient: str, otp: str) -> None:
    """Reserved for a future custom flow; never returns or logs the OTP."""
    await send_email(
        recipient=recipient,
        subject="Your Adaptive Zero Trust verification code",
        text=f"Hello,\n\nYour verification code is: {otp}\n\nThis code expires in a few minutes. If you did not request this code, ignore this email. Never share this verification code with anyone.",
    )


__all__ = [
    "EmailDeliveryError",
    "email_service_configured",
    "email_status",
    "pin_reset_email_content",
    "send_password_reset_email",
    "send_pin_reset_email",
    "send_verification_email",
]


