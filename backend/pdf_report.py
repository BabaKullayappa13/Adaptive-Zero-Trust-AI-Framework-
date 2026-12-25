"""
Human-readable English formatting and PDF statement generation
for Adaptive Zero Trust-AI Framework compliance reports.
"""

from __future__ import annotations

import io
import json
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

IST_OFFSET = timezone(timedelta(hours=5, minutes=30))

SENSITIVE_KEYS = {
    "password",
    "password_hash",
    "new_password",
    "current_password",
    "secret_pin",
    "pin",
    "pin_hash",
    "confirm_pin",
    "otp",
    "code",
    "recovery_code",
    "token",
    "access_token",
    "refresh_token",
    "challenge_token",
    "pin_setup_token",
    "token_hash",
    "token_jti",
    "jti",
    "authorization",
    "cookie",
    "secret",
}

ACTIVITY_LABELS: Dict[str, str] = {
    "USER_REGISTERED": "Account Registration",
    "USER_REGISTRATION": "Account Registration",
    "EMAIL_VERIFIED": "Email Verification",
    "EMAIL_VERIFIED_CODE": "Email Verification Code Confirmed",
    "LOGIN_SUCCESS": "User Login",
    "LOGIN_SUCCESS_MFA_COMPLETED": "MFA-Verified Login",
    "LOGIN_FAILED": "Failed Login Attempt",
    "LOGIN_DENIED_BY_POLICY": "Login Restricted by Policy",
    "LOGOUT": "User Logout",
    "USER_LOGOUT": "User Logout",
    "PASSWORD_RESET_OTP_REQUESTED": "Password Reset OTP Requested",
    "PASSWORD_RESET_SUCCESS": "Password Reset Completed",
    "PASSWORD_CHANGED": "Password Changed",
    "FORGOT_PIN_REQUESTED": "Secure PIN Recovery Requested",
    "SECURE_PIN_CONFIGURED": "Secure PIN Setup",
    "PIN_SETUP_TOKEN_ISSUED": "PIN Setup Token Issued",
    "PIN_SETUP_TOKEN_DENIED": "PIN Setup Token Denied",
    "PIN_VERIFIED": "Secure PIN Verified",
    "PIN_VERIFICATION_FAILED": "Secure PIN Verification Failed",
    "PIN_CHANGED_BY_USER": "Secure PIN Updated",
    "PIN_RESET_SUCCESS": "Secure PIN Recovered",
    "MFA_VERIFIED": "MFA Factor Verified",
    "MFA_STEP_UP_VERIFIED": "Step-Up MFA Verified",
    "SESSION_CREATED": "Session Created",
    "SESSION_REVOKED": "Session Terminated",
    "SESSION_LOCKED": "Session Locked",
    "SESSION_LOCKED_INACTIVITY": "Session Locked (Inactivity)",
    "SESSION_INACTIVITY_LOCK": "Session Locked (Inactivity)",
    "SESSION_UNLOCKED": "Session Resumed",
    "SESSION_UNLOCK_FAILED": "Session Unlock Failed",
    "DEVICE_REGISTERED": "Device Registered",
    "PROFILE_UPDATED": "Security Profile Updated",
    "ADMIN_USER_DELETED": "User Account Deleted",
    "ADMIN_USER_SUSPENDED": "User Account Suspended",
    "ADMIN_USER_RESTORED": "User Account Restored",
    "ADMIN_USER_BLOCKED": "User Account Blocked",
    "ADMIN_USER_UNBLOCKED": "User Account Unblocked",
    "ADMIN_ACTIVITY_STATEMENT_DOWNLOADED": "Activity Statement Generated",
    "ADMIN_POLICY_CREATED": "Security Policy Created",
    "ADMIN_POLICY_UPDATED": "Security Policy Updated",
    "ADMIN_POLICY_DELETED": "Security Policy Deleted",
    "THREAT_SIMULATION_EXECUTED": "Threat Simulation Executed",
    "INACTIVITY_THRESHOLD_UPDATED": "Inactivity Timeout Updated",
}


def parse_details_dict(raw_details: Any) -> Optional[Dict[str, Any]]:
    """Parse JSON or dict audit details safely without failing on malformed strings."""
    if not raw_details:
        return None
    if isinstance(raw_details, dict):
        return raw_details
    if isinstance(raw_details, str):
        trimmed = raw_details.strip()
        if not trimmed or trimmed in ("{}", "null", "None"):
            return None
        if trimmed.startswith("{") and trimmed.endswith("}"):
            try:
                parsed = json.loads(trimmed)
                if isinstance(parsed, dict):
                    return parsed
            except Exception:
                return None
    return None


def _parse_datetime(raw: Any) -> Optional[datetime]:
    if not raw or raw in ("None", "null", "undefined"):
        return None
    if isinstance(raw, datetime):
        return raw if raw.tzinfo else raw.replace(tzinfo=timezone.utc)
    if isinstance(raw, str):
        cleaned = raw.strip()
        if not cleaned or cleaned in ("None", "null", "undefined"):
            return None
        try:
            normalized = cleaned.replace("Z", "+00:00")
            if " " in normalized and "T" not in normalized:
                normalized = normalized.replace(" ", "T", 1)
            dt = datetime.fromisoformat(normalized)
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except Exception:
            return None
    return None


def format_timestamp_ist(raw: Any, include_seconds: bool = True, include_timezone: bool = True) -> str:
    """Format a timestamp consistently into Asia/Kolkata (IST)."""
    dt = _parse_datetime(raw)
    if not dt:
        return "Unavailable"
    ist_dt = dt.astimezone(IST_OFFSET)
    fmt = "%d %b %Y, %I:%M:%S %p" if include_seconds else "%d %b %Y, %I:%M %p"
    out = ist_dt.strftime(fmt)
    return f"{out} IST" if include_timezone else out


def format_activity_label_en(action_raw: Optional[str]) -> str:
    """Return a clean English activity title from an action identifier."""
    key = str(action_raw or "ACCOUNT_ACTIVITY").strip().upper()
    if key in ACTIVITY_LABELS:
        return ACTIVITY_LABELS[key]
    return key.replace("_", " ").title()


def _format_score(val: Any, fallback: float) -> str:
    try:
        num = float(val)
        return f"{num:.1f}/100"
    except Exception:
        return f"{fallback:.1f}/100"


def format_audit_reason_en(
    action_raw: Optional[str],
    status: Optional[str] = None,
    risk_level: Optional[str] = None,
    trust_level: Optional[str] = None,
    raw_details: Any = None,
) -> str:
    """Translate machine-readable JSON details and action codes into plain English."""
    action = str(action_raw or "").strip().upper()
    details = parse_details_dict(raw_details) or {}
    raw_reason = str(details.get("reason") or "").strip()
    reason_key = raw_reason.lower()
    trust_status_key = str(details.get("trust_status") or "").strip().lower()

    if reason_key == "risk_score_low" or (
        trust_status_key == "healthy" and reason_key in ("", "risk_score_low", "healthy", "normal")
    ):
        risk_str = _format_score(details.get("risk_score"), 0.0)
        trust_str = _format_score(details.get("trust_score"), 100.0)
        return (
            f"Normal risk level ({risk_str}) and healthy trust score ({trust_str}). "
            "The user satisfies Zero-Trust security requirements."
        )

    if reason_key == "session_inactive" or str(details.get("status") or "").lower() == "locked":
        return "The session was automatically locked after exceeding the configured inactivity timeout."

    if reason_key == "invalid_credentials":
        return "Sign-in attempt failed because the provided credentials were incorrect."

    if reason_key == "mfa_verified":
        return "Multi-factor authentication was verified successfully."

    if reason_key == "session_resumed":
        method = details.get("verification_method")
        if method == "SECRET_PIN":
            return "The locked session was restored after 6-digit Secure PIN re-authentication."
        if method == "PASSWORD":
            return "The locked session was restored after password re-authentication."
        return "The session was restored successfully after re-authentication."

    if action == "ADMIN_ACTIVITY_STATEMENT_DOWNLOADED":
        since_dt = _parse_datetime(details.get("since"))
        until_dt = _parse_datetime(details.get("until"))
        if since_dt and until_dt:
            fmt_name = str(details.get("format") or "report").upper()
            count = details.get("record_count")
            count_part = f" ({count} activity records)" if isinstance(count, int) else ""
            return (
                f"Exported user activity statement in {fmt_name} format covering "
                f"{since_dt.astimezone(IST_OFFSET).strftime('%d %b %Y')} to "
                f"{until_dt.astimezone(IST_OFFSET).strftime('%d %b %Y')}{count_part}."
            )

    mapping: Dict[str, str] = {
        "SESSION_CREATED": "A new Zero Trust authenticated session was established.",
        "SESSION_REVOKED": "Active session was terminated cleanly upon sign-out or administrative revocation.",
        "USER_LOGOUT": "User signed out cleanly and invalidated the active session.",
        "LOGOUT": "User signed out cleanly and invalidated the active session.",
        "USER_REGISTERED": "New account registered and email verification was initiated.",
        "USER_REGISTRATION": "New account registered and email verification was initiated.",
        "EMAIL_VERIFIED": "Registered email address was verified successfully.",
        "EMAIL_VERIFIED_CODE": "Registered email address was verified using a confirmation code.",
        "LOGIN_SUCCESS": "Primary credentials verified; session proceeded to Zero Trust policy evaluation.",
        "LOGIN_SUCCESS_MFA_COMPLETED": "Multi-factor authentication completed and session trust verified.",
        "LOGIN_DENIED_BY_POLICY": "Sign-in was blocked by Zero Trust security policy rules due to elevated risk.",
        "PASSWORD_RESET_OTP_REQUESTED": "Password reset verification OTP was requested via Neon Auth.",
        "PASSWORD_RESET_SUCCESS": "Account password was reset and active sessions were revoked.",
        "FORGOT_PIN_REQUESTED": "6-digit Secure PIN recovery OTP was requested via Neon Auth.",
        "PIN_RESET_SUCCESS": "6-digit Secure PIN was reset and active sessions were revoked.",
        "SECURE_PIN_CONFIGURED": "Permanent 6-digit Secure PIN factor was configured for MFA.",
        "PIN_VERIFIED": "6-digit Secure PIN verification succeeded.",
        "PIN_VERIFICATION_FAILED": "6-digit Secure PIN verification failed.",
        "PIN_CHANGED_BY_USER": "User updated their 6-digit Secure PIN from account settings.",
        "PIN_SETUP_TOKEN_ISSUED": "Short-lived 15-minute Secure PIN setup token was issued.",
        "PROFILE_UPDATED": "User updated permissible profile details with audit logging.",
        "INACTIVITY_THRESHOLD_UPDATED": "User updated session inactivity lock timeout threshold.",
        "ADMIN_POLICY_CREATED": "Administrator created a new Zero Trust access policy.",
        "ADMIN_POLICY_UPDATED": "Administrator updated an existing Zero Trust access policy.",
        "ADMIN_POLICY_DELETED": "Administrator deleted a Zero Trust access policy.",
        "ADMIN_USER_DELETED": "Administrator deleted a user account while preserving audit history.",
        "ADMIN_USER_SUSPENDED": "Administrator suspended the user account under security governance.",
        "ADMIN_USER_RESTORED": "Administrator restored the suspended user account.",
        "ADMIN_USER_BLOCKED": "Administrator blocked the user account.",
        "ADMIN_USER_UNBLOCKED": "Administrator unblocked the user account.",
    }
    if action in mapping:
        base = mapping[action]
        if action in ("ADMIN_POLICY_CREATED", "ADMIN_POLICY_UPDATED", "ADMIN_POLICY_DELETED") and details.get("name"):
            return f'{base[:-1]} ("{details["name"]}").'
        if action == "PROFILE_UPDATED" and details.get("new_name"):
            return f'User updated profile display name to "{details["new_name"]}".'
        if action == "INACTIVITY_THRESHOLD_UPDATED" and details.get("new_threshold_seconds"):
            return f'User updated session inactivity timeout to {details["new_threshold_seconds"]} seconds.'
        return base

    if raw_reason and not raw_reason.startswith("{"):
        return raw_reason

    summary_parts: List[str] = []
    for k, v in details.items():
        lk = str(k).lower()
        if lk in SENSITIVE_KEYS or v is None or v == "":
            continue
        label = str(k).replace("_", " ").title()
        if isinstance(v, bool):
            val_str = "Yes" if v else "No"
        elif isinstance(v, (dict, list)):
            continue
        else:
            val_str = str(v)
        summary_parts.append(f"{label}: {val_str}")
    if summary_parts:
        return ". ".join(summary_parts[:4]) + "."

    if isinstance(raw_details, str) and raw_details.strip() and not raw_details.strip().startswith("{"):
        return raw_details.strip()

    label = format_activity_label_en(action)
    rk = (risk_level or "LOW").upper()
    tl = (trust_level or "TRUSTED").upper()
    st = (status or "RECORDED").lower()
    return f"{label} completed with status {st} (Risk: {rk}, Trust: {tl})."


def build_activity_statement_pdf(
    records: List[Dict[str, Any]],
    period: str,
    since_iso: str,
    until_iso: str,
    generated_at_iso: str,
    target_user_label: str = "All Users (Entire Workspace)",
) -> bytes:
    """Render a clean, professional multi-page PDF User Activity Statement with zero raw JSON."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title="Adaptive Zero Trust-AI Framework — User Activity Statement",
        author="Adaptive Zero Trust-AI Security Operations",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "StatementTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=19,
        textColor=colors.HexColor("#F8FAFC"),
        alignment=0,
    )
    subtitle_style = ParagraphStyle(
        "StatementSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#94A3B8"),
    )
    meta_label_style = ParagraphStyle(
        "MetaLabel",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#475569"),
    )
    meta_val_style = ParagraphStyle(
        "MetaVal",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#0F172A"),
    )
    cell_style = ParagraphStyle(
        "TableCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=10.5,
        textColor=colors.HexColor("#1E293B"),
        wordWrap="CJK",
    )
    header_cell_style = ParagraphStyle(
        "TableHeader",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#FFFFFF"),
    )

    elements: List[Any] = []

    # Top Header Banner
    banner_table = Table(
        [
            [
                Paragraph("ADAPTIVE ZERO TRUST-AI FRAMEWORK", subtitle_style),
            ],
            [
                Paragraph("User Activity Statement & Compliance Audit Report", title_style),
            ],
            [
                Paragraph(
                    f"Verified telemetry statement generated on {escape(format_timestamp_ist(generated_at_iso))}",
                    subtitle_style,
                ),
            ],
        ],
        colWidths=[269 * mm],
    )
    banner_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0F172A")),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (0, 0), 10),
                ("BOTTOMPADDING", (0, -1), (-1, -1), 10),
                ("TOPPADDING", (0, 1), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, 1), 2),
            ]
        )
    )
    elements.append(banner_table)
    elements.append(Spacer(1, 5 * mm))

    # Metadata Summary Box
    meta_rows = [
        [
            Paragraph("REPORTING PERIOD", meta_label_style),
            Paragraph("REPORTING WINDOW (IST)", meta_label_style),
            Paragraph("ACCOUNT SCOPE", meta_label_style),
            Paragraph("TOTAL EVENTS", meta_label_style),
        ],
        [
            Paragraph(escape(period.upper()), meta_val_style),
            Paragraph(
                f"{escape(format_timestamp_ist(since_iso, include_seconds=False, include_timezone=False))} to "
                f"{escape(format_timestamp_ist(until_iso, include_seconds=False, include_timezone=True))}",
                meta_val_style,
            ),
            Paragraph(escape(target_user_label), meta_val_style),
            Paragraph(f"{len(records)} verified records", meta_val_style),
        ],
    ]
    meta_table = Table(meta_rows, colWidths=[38 * mm, 112 * mm, 79 * mm, 40 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#CBD5E1")),
                ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#E2E8F0")),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    elements.append(meta_table)
    elements.append(Spacer(1, 5 * mm))

    # Activity Table
    col_widths = [38 * mm, 42 * mm, 38 * mm, 20 * mm, 26 * mm, 25 * mm, 80 * mm]
    table_data: List[List[Any]] = [
        [
            Paragraph("Timestamp (IST)", header_cell_style),
            Paragraph("User Identity", header_cell_style),
            Paragraph("Activity", header_cell_style),
            Paragraph("Status", header_cell_style),
            Paragraph("Risk / Trust", header_cell_style),
            Paragraph("Source IP", header_cell_style),
            Paragraph("Security Explanation", header_cell_style),
        ]
    ]

    if not records:
        table_data.append(
            [
                Paragraph("No recorded activity events were found within the selected reporting window.", cell_style),
                "",
                "",
                "",
                "",
                "",
                "",
            ]
        )
    else:
        for rec in records:
            ts_label = format_timestamp_ist(rec.get("timestamp"))
            email = str(rec.get("email") or "").strip()
            name = str(rec.get("name") or "").strip()
            if email and email.lower() != "system":
                user_text = f"{name}\n({email})" if name and name.lower() != "system" else email
            else:
                user_text = "System / Automated"
            action_label = format_activity_label_en(rec.get("action"))
            status_text = str(rec.get("status") or "SUCCESS").upper()
            risk_lvl = str(rec.get("risk_level") or "LOW").upper()
            trust_lvl = str(rec.get("trust_level") or "TRUSTED").upper()
            ip_addr = str(rec.get("ip_address") or "Unavailable")
            explanation = format_audit_reason_en(
                rec.get("action"),
                status=status_text,
                risk_level=risk_lvl,
                trust_level=trust_lvl,
                raw_details=rec.get("details"),
            )

            table_data.append(
                [
                    Paragraph(escape(ts_label), cell_style),
                    Paragraph(escape(user_text).replace("\n", "<br/>"), cell_style),
                    Paragraph(escape(action_label), cell_style),
                    Paragraph(escape(status_text), cell_style),
                    Paragraph(escape(f"{risk_lvl} / {trust_lvl}"), cell_style),
                    Paragraph(escape(ip_addr), cell_style),
                    Paragraph(escape(explanation), cell_style),
                ]
            )

    activity_table = Table(table_data, colWidths=col_widths, repeatRows=1)
    tbl_styles: List[Any] = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#CBD5E1")),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#E2E8F0")),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]
    if not records:
        tbl_styles.append(("SPAN", (0, 1), (-1, 1)))
    activity_table.setStyle(TableStyle(tbl_styles))
    elements.append(activity_table)

    def _draw_footer(canvas, doc_obj):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(
            14 * mm,
            8 * mm,
            "Adaptive Zero Trust-AI Framework · Confidential Security Operations Compliance Statement",
        )
        canvas.drawRightString(283 * mm, 8 * mm, f"Page {doc_obj.page}")
        canvas.restoreState()

    doc.build(elements, onFirstPage=_draw_footer, onLaterPages=_draw_footer)
    return buf.getvalue()
