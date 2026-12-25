import { formatTimestampIST } from './date-utils'

export interface AuditFormatterInput {
  action_type?: string | null
  action?: string | null
  status?: string | null
  reason?: string | null
  details?: unknown
  risk_level?: string | null
  trust_level?: string | null
  user_email?: string | null
  email?: string | null
  ip_address?: string | null
  created_at?: string | null
  recorded_at?: string | null
  timestamp?: string | null
}

const SENSITIVE_KEYS = new Set([
  'password',
  'password_hash',
  'new_password',
  'current_password',
  'secret_pin',
  'pin',
  'pin_hash',
  'confirm_pin',
  'otp',
  'code',
  'recovery_code',
  'token',
  'access_token',
  'refresh_token',
  'challenge_token',
  'pin_setup_token',
  'token_hash',
  'token_jti',
  'jti',
  'authorization',
  'cookie',
  'secret',
])

const ACTIVITY_LABELS: Record<string, { label: string; category: string }> = {
  USER_REGISTERED: { label: 'Account Registration', category: 'Registration' },
  USER_REGISTRATION: { label: 'Account Registration', category: 'Registration' },
  EMAIL_VERIFIED: { label: 'Email Verification', category: 'Registration' },
  EMAIL_VERIFIED_CODE: { label: 'Email Verification Code Confirmed', category: 'Registration' },
  LOGIN_SUCCESS: { label: 'User Login', category: 'Authentication' },
  LOGIN_SUCCESS_MFA_COMPLETED: { label: 'MFA-Verified Login', category: 'MFA Verification' },
  LOGIN_FAILED: { label: 'Failed Login Attempt', category: 'Security Alert' },
  LOGIN_DENIED_BY_POLICY: { label: 'Login Restricted by Policy', category: 'Security Alert' },
  LOGOUT: { label: 'User Logout', category: 'Session Termination' },
  USER_LOGOUT: { label: 'User Logout', category: 'Session Termination' },
  PASSWORD_RESET_OTP_REQUESTED: { label: 'Password Reset OTP Requested', category: 'Account Recovery' },
  PASSWORD_RESET_SUCCESS: { label: 'Password Reset Completed', category: 'Account Recovery' },
  PASSWORD_CHANGED: { label: 'Password Changed', category: 'Password Changes' },
  FORGOT_PIN_REQUESTED: { label: 'Secure PIN Recovery Requested', category: 'Account Recovery' },
  SECURE_PIN_CONFIGURED: { label: 'Secure PIN Setup', category: 'PIN Setup & Verification' },
  PIN_SETUP_TOKEN_ISSUED: { label: 'PIN Setup Token Issued', category: 'PIN Setup & Verification' },
  PIN_SETUP_TOKEN_DENIED: { label: 'PIN Setup Token Denied', category: 'Security Alert' },
  PIN_VERIFIED: { label: 'Secure PIN Verified', category: 'PIN Setup & Verification' },
  PIN_VERIFICATION_FAILED: { label: 'Secure PIN Verification Failed', category: 'Security Alert' },
  PIN_CHANGED_BY_USER: { label: 'Secure PIN Updated', category: 'PIN Setup & Verification' },
  PIN_RESET_SUCCESS: { label: 'Secure PIN Recovered', category: 'Account Recovery' },
  MFA_VERIFIED: { label: 'MFA Factor Verified', category: 'MFA Verification' },
  MFA_STEP_UP_VERIFIED: { label: 'Step-Up MFA Verified', category: 'MFA Verification' },
  SESSION_CREATED: { label: 'Session Created', category: 'Session Lifecycle' },
  SESSION_REVOKED: { label: 'Session Terminated', category: 'Session Termination' },
  SESSION_LOCKED: { label: 'Session Locked', category: 'Session Protection' },
  SESSION_LOCKED_INACTIVITY: { label: 'Session Locked (Inactivity)', category: 'Security Alert' },
  SESSION_INACTIVITY_LOCK: { label: 'Session Locked (Inactivity)', category: 'Security Alert' },
  SESSION_UNLOCKED: { label: 'Session Resumed', category: 'Session Lifecycle' },
  SESSION_UNLOCK_FAILED: { label: 'Session Unlock Failed', category: 'Security Alert' },
  DEVICE_REGISTERED: { label: 'Device Registered', category: 'Device Registration' },
  PROFILE_UPDATED: { label: 'Security Profile Updated', category: 'Account Activity' },
  ADMIN_USER_DELETED: { label: 'User Account Deleted', category: 'Administration' },
  ADMIN_USER_SUSPENDED: { label: 'User Account Suspended', category: 'Administration' },
  ADMIN_USER_RESTORED: { label: 'User Account Restored', category: 'Administration' },
  ADMIN_USER_BLOCKED: { label: 'User Account Blocked', category: 'Administration' },
  ADMIN_USER_UNBLOCKED: { label: 'User Account Unblocked', category: 'Administration' },
  ADMIN_ACTIVITY_STATEMENT_DOWNLOADED: { label: 'Activity Statement Generated', category: 'Compliance Reports' },
  ADMIN_POLICY_CREATED: { label: 'Security Policy Created', category: 'Policy Governance' },
  ADMIN_POLICY_UPDATED: { label: 'Security Policy Updated', category: 'Policy Governance' },
  ADMIN_POLICY_DELETED: { label: 'Security Policy Deleted', category: 'Policy Governance' },
  THREAT_SIMULATION_EXECUTED: { label: 'Threat Simulation Executed', category: 'Security Testing' },
}

export function formatActivityLabel(actionRaw?: string | null): { label: string; category: string } {
  const key = String(actionRaw || 'ACCOUNT_ACTIVITY').trim().toUpperCase()
  if (ACTIVITY_LABELS[key]) return ACTIVITY_LABELS[key]
  return {
    label: key.replace(/_/g, ' ').toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase()),
    category:
      key.includes('ALERT') || key.includes('FAIL') || key.includes('DENY')
        ? 'Security Alert'
        : key.includes('ADMIN')
        ? 'Administration'
        : 'Account Activity',
  }
}

export function parseAuditDetailsObject(rawDetails: unknown): Record<string, any> | null {
  if (!rawDetails) return null
  if (typeof rawDetails === 'object' && !Array.isArray(rawDetails)) {
    return rawDetails as Record<string, any>
  }
  if (typeof rawDetails === 'string') {
    const trimmed = rawDetails.trim()
    if (!trimmed || trimmed === '{}' || trimmed === 'null') return null
    if (trimmed.startsWith('{') && trimmed.endsWith('}')) {
      try {
        const parsed = JSON.parse(trimmed)
        if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
          return parsed as Record<string, any>
        }
      } catch {
        // Not valid JSON object; fall through cleanly
      }
    }
  }
  return null
}

function formatReadableDateLong(raw: unknown): string | null {
  if (!raw || typeof raw !== 'string') return null
  const normalized = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(raw) && !/[Zz]|[+-]\d{2}:?\d{2}$/.test(raw)
    ? `${raw}Z`
    : raw
  const d = new Date(normalized)
  if (Number.isNaN(d.getTime())) return null
  try {
    return new Intl.DateTimeFormat('en-US', {
      timeZone: 'Asia/Kolkata',
      month: 'long',
      day: 'numeric',
      year: 'numeric',
    }).format(d)
  } catch {
    return formatTimestampIST(raw)
  }
}

function formatKeyLabel(key: string): string {
  return key
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase())
}

function formatScalarValue(key: string, val: unknown): string {
  if (val === null || val === undefined || val === '') return 'Unavailable'
  if (typeof val === 'boolean') return val ? 'Yes' : 'No'
  if (Array.isArray(val)) {
    return val.map((item) => formatScalarValue(key, item)).join(', ')
  }
  if (typeof val === 'object') {
    const nested = extractAuditKeyValues(val)
    return nested.map((n) => `${n.label}: ${n.value}`).join('; ') || 'Recorded'
  }
  const str = String(val)
  if (
    (key.includes('at') || key === 'since' || key === 'until' || key === 'timestamp') &&
    /^\d{4}-\d{2}-\d{2}/.test(str)
  ) {
    const formatted = formatTimestampIST(str)
    if (formatted !== 'Unavailable') return formatted
  }
  return str
}

export function extractAuditKeyValues(rawDetails: unknown): Array<{ label: string; value: string }> {
  const obj = parseAuditDetailsObject(rawDetails)
  if (!obj) {
    if (typeof rawDetails === 'string' && rawDetails.trim() && !rawDetails.trim().startsWith('{')) {
      return [{ label: 'Summary', value: rawDetails.trim() }]
    }
    return []
  }

  const pairs: Array<{ label: string; value: string }> = []
  for (const [k, v] of Object.entries(obj)) {
    const lowerKey = k.toLowerCase()
    if (SENSITIVE_KEYS.has(lowerKey)) continue
    if (v === null || v === undefined || v === '') continue
    pairs.push({
      label: formatKeyLabel(k),
      value: formatScalarValue(lowerKey, v),
    })
  }
  return pairs
}

export function formatReportStatementRange(rawDetails: unknown, periodFallback?: string | null): string | null {
  const obj = parseAuditDetailsObject(rawDetails)
  if (!obj) return null
  const since = obj.since
  const until = obj.until
  if (since && until) {
    const startLabel = formatReadableDateLong(String(since))
    const endLabel = formatReadableDateLong(String(until))
    if (startLabel && endLabel) {
      const countText =
        typeof obj.record_count === 'number'
          ? ` (${obj.record_count} recorded ${obj.record_count === 1 ? 'activity' : 'activities'})`
          : ''
      const fmtText = obj.format ? ` in ${String(obj.format).toUpperCase()} format` : ''
      return `Report covers security activities recorded between ${startLabel} and ${endLabel}${fmtText}${countText}.`
    }
  }
  if (periodFallback) {
    return `Report covers security activities for the configured ${periodFallback} period.`
  }
  return null
}

export function formatAuditReason(event: AuditFormatterInput): string {
  const action = String(event.action_type || event.action || '').trim().toUpperCase()
  const detailsObj = parseAuditDetailsObject(event.details)
  const rawReason = String(
    detailsObj?.reason ?? event.reason ?? ''
  ).trim()
  const reasonKey = rawReason.toLowerCase()

  // Explicit reason-code interpretations
  if (
    reasonKey === 'risk_score_low' ||
    (String(detailsObj?.trust_status || '').toLowerCase() === 'healthy' &&
      (!reasonKey || reasonKey === 'risk_score_low' || reasonKey === 'healthy' || reasonKey === 'normal'))
  ) {
    const riskScore =
      typeof detailsObj?.risk_score === 'number' && Number.isFinite(detailsObj.risk_score)
        ? detailsObj.risk_score.toFixed(1)
        : '0.0'
    const trustScore =
      typeof detailsObj?.trust_score === 'number' && Number.isFinite(detailsObj.trust_score)
        ? detailsObj.trust_score.toFixed(1)
        : '100.0'
    return `Normal risk level (${riskScore}/100) and healthy trust score (${trustScore}/100). The user satisfies Zero-Trust security requirements.`
  }
  if (reasonKey === 'session_inactive' || detailsObj?.status === 'locked') {
    return 'Your session was automatically locked because there was no activity for the configured inactivity period.'
  }
  if (reasonKey === 'invalid_credentials') {
    return 'Sign-in failed because the entered credentials were incorrect.'
  }
  if (reasonKey === 'mfa_verified') {
    return 'Multi-factor authentication was successfully verified.'
  }
  if (reasonKey === 'session_resumed') {
    const methodLabel =
      detailsObj?.verification_method === 'SECRET_PIN'
        ? ' using your 6-digit Secure PIN'
        : detailsObj?.verification_method === 'PASSWORD'
        ? ' using your account password'
        : ''
    return `Your session was successfully restored after re-authentication${methodLabel}.`
  }

  // Statement preview range formatting
  if (action === 'ADMIN_ACTIVITY_STATEMENT_DOWNLOADED') {
    const rangeMsg = formatReportStatementRange(detailsObj, detailsObj?.period)
    if (rangeMsg) return rangeMsg
  }

  // Action-based authoritative human descriptions
  switch (action) {
    case 'SESSION_INACTIVITY_LOCK':
    case 'SESSION_LOCKED_INACTIVITY': {
      const idle = detailsObj?.idle_seconds
      const threshold = detailsObj?.threshold
      if (typeof idle === 'number' && typeof threshold === 'number') {
        return `Your session was automatically locked after ${idle} seconds of inactivity (configured limit: ${threshold} seconds).`
      }
      return 'Your session was automatically locked because there was no activity for the configured inactivity period.'
    }
    case 'SESSION_LOCKED':
      return rawReason
        ? `Session was locked (${rawReason}). Re-authentication is required to continue.`
        : 'Session was locked and requires re-authentication to resume.'
    case 'SESSION_UNLOCKED': {
      const method =
        detailsObj?.verification_method === 'SECRET_PIN'
          ? ' using your 6-digit Secure PIN'
          : detailsObj?.verification_method === 'PASSWORD'
          ? ' using your account password'
          : ''
      return `Your session was successfully restored after re-authentication${method}.`
    }
    case 'SESSION_UNLOCK_FAILED':
      return 'Session unlock failed because the submitted Secure PIN or password was incorrect.'
    case 'SESSION_CREATED':
      return 'A new Zero Trust authenticated session was established.'
    case 'SESSION_REVOKED':
    case 'USER_LOGOUT':
    case 'LOGOUT':
      return 'Active session was terminated cleanly upon sign-out or revocation.'
    case 'USER_REGISTERED':
    case 'USER_REGISTRATION':
      return 'New operator account registered and email verification dispatched.'
    case 'EMAIL_VERIFIED':
    case 'EMAIL_VERIFIED_CODE':
      return 'Registered email address was verified successfully.'
    case 'LOGIN_SUCCESS':
      return 'Primary password credentials verified; session proceeded to MFA check.'
    case 'LOGIN_SUCCESS_MFA_COMPLETED': {
      const trust = detailsObj?.trust_score
      const trustText = typeof trust === 'number' ? ` with trust score ${trust.toFixed(1)}/100` : ''
      return `Multi-factor authentication was successfully verified${trustText}.`
    }
    case 'LOGIN_FAILED':
      return rawReason
        ? `Sign-in attempt failed (${rawReason}).`
        : 'Sign-in failed because the entered credentials were incorrect.'
    case 'LOGIN_DENIED_BY_POLICY':
      return 'Sign-in was denied by the Zero Trust security policy engine due to elevated risk.'
    case 'PASSWORD_RESET_OTP_REQUESTED':
      return 'Password reset verification OTP requested via Neon Auth.'
    case 'PASSWORD_RESET_SUCCESS':
      return 'Account password was reset via Neon Auth and all active sessions were revoked.'
    case 'FORGOT_PIN_REQUESTED':
      return '6-digit Secure PIN recovery OTP was requested via Neon Auth.'
    case 'PIN_RESET_SUCCESS':
      return '6-digit Secure PIN was successfully reset and existing sessions were revoked.'
    case 'SECURE_PIN_CONFIGURED':
      return 'Permanent 6-digit Secure PIN factor was configured for multi-factor authentication.'
    case 'PIN_VERIFIED':
      return '6-digit Secure PIN factor was verified successfully.'
    case 'PIN_VERIFICATION_FAILED': {
      const attempt = detailsObj?.attempt
      if (attempt) {
        return `6-digit Secure PIN verification failed (attempt ${attempt} of 5).`
      }
      return '6-digit Secure PIN verification failed.'
    }
    case 'PIN_CHANGED_BY_USER':
      return '6-digit Secure PIN was updated from account security settings.'
    case 'PIN_SETUP_TOKEN_ISSUED':
      return 'A short-lived 15-minute Secure PIN setup token was issued after verification.'
    case 'ADMIN_USER_DELETED': {
      const targetEmail = detailsObj?.email || detailsObj?.deleted_user_id
      return targetEmail
        ? `Administrator deleted user account ${targetEmail} while preserving audit trail integrity.`
        : 'Administrator deleted a user account.'
    }
    case 'ADMIN_USER_SUSPENDED':
      return 'Administrator temporarily suspended the user account.'
    case 'ADMIN_USER_RESTORED':
      return 'Administrator restored the suspended user account.'
    case 'ADMIN_USER_BLOCKED':
      return 'Administrator blocked the user account under security policy enforcement.'
    case 'ADMIN_USER_UNBLOCKED':
      return 'Administrator unblocked the user account.'
    case 'ADMIN_POLICY_CREATED':
      return detailsObj?.name
        ? `Administrator created Zero Trust policy "${detailsObj.name}".`
        : 'Administrator created a new Zero Trust security policy.'
    case 'ADMIN_POLICY_UPDATED':
      return detailsObj?.name
        ? `Administrator updated Zero Trust policy "${detailsObj.name}".`
        : 'Administrator updated a Zero Trust security policy.'
    case 'ADMIN_POLICY_DELETED':
      return detailsObj?.name
        ? `Administrator deleted Zero Trust policy "${detailsObj.name}".`
        : 'Administrator deleted a Zero Trust security policy.'
    default: {
      if (rawReason && !rawReason.startsWith('{')) {
        return rawReason
      }
      const pairs = extractAuditKeyValues(detailsObj)
      if (pairs.length > 0) {
        return pairs.map((p) => `${p.label}: ${p.value}`).join(' · ')
      }
      if (typeof event.details === 'string' && event.details.trim() && !event.details.trim().startsWith('{')) {
        return event.details.trim()
      }
      const { label } = formatActivityLabel(action)
      const statusText = event.status ? ` (${String(event.status).toLowerCase()})` : ''
      return `${label} recorded${statusText}.`
    }
  }
}

export function formatReportStatementPreview(record: {
  action?: string | null
  action_type?: string | null
  details?: unknown
  timestamp?: string | null
  email?: string | null
  status?: string | null
  risk_level?: string | null
}): string {
  const obj = parseAuditDetailsObject(record.details)
  if (obj && obj.since && obj.until) {
    const rangeMsg = formatReportStatementRange(obj, obj.period)
    if (rangeMsg) return rangeMsg
  }
  return formatAuditReason(record)
}
