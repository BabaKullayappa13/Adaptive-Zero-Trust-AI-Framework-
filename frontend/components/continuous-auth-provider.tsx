'use client'

import React, { createContext, useContext, useEffect, useState, useCallback, useRef } from 'react'
import { usePathname, useRouter } from 'next/navigation'
import {
  ShieldAlert, KeyRound, CheckCircle2, Lock, ArrowRight, Activity,
  Clock, Shield, AlertTriangle, Eye, EyeOff, Unlock, UserCheck
} from 'lucide-react'
import { useAuthStore } from '@/lib/auth-store'
import { continuousCollector } from '@/lib/continuous-auth'
import apiClient, { getApiErrorMessage } from '@/lib/api'

type SessionLifecycleState = 'ACTIVE' | 'INACTIVE' | 'LOCKED' | 'RESTRICTED_ACCESS' | 'RE_AUTH_REQUIRED'

interface ContinuousAuthContextType {
  trustScore: number
  riskScore: number
  confidenceScore: number
  trustLevel: string
  riskLevel: string
  isMonitoring: boolean
  sessionState: SessionLifecycleState
  idleSeconds: number
  inactivityThreshold: number
  triggerManualCheck: () => Promise<void>
  lockSessionManually: () => Promise<void>
  setInactivityThresholdSeconds: (seconds: number) => void
}

const ContinuousAuthContext = createContext<ContinuousAuthContextType>({
  trustScore: 82.0,
  riskScore: 18.0,
  confidenceScore: 92.0,
  trustLevel: 'TRUSTED',
  riskLevel: 'LOW',
  isMonitoring: false,
  sessionState: 'ACTIVE',
  idleSeconds: 0,
  inactivityThreshold: 600,
  triggerManualCheck: async () => {},
  lockSessionManually: async () => {},
  setInactivityThresholdSeconds: () => {},
})

export const useContinuousAuth = () => useContext(ContinuousAuthContext)

export default function ContinuousAuthProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter()
  const pathname = usePathname()
  const { user, accessToken, sessionId, logout } = useAuthStore()

  const isAuthOrPublicRoute =
    pathname === '/' ||
    pathname?.startsWith('/auth') ||
    pathname?.startsWith('/forgot-secure-pin') ||
    pathname?.startsWith('/reset-secure-pin') ||
    pathname?.startsWith('/setup-secure-pin') ||
    pathname?.startsWith('/verify-email') ||
    pathname?.startsWith('/login')

  const [trustScore, setTrustScore] = useState<number>(82.0)
  const [riskScore, setRiskScore] = useState<number>(18.0)
  const [confidenceScore, setConfidenceScore] = useState<number>(90.0)
  const [trustLevel, setTrustLevel] = useState<string>('TRUSTED')
  const [riskLevel, setRiskLevel] = useState<string>('LOW')
  const [isMonitoring, setIsMonitoring] = useState<boolean>(false)

  // Activity-Based Session Lifecycle
  const [sessionState, setSessionState] = useState<SessionLifecycleState>('ACTIVE')
  const sessionStateRef = useRef<SessionLifecycleState>('ACTIVE')
  const [idleSeconds, setIdleSeconds] = useState<number>(0)
  const [inactivityThreshold, setInactivityThreshold] = useState<number>(600) // Default 10 min
  const [restrictedReason, setRestrictedReason] = useState<string | null>(null)
  const lastActivityTimeRef = useRef<number>(Date.now())
  const activityCountRef = useRef<number>(0)

  useEffect(() => {
    sessionStateRef.current = sessionState
  }, [sessionState])

  useEffect(() => {
    if (!user || !accessToken || isAuthOrPublicRoute) {
      if (sessionStateRef.current !== 'ACTIVE') {
        setSessionState('ACTIVE')
      }
    }
  }, [user, accessToken, isAuthOrPublicRoute])

  // Session Lock Unlock Modal State
  const [unlockMethod, setUnlockMethod] = useState<'PASSWORD' | 'PIN'>('PIN')
  const [unlockPin, setUnlockPin] = useState('')
  const [unlockPassword, setUnlockPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [unlockLoading, setUnlockLoading] = useState(false)
  const [unlockError, setUnlockError] = useState<string | null>(null)
  const [unlockSuccess, setUnlockSuccess] = useState(false)
  const [signInRedirecting, setSignInRedirecting] = useState(false)

  // Load configured threshold from localStorage if present
  useEffect(() => {
    if (typeof window !== 'undefined') {
      const savedThreshold = localStorage.getItem('azt_inactivity_threshold')
      if (savedThreshold) {
        const val = parseInt(savedThreshold, 10)
        if (!isNaN(val) && val >= 60) setInactivityThreshold(val)
      }
    }
  }, [])

  const setInactivityThresholdSeconds = (seconds: number) => {
    setInactivityThreshold(seconds)
    if (typeof window !== 'undefined') {
      localStorage.setItem('azt_inactivity_threshold', String(seconds))
    }
  }

  // 1. Activity Listeners (Mouse, clicks, keys, scroll, forms, navigation)
  useEffect(() => {
    if (typeof window === 'undefined') return

    const handleUserActivity = () => {
      lastActivityTimeRef.current = Date.now()
      activityCountRef.current += 1
      if (sessionState === 'INACTIVE') {
        setSessionState('ACTIVE')
      }
    }

    const events = ['mousemove', 'pointerdown', 'click', 'keydown', 'scroll', 'touchstart', 'input', 'focus']
    events.forEach((ev) => window.addEventListener(ev, handleUserActivity, { passive: true }))

    // Visibility change (Screen unavailable / hidden)
    const handleVisibilityChange = () => {
      if (document.hidden) {
        // Tab backgrounded or screen locked
        if (sessionState === 'ACTIVE') {
          setSessionState('INACTIVE')
        }
      } else {
        handleUserActivity()
      }
    }
    document.addEventListener('visibilitychange', handleVisibilityChange)

    return () => {
      events.forEach((ev) => window.removeEventListener(ev, handleUserActivity))
      document.removeEventListener('visibilitychange', handleVisibilityChange)
    }
  }, [sessionState])

  // 2. Activity Monitoring & Heartbeat Interval (checks idle time every 5 seconds)
  useEffect(() => {
    if (!user || !accessToken) return

    const checkInterval = setInterval(async () => {
      if (sessionState === 'LOCKED' || sessionState === 'RE_AUTH_REQUIRED') return

      const now = Date.now()
      const idle = Math.floor((now - lastActivityTimeRef.current) / 1000)
      setIdleSeconds(idle)

      // Warning when 80% of threshold reached -> INACTIVE
      if (idle >= Math.floor(inactivityThreshold * 0.8) && idle < inactivityThreshold) {
        if (sessionState !== 'INACTIVE') setSessionState('INACTIVE')
      }

      // Reached or exceeded threshold -> Transition to LOCKED
      if (idle >= inactivityThreshold) {
        setSessionState('LOCKED')
        try {
          await apiClient.lockSession(sessionId ? Number(sessionId) : undefined, 'Inactivity threshold exceeded')
        } catch {
          // Locked locally
        }
        return
      }

      // Send periodic heartbeat to backend every 30 seconds
      if (activityCountRef.current > 0 || idle % 30 < 5) {
        try {
          const res = await apiClient.sendSessionHeartbeat(
            idle,
            sessionId ? Number(sessionId) : undefined,
            activityCountRef.current
          )
          activityCountRef.current = 0
          if (res.data?.locked) {
            setSessionState('LOCKED')
          }
        } catch (err: any) {
          const st = err?.response?.status
          if (st === 423) {
            setSessionState('LOCKED')
          } else if (st === 401 || err?.message?.includes('401') || err?.message?.includes('revoked')) {
            setSessionState('RE_AUTH_REQUIRED')
          }
        }
      }
    }, 5000)

    return () => clearInterval(checkInterval)
  }, [user, accessToken, sessionId, inactivityThreshold, sessionState])

  // Listen for global session expiry and backend lock (HTTP 423) events
  useEffect(() => {
    if (typeof window === 'undefined') return
    const handleExpired = () => {
      if (!user || !accessToken || isAuthOrPublicRoute) return
      setSessionState('RE_AUTH_REQUIRED')
    }
    const handleLocked = () => {
      if (!user || !accessToken || isAuthOrPublicRoute) return
      if (sessionStateRef.current !== 'LOCKED') {
        setUnlockPin('')
        setUnlockPassword('')
        setUnlockError(null)
        setUnlockSuccess(false)
        setSessionState('LOCKED')
      }
    }
    window.addEventListener('azt:session-expired', handleExpired)
    window.addEventListener('azt:session-locked', handleLocked)
    return () => {
      window.removeEventListener('azt:session-expired', handleExpired)
      window.removeEventListener('azt:session-locked', handleLocked)
    }
  }, [user, accessToken, isAuthOrPublicRoute])

  // 3. Continuous Collector Integration
  const handleScoreUpdate = useCallback((data: {
    trust_score?: number | null
    risk_score?: number | null
    confidence_score?: number | null
    trust_level?: string | null
    risk_level?: string | null
  }) => {
    if (typeof data.trust_score === 'number' && Number.isFinite(data.trust_score)) {
      setTrustScore(data.trust_score)
    }
    if (typeof data.risk_score === 'number' && Number.isFinite(data.risk_score)) {
      setRiskScore(data.risk_score)
    }
    if (typeof data.confidence_score === 'number' && Number.isFinite(data.confidence_score)) {
      setConfidenceScore(data.confidence_score)
    }
    if (typeof data.trust_level === 'string' && data.trust_level) {
      setTrustLevel(data.trust_level)
    }
    if (typeof data.risk_level === 'string' && data.risk_level) {
      setRiskLevel(data.risk_level)
    }
  }, [])

  const handleChallengeRequired = useCallback((details: { reason: string; risk_score: number }) => {
    setRestrictedReason(details.reason)
    setSessionState('RESTRICTED_ACCESS')
  }, [])

  const handleClearRestriction = useCallback(() => {
    setRestrictedReason(null)
    setSessionState(prev => (prev === 'RESTRICTED_ACCESS' ? 'ACTIVE' : prev))
  }, [])

  const handleSessionTerminated = useCallback((details: { reason: string }) => {
    alert(`Zero Trust Policy Decision: ${details.reason}`)
    void logout()
    router.push('/auth/login?terminated=1')
  }, [logout, router])

  useEffect(() => {
    if (user && accessToken && sessionId) {
      setIsMonitoring(true)
      continuousCollector.start(Number(sessionId), {
        onScoreUpdate: handleScoreUpdate,
        onStepUpRequired: handleChallengeRequired,
        onClearRestriction: handleClearRestriction,
        onSessionTerminated: handleSessionTerminated,
      })

      return () => {
        continuousCollector.stop()
        setIsMonitoring(false)
      }
    }
  }, [user, accessToken, sessionId, handleScoreUpdate, handleChallengeRequired, handleClearRestriction, handleSessionTerminated])

  const triggerManualCheck = async () => {
    if (isMonitoring) {
      await continuousCollector.flushAndSendTelemetry()
    }
  }

  const lockSessionManually = async () => {
    setSessionState('LOCKED')
    try {
      await apiClient.lockSession(sessionId ? Number(sessionId) : undefined, 'Manual User Lock')
    } catch {
      // Local lock enforced
    }
  }

  const handleSignInFromLocked = async () => {
    if (signInRedirecting) return
    setSignInRedirecting(true)
    setUnlockError(null)
    try {
      await logout()
    } catch {
      // Proceed to login screen even if session revocation failed
    } finally {
      setSessionState('ACTIVE')
      if (typeof window !== 'undefined') {
        window.location.assign('/auth/login?reauth=1')
      } else {
        router.replace('/auth/login?reauth=1')
      }
    }
  }

  // Handle Unlocking the Session
  const handleUnlockSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (unlockLoading || unlockSuccess) return
    setUnlockError(null)

    const payload: { sessionId?: number; secretPin?: string; password?: string } = {
      sessionId: sessionId ? Number(sessionId) : undefined,
    }

    if (unlockMethod === 'PIN') {
      const cleanPin = unlockPin.trim()
      if (!/^\d{6}$/.test(cleanPin)) {
        setUnlockError('Please enter your exact 6-digit Secret PIN.')
        return
      }
      payload.secretPin = cleanPin
    } else {
      if (!unlockPassword) {
        setUnlockError('Please enter your password.')
        return
      }
      payload.password = unlockPassword
    }

    setUnlockLoading(true)
    try {
      const res = await apiClient.unlockSession(payload)
      if (res.data?.unlocked || res.data?.session_status === 'ACTIVE') {
        setUnlockSuccess(true)
        lastActivityTimeRef.current = Date.now()
        setIdleSeconds(0)
        setTimeout(() => {
          lastActivityTimeRef.current = Date.now()
          setIdleSeconds(0)
          setSessionState('ACTIVE')
          setUnlockPin('')
          setUnlockPassword('')
          setUnlockSuccess(false)
        }, 700)
      } else {
        setUnlockError('Unable to restore session. Please verify your credentials or Sign In again.')
      }
    } catch (err: any) {
      setUnlockError(getApiErrorMessage(err, 'Verification failed. Incorrect credentials provided.'))
    } finally {
      setUnlockLoading(false)
    }
  }

  return (
    <ContinuousAuthContext.Provider
      value={{
        trustScore,
        riskScore,
        confidenceScore,
        trustLevel,
        riskLevel,
        isMonitoring,
        sessionState,
        idleSeconds,
        inactivityThreshold,
        triggerManualCheck,
        lockSessionManually,
        setInactivityThresholdSeconds,
      }}
    >
      {children}

      {/* ============================================================== */}
      {/* ACTIVITY-BASED SESSION LOCK OVERLAY DIALOG                      */}
      {/* ============================================================== */}
      {sessionState === 'LOCKED' && !isAuthOrPublicRoute && Boolean(user && accessToken) && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/95 p-4 backdrop-blur-xl animate-in fade-in duration-300">
          <div className="w-full max-w-md rounded-2xl border border-cyan-500/30 bg-slate-900/95 p-6 shadow-2xl shadow-cyan-950/80 text-slate-100">
            <div className="mb-5 flex items-center gap-3.5">
              <div className="flex size-12 items-center justify-center rounded-2xl bg-cyan-400/10 text-cyan-400 border border-cyan-500/30">
                <Lock className="size-6 animate-pulse" />
              </div>
              <div>
                <h3 className="text-lg font-bold text-slate-100">Session Inactive & Locked</h3>
                <p className="text-xs text-cyan-300/80">Adaptive Zero-Trust Activity Protection</p>
              </div>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3.5 mb-5 text-xs text-slate-300 space-y-1">
              <p className="font-semibold text-slate-200 flex items-center gap-2">
                <Clock className="size-3.5 text-cyan-400" />
                Inactivity Threshold Exceeded
              </p>
              <p className="text-[11px] text-slate-400 leading-relaxed">
                Zero interactions detected for <span className="text-cyan-300 font-mono font-semibold">{idleSeconds}s</span> (configured limit: {Math.round(inactivityThreshold / 60)} min). Your account remains active, but re-authentication is required to resume.
              </p>
            </div>

            {unlockSuccess ? (
              <div className="flex items-center gap-3 rounded-xl border border-emerald-400/30 bg-emerald-400/10 p-4 text-emerald-300">
                <CheckCircle2 className="size-5" />
                <span className="text-sm font-semibold">Verification successful. Restoring active session...</span>
              </div>
            ) : (
              <form onSubmit={handleUnlockSubmit} className="space-y-4">
                {/* Method Selector Tabs */}
                <div className="grid grid-cols-2 gap-2 rounded-xl border border-slate-800 bg-slate-950/50 p-1">
                  <button
                    type="button"
                    onClick={() => { setUnlockMethod('PIN'); setUnlockError(null) }}
                    className={`flex items-center justify-center gap-2 rounded-lg py-1.5 text-xs font-semibold transition-all ${
                      unlockMethod === 'PIN'
                        ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30'
                        : 'text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    <KeyRound className="size-3.5" />
                    Secret PIN
                  </button>
                  <button
                    type="button"
                    onClick={() => { setUnlockMethod('PASSWORD'); setUnlockError(null) }}
                    className={`flex items-center justify-center gap-2 rounded-lg py-1.5 text-xs font-semibold transition-all ${
                      unlockMethod === 'PASSWORD'
                        ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30'
                        : 'text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    <Lock className="size-3.5" />
                    Account Password
                  </button>
                </div>

                {unlockMethod === 'PIN' ? (
                  <div>
                    <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1.5">
                      Enter 6 Digit Secret PIN
                    </label>
                    <div className="relative">
                      <input
                        type="password"
                        inputMode="numeric"
                        maxLength={6}
                        value={unlockPin}
                        onChange={(e) => setUnlockPin(e.target.value.replace(/\D/g, '').slice(0, 6))}
                        placeholder="••••••"
                        className="w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-2.5 text-center text-xl font-mono tracking-[0.3em] text-cyan-300 placeholder:text-slate-600 focus:border-cyan-400 focus:outline-none"
                        autoFocus
                        disabled={unlockLoading}
                        required
                      />
                      <KeyRound className="absolute left-3 top-3.5 size-4 text-slate-500" />
                    </div>
                  </div>
                ) : (
                  <div>
                    <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1.5">
                      Enter Password
                    </label>
                    <div className="relative">
                      <input
                        type={showPassword ? 'text' : 'password'}
                        value={unlockPassword}
                        onChange={(e) => setUnlockPassword(e.target.value)}
                        placeholder="••••••••••••"
                        className="w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-2.5 text-xs text-slate-100 placeholder:text-slate-600 focus:border-cyan-400 focus:outline-none pr-10"
                        autoFocus
                        disabled={unlockLoading}
                        required
                      />
                      <button
                        type="button"
                        onClick={() => setShowPassword(!showPassword)}
                        className="absolute right-3 top-3 text-slate-500 hover:text-slate-300"
                      >
                        {showPassword ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
                      </button>
                    </div>
                  </div>
                )}

                {unlockError && (
                  <div role="alert" className="flex items-center gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-300">
                    <AlertTriangle className="size-4 shrink-0" />
                    <span>{unlockError}</span>
                  </div>
                )}

                <div className="pt-1 flex flex-col sm:flex-row gap-2">
                  <button
                    type="submit"
                    disabled={unlockLoading || signInRedirecting || (unlockMethod === 'PIN' && unlockPin.length !== 6)}
                    className="flex flex-1 items-center justify-center gap-2 rounded-xl bg-cyan-400 py-2.5 px-4 text-xs font-bold text-slate-950 hover:bg-cyan-300 transition-colors disabled:opacity-50"
                  >
                    {unlockLoading ? 'Verifying Credentials...' : 'Resume Session'}
                    <Unlock className="size-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleSignInFromLocked()}
                    disabled={unlockLoading || signInRedirecting}
                    className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-white/15 bg-slate-800/80 px-4 py-2.5 text-xs font-semibold text-slate-200 hover:bg-slate-800 transition-colors disabled:opacity-50"
                  >
                    {signInRedirecting ? 'Redirecting...' : 'Sign In'}
                    <ArrowRight className="size-3.5" />
                  </button>
                </div>
              </form>
            )}

            <div className="mt-4 flex items-center justify-between border-t border-slate-800 pt-3 text-[11px] text-slate-500">
              <span className="flex items-center gap-1.5 text-cyan-400/80">
                <Shield className="size-3" />
                Zero-Trust NIST SP 800-207
              </span>
              <button
                type="button"
                onClick={() => void handleSignInFromLocked()}
                disabled={signInRedirecting}
                className="text-rose-400 hover:underline disabled:opacity-50"
              >
                {signInRedirecting ? 'Signing out...' : 'Sign out'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ============================================================== */}
      {/* EXPIRED / REVOKED SESSION RE-AUTHENTICATION OVERLAY            */}
      {/* ============================================================== */}
      {sessionState === 'RE_AUTH_REQUIRED' && !isAuthOrPublicRoute && Boolean(user && accessToken) && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/95 p-4 backdrop-blur-xl">
          <div className="w-full max-w-md rounded-2xl border border-amber-500/30 bg-slate-900/95 p-6 shadow-2xl text-slate-100 space-y-4">
            <div className="flex items-center gap-3.5">
              <div className="flex size-12 items-center justify-center rounded-2xl bg-amber-400/10 text-amber-400 border border-amber-500/30">
                <ShieldAlert className="size-6" />
              </div>
              <div>
                <h3 className="text-lg font-bold text-slate-100">Session Expired</h3>
                <p className="text-xs text-amber-300/80">Full Re-Authentication Required</p>
              </div>
            </div>
            <p className="text-xs text-slate-300 leading-relaxed">
              Your session token has expired or been revoked. Please sign in again to continue using the workspace.
            </p>
            <button
              type="button"
              onClick={() => void handleSignInFromLocked()}
              disabled={signInRedirecting}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-cyan-400 py-2.5 text-xs font-bold text-slate-950 hover:bg-cyan-300 transition-colors disabled:opacity-50"
            >
              {signInRedirecting ? 'Redirecting to Sign In...' : 'Sign In Again'}
              <ArrowRight className="size-4" />
            </button>
          </div>
        </div>
      )}

      {/* ============================================================== */}
      {/* ZERO TRUST NON-BYPASSABLE RESTRICTED ACCESS NOTIFICATION       */}
      {/* ============================================================== */}
      {sessionState === 'RESTRICTED_ACCESS' && (
        <div className="fixed top-0 left-0 right-0 z-[90] flex flex-col sm:flex-row items-center justify-between border-b border-amber-500/40 bg-slate-950/95 px-6 py-3 shadow-lg shadow-amber-950/40 backdrop-blur-md gap-3">
          <div className="flex items-center gap-3">
            <div className="flex size-9 shrink-0 items-center justify-center rounded-xl bg-amber-500/10 text-amber-400 border border-amber-500/30">
              <ShieldAlert className="size-5 animate-pulse" />
            </div>
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-amber-300">
                Zero Trust Continuous Evaluation: Restricted Access Enforced
              </p>
              <p className="text-xs text-slate-300">
                {restrictedReason || 'Elevated risk detected. Session restricted to read-only posture. High-privilege operations are locked.'}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => {
                void logout()
                router.push('/auth/login?reauth=1')
              }}
              className="inline-flex items-center gap-1.5 rounded-xl bg-amber-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-amber-400 transition shadow-sm"
            >
              <Lock className="size-3.5" />
              Re-authenticate (Primary / MFA)
            </button>
          </div>
        </div>
      )}
    </ContinuousAuthContext.Provider>
  )
}
