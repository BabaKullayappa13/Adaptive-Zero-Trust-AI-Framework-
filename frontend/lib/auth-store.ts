'use client'

import { create } from 'zustand'

export interface User {
  id: string
  email: string
  name?: string
  role?: string
  mfa_enabled: boolean
  pin_configured: boolean
  email_verified?: boolean
  created_at: string
}

export interface LoginEvaluationData {
  status: 'EVALUATION_IN_PROGRESS' | 'EVALUATION_SUCCESSFUL' | 'NORMAL_ACTIVITY_DETECTED' | 'ANOMALOUS_ACTIVITY_DETECTED' | 'ACCESS_RESTRICTED_BY_POLICY' | 'MODEL_UNAVAILABLE' | 'EVALUATION_FAILED' | string
  trust_score: number
  risk_score: number
  trust_level: string
  risk_level: string
  confidence_score: number
  ai_anomaly_status: string
  ai_anomaly_score: number
  model_status: string
  model_version: string
  policy_decision: string
  action_required: string
  reasons: string[]
}

export interface LoginResult {
  status: 'SUCCESS' | 'MFA_REQUIRED'
  challenge_token?: string
  challenge_type?: string
  risk_level?: string
  risk_score?: number
  is_new_device?: boolean
  secure_pin_configured?: boolean
  email_verified?: boolean
  message?: string
  access_token?: string
  refresh_token?: string
  session_id?: number
  user?: User
  trust_score?: number
  evaluation?: LoginEvaluationData
}

export interface MfaFactorsResponse {
  email: string
  name?: string
  factors: {
    email_identity?: { active: boolean; name: string }
    email_verified?: { active: boolean; name: string }
    password_active: { active: boolean; name: string }
    secure_pin: { active: boolean; name: string; last_updated: string }
    continuous_telemetry?: { active: boolean; name: string }
  }
}

interface AuthState {
  user: User | null
  accessToken: string | null
  sessionId: number | null
  challengeToken: string | null
  isLoading: boolean
  isInitialized: boolean
  error: string | null

  // Core Authentication & Registration
  register: (email: string, password: string, name?: string, secretPin?: string) => Promise<any>
  verifyEmail: (email: string, code?: string, token?: string) => Promise<any>
  checkVerification: (email: string) => Promise<{ status: string; email_verified: boolean; secure_pin_configured: boolean; message?: string }>
  resendEmailVerification: (email: string) => Promise<any>
  setupSecurePin: (email: string, secretPin: string, confirmPin: string) => Promise<any>
  requestPinSetupToken: (email: string, password?: string) => Promise<any>
  getSecurePinStatus: (email: string) => Promise<{ exists: boolean; secure_pin_configured: boolean; email_verified: boolean; pin_enrollment_eligible?: boolean; pin_enrollment_expires_at?: string | null }>

  // Multi-Factor Authentication Progression
  login: (email: string, password: string, secretPin?: string, totpCode?: string, telemetry?: Record<string, any>) => Promise<LoginResult>
  verifySecurePin: (email: string, secretPin: string, challengeToken?: string) => Promise<boolean>
  loginMfaComplete: (email: string, challengeToken?: string, secretPin?: string, telemetry?: Record<string, any>) => Promise<LoginResult>
  verifyPinChallenge: (challengeToken: string, secretPin: string) => Promise<void>

  // Recovery & Factor Management
  forgotSecurePin: (email: string) => Promise<ForgotSecurePinResponse>
  verifySecurePinOtp: (email: string, otp: string) => Promise<{ status: string; verified?: boolean; message: string; email?: string }>
  resetSecurePin: (email: string | undefined, newSecretPin: string, confirmNewSecretPin: string) => Promise<any>
  changeSecurePin: (currentPassword: string, newSecretPin: string, confirmNewSecretPin: string) => Promise<any>
  getMfaFactors: () => Promise<MfaFactorsResponse | null>

  logout: () => Promise<void>
  loadUser: () => Promise<void>
  setSessionId: (id: number | null) => void
  updateUserProfileLocal: (patch: Partial<User>) => void
}

const TOKEN_KEY = 'azt_access_token'
const REFRESH_KEY = 'azt_refresh_token'
const USER_KEY = 'azt_user_profile'
const SESSION_KEY = 'azt_session_id'

async function readApiResponse<T = Record<string, unknown>>(response: Response): Promise<T> {
  const contentType = response.headers.get('content-type') || ''
  const raw = await response.text()
  if (!raw.trim()) return {} as T
  if (contentType.includes('application/json')) {
    try {
      return JSON.parse(raw) as T
    } catch {
      throw new Error('The security service returned malformed JSON.')
    }
  }
  const message = raw.replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim()
  throw new Error(message ? message.slice(0, 180) : 'The security service returned an unexpected response.')
}

function apiError(data: Record<string, unknown>, fallback: string) {
  return typeof data.detail === 'string' ? data.detail : typeof data.message === 'string' ? data.message : fallback
}

export interface ForgotSecurePinResponse {
  status?: string
  provider?: string
  purpose?: string
  message: string
  email?: string
  cooldown_seconds?: number
  expires_in_seconds?: number
}

export class AuthApiError extends Error {
  status: number
  retryAfter?: number
  code?: string

  constructor(message: string, options: { status?: number; retryAfter?: number; code?: string } = {}) {
    super(message)
    this.name = 'AuthApiError'
    this.status = options.status ?? 0
    this.retryAfter = options.retryAfter
    this.code = options.code
  }
}

function secondsFromMessage(message: string): number | undefined {
  const match = message.match(/(\d+)\s*(?:seconds?|secs?)/i)
  if (!match) return undefined
  const seconds = Number(match[1])
  return Number.isFinite(seconds) && seconds > 0 ? Math.ceil(seconds) : undefined
}

export function getRetryAfterSeconds(error: unknown): number | undefined {
  if (!error || typeof error !== 'object') return undefined
  const candidate = error as { retryAfter?: unknown; message?: unknown }
  if (typeof candidate.retryAfter === 'number' && Number.isFinite(candidate.retryAfter) && candidate.retryAfter > 0) {
    return Math.ceil(candidate.retryAfter)
  }
  if (typeof candidate.message === 'string') {
    return secondsFromMessage(candidate.message)
  }
  return undefined
}

function parseRetryAfterHeader(response: Response): number | undefined {
  const raw = response.headers.get('retry-after')
  if (!raw) return undefined
  const seconds = Number(raw)
  if (Number.isFinite(seconds) && seconds > 0) return Math.ceil(seconds)
  const retryDate = Date.parse(raw)
  if (!Number.isNaN(retryDate)) {
    const diff = Math.ceil((retryDate - Date.now()) / 1000)
    return diff > 0 ? diff : 1
  }
  return undefined
}

function createApiError(response: Response, data: Record<string, unknown>, fallback: string): AuthApiError {
  const message = apiError(data, fallback)
  return new AuthApiError(message, {
    status: response.status,
    retryAfter: parseRetryAfterHeader(response) ?? secondsFromMessage(message),
    code: typeof data.code === 'string' ? data.code : undefined,
  })
}

function normalizeAuthError(error: unknown, fallback: string): AuthApiError {
  if (error instanceof AuthApiError) return error
  if (error instanceof Error) return new AuthApiError(error.message || fallback, { status: 0 })
  return new AuthApiError(fallback, { status: 0 })
}

export function getAuthErrorMessage(error: unknown, fallback: string): string {
  const normalized = normalizeAuthError(error, fallback)
  const message = (normalized.message || '').trim()
  const status = normalized.status

  if (status >= 500) {
    if (message && !/internal server error/i.test(message)) return message
    return 'The authentication service is temporarily unavailable. Please try again in a moment.'
  }
  if (status === 429) {
    return message || 'Too many requests. Please wait before trying again.'
  }
  if (status === 401 || status === 403) {
    return message || 'Authentication failed. Please verify your identity again.'
  }
  if (status === 404) {
    return message || 'We could not find a matching account or recovery session.'
  }
  if (status === 0 && /failed to fetch|networkerror|load failed/i.test(message)) {
    return 'Unable to reach the authentication service. Check your connection and try again.'
  }
  return message || fallback
}

const forgotPinInFlight = new Map<string, Promise<ForgotSecurePinResponse>>()

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  accessToken: null,
  sessionId: null,
  challengeToken: null,
  isLoading: false,
  isInitialized: false,
  error: null,

  setSessionId: (id: number | null) => {
    if (typeof window !== 'undefined' && id) {
      localStorage.setItem(SESSION_KEY, String(id))
    }
    set({ sessionId: id })
  },

  updateUserProfileLocal: (patch: Partial<User>) => {
    const current = get().user
    if (!current) return
    const updated = { ...current, ...patch }
    if (typeof window !== 'undefined') {
      localStorage.setItem(USER_KEY, JSON.stringify(updated))
    }
    set({ user: updated })
  },

  register: async (email: string, password: string, name?: string, secretPin?: string) => {
    set({ isLoading: true, error: null })
    try {
      const res = await fetch('/api/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          email: email.trim(),
          password,
          name: name || 'Operator',
          secret_pin: secretPin ? secretPin.trim() : undefined
        })
      })
      const data = await readApiResponse<Record<string, any>>(res)
      if (!res.ok) {
        throw createApiError(res, data, 'Registration failed')
      }
      set({ isLoading: false })
      return data
    } catch (err: any) {
      set({ isLoading: false, error: err.message || 'Registration failed' })
      throw err
    }
  },

  verifyEmail: async (email: string, code?: string, token?: string) => {
    set({ isLoading: true, error: null })
    try {
      const res = await fetch('/api/auth/verify-email', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          email: email.trim(),
          code: code ? code.trim() : undefined,
          token: token ? token.trim() : undefined
        })
      })
      const data = await readApiResponse<Record<string, any>>(res)
      if (!res.ok || data.success === false) {
        throw new Error(data.message || data.detail || 'Email verification failed')
      }
      if (typeof window !== 'undefined' && data.pin_setup_token) {
        sessionStorage.setItem('azt_pin_setup_token', data.pin_setup_token)
        sessionStorage.setItem('azt_pin_setup_email', email.trim().toLowerCase())
        if (data.pin_setup_expires_at) {
          sessionStorage.setItem('azt_pin_setup_expires_at', data.pin_setup_expires_at)
        }
      }
      set({ isLoading: false })
      return data
    } catch (err: any) {
      set({ isLoading: false, error: err.message || 'Email verification failed' })
      throw err
    }
  },

  checkVerification: async (email: string) => {
    try {
      const res = await fetch(`/api/auth/check-verification?email=${encodeURIComponent(email.trim())}`)
      const data = await readApiResponse<{ status: string; email_verified: boolean; secure_pin_configured: boolean; message?: string }>(res)
      return data
    } catch {
      return {
        status: 'UNKNOWN',
        email_verified: false,
        secure_pin_configured: false,
        message: 'Unable to confirm verification status right now. Please try again.',
      }
    }
  },

  resendEmailVerification: async (email: string) => {
    try {
      const res = await fetch('/api/auth/resend-email-verification', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: email.trim() })
      })
      const data = await readApiResponse<Record<string, any>>(res)
      if (!res.ok || data.success === false) {
        throw createApiError(res, data, 'Failed to resend verification code')
      }
      return data
    } catch (err: any) {
      throw normalizeAuthError(err, 'Failed to resend verification code')
    }
  },

  setupSecurePin: async (email: string, secretPin: string, confirmPin: string) => {
    set({ isLoading: true, error: null })
    try {
      const challengeToken = typeof window !== 'undefined' ? sessionStorage.getItem('azt_pin_setup_token') : null
      const accessToken = get().accessToken || (typeof window !== 'undefined' ? localStorage.getItem(TOKEN_KEY) : null)
      const headers: Record<string, string> = { 'Content-Type': 'application/json' }
      if (accessToken) {
        headers['Authorization'] = `Bearer ${accessToken}`
      }
      const res = await fetch('/api/auth/setup-secure-pin', {
        method: 'POST',
        headers,
        body: JSON.stringify({
          email: email.trim(),
          secret_pin: secretPin.trim(),
          confirm_pin: confirmPin.trim(),
          challenge_token: challengeToken || undefined
        })
      })
      const data = await readApiResponse<Record<string, any>>(res)
      if (!res.ok) {
        if (res.status === 401 && typeof window !== 'undefined') {
          sessionStorage.removeItem('azt_pin_setup_token')
          sessionStorage.removeItem('azt_pin_setup_expires_at')
        }
        throw new Error(data.detail || 'Secure PIN setup failed')
      }
      if (typeof window !== 'undefined') {
        sessionStorage.removeItem('azt_pin_setup_token')
        sessionStorage.removeItem('azt_pin_setup_expires_at')
        sessionStorage.removeItem('azt_pin_setup_email')
      }
      set({ isLoading: false })
      return data
    } catch (err: any) {
      set({ isLoading: false, error: err.message || 'Secure PIN setup failed' })
      throw err
    }
  },

  requestPinSetupToken: async (email: string, password?: string) => {
    set({ isLoading: true, error: null })
    try {
      const accessToken = get().accessToken || (typeof window !== 'undefined' ? localStorage.getItem(TOKEN_KEY) : null)
      const headers: Record<string, string> = { 'Content-Type': 'application/json' }
      if (accessToken) {
        headers['Authorization'] = `Bearer ${accessToken}`
      }
      const res = await fetch('/api/auth/request-pin-setup-token', {
        method: 'POST',
        headers,
        body: JSON.stringify({
          email: email.trim(),
          password: password || undefined
        })
      })
      const data = await readApiResponse<Record<string, any>>(res)
      if (!res.ok) {
        throw new Error(data.detail || 'Failed to issue a fresh PIN setup token')
      }
      if (typeof window !== 'undefined' && data.pin_setup_token) {
        sessionStorage.setItem('azt_pin_setup_token', data.pin_setup_token)
        sessionStorage.setItem('azt_pin_setup_email', email.trim().toLowerCase())
        if (data.pin_setup_expires_at) {
          sessionStorage.setItem('azt_pin_setup_expires_at', data.pin_setup_expires_at)
        }
      }
      set({ isLoading: false })
      return data
    } catch (err: any) {
      set({ isLoading: false, error: err.message || 'Failed to request fresh setup token' })
      throw err
    }
  },

  getSecurePinStatus: async (email: string) => {
    try {
      const res = await fetch(`/api/auth/secure-pin-status?email=${encodeURIComponent(email.trim())}`)
      if (!res.ok) return { exists: false, secure_pin_configured: false, email_verified: false, pin_enrollment_eligible: false }
      return await readApiResponse(res)
    } catch {
      return { exists: false, secure_pin_configured: false, email_verified: false, pin_enrollment_eligible: false }
    }
  },

  verifySecurePin: async (email: string, secretPin: string, challengeToken?: string) => {
    const cToken = challengeToken || get().challengeToken || (typeof window !== 'undefined' ? sessionStorage.getItem('azt_challenge_token') : null)
    const res = await fetch('/api/auth/verify-secure-pin', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email: email.trim(),
        secret_pin: secretPin.trim(),
        challenge_token: cToken || undefined
      })
    })
    const data = await readApiResponse<Record<string, any>>(res)
    if (!res.ok) throw new Error(data.detail || 'Incorrect Secure PIN')
    return true
  },

  loginMfaComplete: async (email: string, challengeToken?: string, secretPin?: string, telemetry?: Record<string, any>): Promise<LoginResult> => {
    set({ isLoading: true, error: null })
    try {
      const cToken = challengeToken || get().challengeToken || (typeof window !== 'undefined' ? sessionStorage.getItem('azt_challenge_token') : null)
      const deviceInfo = typeof window !== 'undefined' ? {
        user_agent: navigator.userAgent,
        screen_width: window.screen.width,
        screen_height: window.screen.height,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
        language: navigator.language,
        platform: navigator.platform
      } : {}

      const res = await fetch('/api/auth/login-mfa-complete', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          email: email.trim(),
          challenge_token: cToken || undefined,
          secret_pin: secretPin ? secretPin.trim() : undefined,
          device_info: deviceInfo,
          telemetry: telemetry || undefined
        })
      })

      const data = await readApiResponse<Record<string, any>>(res)
      if (!res.ok) throw new Error(data.detail || 'Authentication failed')

      if (data.status === 'ACCESS_RESTRICTED_BY_POLICY' || data.evaluation?.policy_decision === 'DENY' || !data.access_token) {
        throw new Error(data.detail || data.message || 'Access denied by Zero Trust security policy.')
      }

      const token = data.access_token
      const user = data.user
      const sessionId = data.session_id

      if (typeof window !== 'undefined') {
        localStorage.setItem(TOKEN_KEY, token)
        if (data.refresh_token) localStorage.setItem(REFRESH_KEY, data.refresh_token)
        localStorage.setItem(USER_KEY, JSON.stringify(user))
        if (sessionId) localStorage.setItem(SESSION_KEY, String(sessionId))
        sessionStorage.removeItem('azt_challenge_token')
        const secureAttr = window.location.protocol === 'https:' ? '; Secure' : ''
        document.cookie = `access_token=${token}; path=/; max-age=3600; SameSite=Lax${secureAttr}`
      }

      set({
        user,
        accessToken: token,
        sessionId: sessionId || 1,
        challengeToken: null,
        isLoading: false,
        isInitialized: true,
        error: null
      })

      return data as LoginResult
    } catch (err: any) {
      set({ isLoading: false, error: err.message || 'MFA completion failed' })
      throw err
    }
  },

  login: async (email: string, password: string, secretPin?: string, totpCode?: string, telemetry?: Record<string, any>): Promise<LoginResult> => {
    set({ isLoading: true, error: null })
    try {
      const deviceInfo = typeof window !== 'undefined' ? {
        user_agent: navigator.userAgent,
        screen_width: window.screen.width,
        screen_height: window.screen.height,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
        language: navigator.language,
        platform: navigator.platform
      } : {}

      const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          email: email.trim(),
          password,
          secret_pin: secretPin?.trim() || undefined,
          totp_code: totpCode?.trim() || undefined,
          device_info: deviceInfo,
          telemetry: telemetry || undefined
        })
      })

      const data = await readApiResponse<Record<string, any>>(res)

      if (!res.ok) {
        const errorMsg = data.detail || 'Invalid email or password.'
        set({ isLoading: false, error: errorMsg })
        throw new Error(errorMsg)
      }

      if (data.status === 'MFA_REQUIRED') {
        const cToken = data.challenge_token || null
        if (typeof window !== 'undefined') {
          if (cToken) sessionStorage.setItem('azt_challenge_token', cToken)
          if (data.pin_setup_token) {
            sessionStorage.setItem('azt_pin_setup_token', data.pin_setup_token)
            sessionStorage.setItem('azt_pin_setup_email', email.trim().toLowerCase())
          }
          if (data.pin_setup_expires_at) {
            sessionStorage.setItem('azt_pin_setup_expires_at', data.pin_setup_expires_at)
          }
        }
        set({ isLoading: false, challengeToken: cToken })
        return data as LoginResult
      }

      const token = data.access_token
      const user = data.user
      const sessionId = data.session_id

      if (typeof window !== 'undefined') {
        localStorage.setItem(TOKEN_KEY, token)
        if (data.refresh_token) localStorage.setItem(REFRESH_KEY, data.refresh_token)
        localStorage.setItem(USER_KEY, JSON.stringify(user))
        if (sessionId) localStorage.setItem(SESSION_KEY, String(sessionId))
        const secureAttr = window.location.protocol === 'https:' ? '; Secure' : ''
        document.cookie = `access_token=${token}; path=/; max-age=3600; SameSite=Lax${secureAttr}`
      }

      set({
        user,
        accessToken: token,
        sessionId: sessionId || 1,
        isLoading: false,
        isInitialized: true,
        error: null
      })

      return data as LoginResult
    } catch (err: any) {
      set({ isLoading: false, error: err.message || 'Login failed' })
      throw err
    }
  },

  verifyPinChallenge: async (challengeToken: string, secretPin: string) => {
    set({ isLoading: true, error: null })
    try {
      const res = await fetch('/api/auth/verify-pin', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          challenge_token: challengeToken,
          secret_pin: secretPin.trim()
        })
      })

      const data = await readApiResponse<Record<string, any>>(res)

      if (!res.ok) {
        const errorMsg = data.detail || 'Secret PIN verification failed.'
        set({ isLoading: false, error: errorMsg })
        throw new Error(errorMsg)
      }

      const token = data.access_token
      const user = data.user
      const sessionId = data.session_id

      if (typeof window !== 'undefined') {
        localStorage.setItem(TOKEN_KEY, token)
        if (data.refresh_token) localStorage.setItem(REFRESH_KEY, data.refresh_token)
        localStorage.setItem(USER_KEY, JSON.stringify(user))
        if (sessionId) localStorage.setItem(SESSION_KEY, String(sessionId))
        sessionStorage.removeItem('azt_challenge_token')
        const secureAttr = window.location.protocol === 'https:' ? '; Secure' : ''
        document.cookie = `access_token=${token}; path=/; max-age=3600; SameSite=Lax${secureAttr}`
      }

      set({
        user,
        accessToken: token,
        sessionId: sessionId || 1,
        isLoading: false,
        isInitialized: true,
        error: null
      })
    } catch (err: any) {
      set({ isLoading: false, error: err.message || 'Verification failed' })
      throw err
    }
  },

  forgotSecurePin: (email: string): Promise<ForgotSecurePinResponse> => {
    const key = email.trim().toLowerCase()
    const inFlight = forgotPinInFlight.get(key)
    if (inFlight) return inFlight

    const request = (async () => {
      set({ isLoading: true, error: null })
      try {
        const token = get().accessToken || (typeof window !== 'undefined' ? localStorage.getItem(TOKEN_KEY) : null)
        const headers: Record<string, string> = { 'Content-Type': 'application/json' }
        if (token) {
          headers.Authorization = `Bearer ${token}`
        }
        const res = await fetch('/api/auth/forgot-secure-pin', {
          method: 'POST',
          credentials: 'include',
          headers,
          body: JSON.stringify({ email: key })
        })
        const data = await readApiResponse<ForgotSecurePinResponse & Record<string, unknown>>(res)
        if (!res.ok) throw createApiError(res, data, 'Failed to request recovery code')
        return data as ForgotSecurePinResponse
      } catch (err) {
        const normalized = normalizeAuthError(err, 'Failed to request recovery code')
        set({ error: normalized.message })
        throw normalized
      } finally {
        set({ isLoading: false })
      }
    })()

    forgotPinInFlight.set(key, request)
    request
      .finally(() => {
        if (forgotPinInFlight.get(key) === request) forgotPinInFlight.delete(key)
      })
      .catch(() => {})
    return request
  },

  verifySecurePinOtp: async (email: string, otp: string) => {
    set({ isLoading: true, error: null })
    try {
      const token = get().accessToken || (typeof window !== 'undefined' ? localStorage.getItem(TOKEN_KEY) : null)
      const headers: Record<string, string> = { 'Content-Type': 'application/json' }
      if (token) {
        headers.Authorization = `Bearer ${token}`
      }
      const res = await fetch('/api/auth/verify-secure-pin-otp', {
        method: 'POST',
        credentials: 'include',
        headers,
        body: JSON.stringify({
          email: email.trim(),
          otp: otp.trim(),
          recovery_code: otp.trim()
        })
      })
      const data = await readApiResponse<{ status: string; verified?: boolean; message: string; email?: string; detail?: string }>(res)
      if (!res.ok) throw createApiError(res, data, 'Unable to verify verification code. Please try again.')
      if (data.verified !== true && data.status !== 'VERIFIED') {
        throw new AuthApiError(data.message || 'Unable to verify verification code. Please try again.', { status: res.status || 400 })
      }
      return data
    } catch (err) {
      const normalized = normalizeAuthError(err, 'Unable to verify verification code. Please try again.')
      set({ error: normalized.message })
      throw normalized
    } finally {
      set({ isLoading: false })
    }
  },

  resetSecurePin: async (email: string | undefined, newSecretPin: string, confirmNewSecretPin: string) => {
    set({ isLoading: true, error: null })
    try {
      const token = get().accessToken || (typeof window !== 'undefined' ? localStorage.getItem(TOKEN_KEY) : null)
      const headers: Record<string, string> = { 'Content-Type': 'application/json' }
      if (token) {
        headers.Authorization = `Bearer ${token}`
      }
      const res = await fetch('/api/auth/reset-secure-pin', {
        method: 'POST',
        credentials: 'include',
        headers,
        body: JSON.stringify({
          email: email?.trim() || undefined,
          new_secret_pin: newSecretPin.trim(),
          confirm_new_secret_pin: confirmNewSecretPin.trim()
        })
      })
      const data = await readApiResponse<Record<string, any>>(res)
      if (!res.ok) throw createApiError(res, data, 'Authentication failed. Please verify your identity again.')

      // Backend revokes all active sessions upon PIN reset; clear local session state
      // immediately so background heartbeats do not trigger a false Session Expired overlay on /auth/login.
      if (typeof window !== 'undefined') {
        localStorage.removeItem(TOKEN_KEY)
        localStorage.removeItem(REFRESH_KEY)
        localStorage.removeItem(USER_KEY)
        localStorage.removeItem(SESSION_KEY)
        sessionStorage.removeItem('azt_challenge_token')
        sessionStorage.removeItem('azt_pin_setup_token')
        sessionStorage.removeItem('azt_pin_setup_expires_at')
        sessionStorage.removeItem('azt_pin_setup_email')
        const secureAttr = window.location.protocol === 'https:' ? '; Secure' : ''
        document.cookie = `access_token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT; SameSite=Lax${secureAttr}`
      }
      set({
        user: null,
        accessToken: null,
        sessionId: null,
        challengeToken: null,
        isInitialized: true,
        error: null,
      })

      return data
    } catch (err) {
      const normalized = normalizeAuthError(err, 'PIN reset failed')
      set({ error: normalized.message })
      throw normalized
    } finally {
      set({ isLoading: false })
    }
  },

  changeSecurePin: async (currentPassword: string, newSecretPin: string, confirmNewSecretPin: string) => {
    const token = get().accessToken
    const res = await fetch('/api/auth/change-secure-pin', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`
      },
      body: JSON.stringify({
        current_password: currentPassword,
        new_secret_pin: newSecretPin.trim(),
        confirm_new_secret_pin: confirmNewSecretPin.trim()
      })
    })
    const data = await readApiResponse<Record<string, any>>(res)
    if (!res.ok) throw new Error(data.detail || 'Failed to change PIN')
    return data
  },

  getMfaFactors: async () => {
    const token = get().accessToken
    if (!token) return null
    try {
      const res = await fetch('/api/auth/mfa-factors', {
        headers: { Authorization: `Bearer ${token}` }
      })
      if (!res.ok) return null
      return await readApiResponse(res)
    } catch {
      return null
    }
  },

  logout: async () => {
    const token = get().accessToken || (typeof window !== 'undefined' ? localStorage.getItem(TOKEN_KEY) : null)
    if (token) {
      try {
        await fetch('/api/auth/logout', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`
          }
        })
      } catch {
        // Ignore logout errors
      }
    }

    if (typeof window !== 'undefined') {
      localStorage.removeItem(TOKEN_KEY)
      localStorage.removeItem(REFRESH_KEY)
      localStorage.removeItem(USER_KEY)
      localStorage.removeItem(SESSION_KEY)
      sessionStorage.removeItem('azt_challenge_token')
      sessionStorage.removeItem('azt_pin_setup_token')
      sessionStorage.removeItem('azt_pin_setup_expires_at')
      sessionStorage.removeItem('azt_pin_setup_email')
      const secureAttr = window.location.protocol === 'https:' ? '; Secure' : ''
      document.cookie = `access_token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT; SameSite=Lax${secureAttr}`
    }

    set({
      user: null,
      accessToken: null,
      sessionId: null,
      isInitialized: true,
      error: null
    })
  },

  loadUser: async () => {
    if (typeof window === 'undefined') return

    const token = localStorage.getItem(TOKEN_KEY)
    const refreshToken = localStorage.getItem(REFRESH_KEY)
    const rawUser = localStorage.getItem(USER_KEY)
    const rawSession = localStorage.getItem(SESSION_KEY)

    if (!token) {
      set({ user: null, accessToken: null, sessionId: null, isInitialized: true })
      return
    }

    let parsedUser: User | null = null
    try {
      if (rawUser) parsedUser = JSON.parse(rawUser)
    } catch {
      // Ignored
    }

    try {
      const res = await fetch('/api/auth/me', {
        headers: { Authorization: `Bearer ${token}` }
      })

      if (res.ok) {
        const freshUser = await readApiResponse<User>(res)
        if (!freshUser || typeof freshUser !== 'object' || typeof freshUser.id !== 'string') {
          throw new Error('The security service returned an invalid user profile.')
        }
        set({
          user: freshUser,
          accessToken: token,
          sessionId: rawSession ? parseInt(rawSession, 10) : 1,
          isInitialized: true
        })
        localStorage.setItem(USER_KEY, JSON.stringify(freshUser))
        return
      }

      if (res.status === 423) {
        // Session is locked due to inactivity: retain cached profile/token so Session Lock recovery modal can unlock & resume
        if (parsedUser) {
          set({
            user: parsedUser,
            accessToken: token,
            sessionId: rawSession ? parseInt(rawSession, 10) : 1,
            isInitialized: true
          })
        }
        window.dispatchEvent(new CustomEvent('azt:session-locked'))
        return
      }

      // If token expired (401), attempt to rotate using refresh token
      if (res.status === 401 && refreshToken) {
        try {
          const refreshRes = await fetch('/api/auth/refresh', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ refresh_token: refreshToken })
          })
          if (refreshRes.ok) {
            const refreshData = await readApiResponse<{ access_token: string; refresh_token?: string }>(refreshRes)
            if (refreshData?.access_token) {
              const newAccess = refreshData.access_token
              localStorage.setItem(TOKEN_KEY, newAccess)
              if (refreshData.refresh_token) {
                localStorage.setItem(REFRESH_KEY, refreshData.refresh_token)
              }
              const meRetry = await fetch('/api/auth/me', {
                headers: { Authorization: `Bearer ${newAccess}` }
              })
              if (meRetry.ok) {
                const refreshedUser = await readApiResponse<User>(meRetry)
                set({
                  user: refreshedUser,
                  accessToken: newAccess,
                  sessionId: rawSession ? parseInt(rawSession, 10) : 1,
                  isInitialized: true
                })
                localStorage.setItem(USER_KEY, JSON.stringify(refreshedUser))
                return
              }
            }
          }
        } catch {
          // Fall through to clear invalid credentials
        }
      }

      // Token rejected and refresh failed: clear invalid session
      localStorage.removeItem(TOKEN_KEY)
      localStorage.removeItem(REFRESH_KEY)
      localStorage.removeItem(USER_KEY)
      localStorage.removeItem(SESSION_KEY)
      set({ user: null, accessToken: null, sessionId: null, isInitialized: true })
    } catch {
      // Offline network error: retain cached profile only if available
      if (parsedUser) {
        set({
          user: parsedUser,
          accessToken: token,
          sessionId: rawSession ? parseInt(rawSession, 10) : 1,
          isInitialized: true
        })
      } else {
        set({ user: null, accessToken: null, sessionId: null, isInitialized: true })
      }
    }
  }
}))

export async function getNeonToken(): Promise<string | null> {
  if (typeof window === 'undefined') return null
  return localStorage.getItem(TOKEN_KEY)
}
