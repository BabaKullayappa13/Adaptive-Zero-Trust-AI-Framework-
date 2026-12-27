'use client'

import { useState, useEffect, useRef, Suspense } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { ArrowRight, CheckCircle2, Eye, EyeOff, KeyRound, RefreshCw, ShieldAlert, ShieldCheck } from 'lucide-react'
import { getAuthErrorMessage, getRetryAfterSeconds, useAuthStore } from '@/lib/auth-store'
import Link from 'next/link'

function ResetSecurePinContent() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const initialEmail = searchParams.get('email') || ''

  const { forgotSecurePin, verifySecurePinOtp, resetSecurePin, isLoading } = useAuthStore()

  const [step, setStep] = useState<'VERIFY_OTP' | 'CREATE_PIN'>('VERIFY_OTP')
  const [email, setEmail] = useState(initialEmail)
  const [otpCode, setOtpCode] = useState('')
  const [verifyingOtp, setVerifyingOtp] = useState(false)
  const [newPin, setNewPin] = useState('')
  const [confirmNewPin, setConfirmNewPin] = useState('')
  const [showPin, setShowPin] = useState(false)
  const [localError, setLocalError] = useState('')
  const [localSuccess, setLocalSuccess] = useState('')
  const [resendCooldown, setResendCooldown] = useState(0)
  const [resending, setResending] = useState(false)
  const resendInFlight = useRef(false)

  useEffect(() => {
    if (initialEmail) {
      setEmail(initialEmail)
      return
    }
    if (typeof window !== 'undefined') {
      const stored = sessionStorage.getItem('azt_pin_recovery_email')
      if (stored) setEmail(stored)
    }
  }, [initialEmail])

  useEffect(() => {
    if (typeof window === 'undefined') return
    const resendAt = Number(sessionStorage.getItem('azt_pin_recovery_resend_at') || 0)
    if (Number.isFinite(resendAt) && resendAt > Date.now()) {
      setResendCooldown(Math.ceil((resendAt - Date.now()) / 1000))
    }
  }, [])

  useEffect(() => {
    if (resendCooldown <= 0) return
    const t = setTimeout(() => setResendCooldown((c) => Math.max(0, c - 1)), 1000)
    return () => clearTimeout(t)
  }, [resendCooldown])

  const handleResendCode = async () => {
    const trimmedEmail = email.trim()
    if (!trimmedEmail || resendCooldown > 0 || resending || resendInFlight.current) return
    setLocalError('')
    setLocalSuccess('')
    resendInFlight.current = true
    setResending(true)
    try {
      const res = await forgotSecurePin(trimmedEmail)
      const cooldownSeconds =
        typeof res.cooldown_seconds === 'number' && res.cooldown_seconds > 0 ? res.cooldown_seconds : 30
      const otpExpiresIn =
        typeof res.expires_in_seconds === 'number' && res.expires_in_seconds > 0 ? res.expires_in_seconds : 300
      if (typeof window !== 'undefined') {
        sessionStorage.setItem('azt_pin_recovery_resend_at', String(Date.now() + cooldownSeconds * 1000))
        sessionStorage.setItem('azt_pin_recovery_otp_expires_at', String(Date.now() + otpExpiresIn * 1000))
      }
      setResendCooldown(cooldownSeconds)
      setLocalSuccess(res?.message || 'Verification code sent to your registered email.')
    } catch (err: any) {
      const waitSeconds = getRetryAfterSeconds(err)
      if (waitSeconds) {
        setResendCooldown(waitSeconds)
        if (typeof window !== 'undefined') {
          sessionStorage.setItem('azt_pin_recovery_resend_at', String(Date.now() + waitSeconds * 1000))
        }
      }
      setLocalError(getAuthErrorMessage(err, 'Unable to send a new verification code. Please try again.'))
    } finally {
      resendInFlight.current = false
      setResending(false)
    }
  }

  const handleVerifyOtp = async (e?: React.FormEvent) => {
    if (e) e.preventDefault()
    if (verifyingOtp || isLoading) return
    setLocalError('')
    setLocalSuccess('')
    if (!email.trim() || !/^\d{6}$/.test(otpCode.trim())) {
      setLocalError('Please enter the 6-digit verification code sent to your email.')
      return
    }
    setVerifyingOtp(true)
    try {
      const res = await verifySecurePinOtp(email.trim(), otpCode.trim())
      setLocalSuccess(res?.message || 'Identity verified. Create your new Secure PIN.')
      setStep('CREATE_PIN')
    } catch (err: any) {
      setLocalError(getAuthErrorMessage(err, 'Unable to verify the code. Please try again.'))
    } finally {
      setVerifyingOtp(false)
    }
  }

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault()
    setLocalError('')
    setLocalSuccess('')

    if (!newPin || !confirmNewPin) {
      setLocalError('Please enter and confirm your new 6-digit Secure PIN.')
      return
    }

    if (newPin.length !== 6 || !/^\d{6}$/.test(newPin)) {
      setLocalError('New PIN must be exactly 6 numeric digits.')
      return
    }

    if (newPin !== confirmNewPin) {
      setLocalError('PIN and Confirmation PIN do not match.')
      return
    }

    try {
      const res = await resetSecurePin(email.trim(), newPin.trim(), confirmNewPin.trim())
      setLocalSuccess(res?.message || 'Your Secure PIN has been reset successfully.')
      if (typeof window !== 'undefined') {
        sessionStorage.removeItem('azt_pin_recovery_email')
        sessionStorage.removeItem('azt_pin_recovery_resend_at')
        sessionStorage.removeItem('azt_pin_recovery_otp_expires_at')
      }
      setTimeout(() => {
        router.replace('/auth/login')
      }, 1500)
    } catch (err: any) {
      const msg = getAuthErrorMessage(err, 'Authentication failed. Please verify your identity again.')
      setLocalError(msg)
      if (msg.toLowerCase().includes('authentication failed') || msg.toLowerCase().includes('expired')) {
        setStep('VERIFY_OTP')
        setOtpCode('')
      }
    }
  }

  return (
    <main className="soc-shell grid min-h-screen lg:grid-cols-[1fr_1fr]">
      {/* Left Banner */}
      <section className="hidden flex-col justify-between border-r border-white/[.08] p-12 lg:flex">
        <Link href="/" className="flex items-center gap-3 text-sm font-bold tracking-wide text-slate-100">
          <span className="flex size-10 items-center justify-center rounded-xl bg-cyan-300/10 text-cyan-300">
            <ShieldCheck className="size-5" />
          </span>
          ADAPTIVE ZERO TRUST AI
        </Link>

        <div className="max-w-xl">
          <p className="eyebrow text-cyan-300">Secure Identity Verification</p>
          <h1 className="mt-5 text-5xl font-semibold leading-[1.08] tracking-tight text-slate-50">
            {step === 'VERIFY_OTP' ? (
              <>
                Verify Recovery OTP
                <br />
                <span className="text-cyan-300">Confirm Identity</span>
              </>
            ) : (
              <>
                Create New Secure PIN
                <br />
                <span className="text-cyan-300">Restore Account Access</span>
              </>
            )}
          </h1>
          <p className="mt-6 max-w-lg text-base leading-7 text-slate-400">
            {step === 'VERIFY_OTP'
              ? 'Enter the 6-digit recovery verification code sent to your registered email. After verification, you will create your new Secure PIN.'
              : 'Your identity is verified. Create and confirm a new 6-digit numeric Secure PIN protected with salted bcrypt encryption.'}
          </p>
        </div>

        <p className="text-xs text-slate-600">Enterprise Security Standard — Never Trust, Always Verify</p>
      </section>

      {/* Right Form */}
      <section className="flex items-center justify-center px-5 py-10 sm:px-10">
        <div className="w-full max-w-md">
          <div className="mb-6 lg:hidden">
            <Link href="/" className="inline-flex items-center gap-2 text-sm font-bold text-slate-100">
              <ShieldCheck className="size-5 text-cyan-300" />
              ADAPTIVE ZERO TRUST AI
            </Link>
          </div>

          <div className="rounded-2xl border border-white/10 bg-slate-900/60 p-6 sm:p-8 backdrop-blur-xl shadow-2xl">
            <div className="mb-6 text-center">
              <div className="mx-auto mb-3 flex size-12 items-center justify-center rounded-2xl border border-cyan-400/30 bg-cyan-400/10 text-cyan-300">
                <KeyRound className="size-6" />
              </div>
              <h2 className="text-xl font-bold text-slate-100">
                {step === 'VERIFY_OTP' ? 'Verify Recovery Code' : 'Create New Secure PIN'}
              </h2>
              <p className="mt-1 text-xs text-slate-400">
                {step === 'VERIFY_OTP'
                  ? 'Step 1 of 2: Enter the verification code sent to your email'
                  : 'Step 2 of 2: Set and confirm your new 6-digit numeric PIN'}
              </p>
            </div>

            {localError && (
              <div role="alert" className="mb-4 flex items-center gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-300">
                <ShieldAlert className="size-4 shrink-0 text-rose-400" />
                <span>{localError}</span>
              </div>
            )}

            {localSuccess && (
              <div role="status" className="mb-4 flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-300">
                <CheckCircle2 className="size-4 shrink-0 text-emerald-400" />
                <span>{localSuccess}</span>
              </div>
            )}

            {step === 'VERIFY_OTP' ? (
              <form onSubmit={(e) => void handleVerifyOtp(e)} className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
                    Account Email
                  </label>
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="operator@zerotrust.ai"
                    required
                    className="mt-1 w-full rounded-xl border border-white/10 bg-slate-800/80 px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400"
                  />
                </div>

                <div>
                  <div className="flex items-center justify-between">
                    <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
                      6-Digit Recovery Verification Code
                    </label>
                    <button
                      type="button"
                      onClick={() => void handleResendCode()}
                      disabled={resending || resendCooldown > 0 || !email.trim()}
                      className="text-[11px] font-semibold text-cyan-300 hover:text-cyan-200 disabled:text-slate-500 disabled:cursor-not-allowed"
                    >
                      {resending ? 'Sending...' : resendCooldown > 0 ? `Resend OTP in ${resendCooldown}s` : 'Resend OTP'}
                    </button>
                  </div>
                  <input
                    type="text"
                    inputMode="numeric"
                    maxLength={6}
                    value={otpCode}
                    onChange={(e) => setOtpCode(e.target.value.replace(/\D/g, '').slice(0, 6))}
                    placeholder="Enter 6-digit code"
                    required
                    className="mt-1 w-full rounded-xl border border-white/10 bg-slate-800/80 px-3.5 py-2.5 text-center text-lg font-mono tracking-widest text-cyan-300 placeholder-slate-600 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400"
                  />
                </div>

                <button
                  type="submit"
                  disabled={verifyingOtp || isLoading || otpCode.length !== 6 || !email.trim()}
                  className="w-full flex items-center justify-center gap-2 rounded-xl bg-cyan-400 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {verifyingOtp ? (
                    <>
                      <RefreshCw className="size-4 animate-spin" />
                      Verifying OTP...
                    </>
                  ) : (
                    <>
                      Verify OTP & Continue
                      <ArrowRight className="size-4" />
                    </>
                  )}
                </button>
              </form>
            ) : (
              <form onSubmit={handleReset} className="space-y-4">
                <div className="rounded-xl border border-emerald-400/20 bg-emerald-400/5 px-3.5 py-2.5 text-xs text-emerald-200">
                  Verified Identity: <span className="font-mono font-semibold">{email}</span>
                </div>

                <div>
                  <div className="flex items-center justify-between">
                    <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
                      New 6-Digit Secure PIN
                    </label>
                    <button
                      type="button"
                      onClick={() => setShowPin(!showPin)}
                      className="flex items-center gap-1 text-[11px] text-cyan-300 hover:text-cyan-200"
                    >
                      {showPin ? <EyeOff className="size-3" /> : <Eye className="size-3" />}
                      {showPin ? 'Hide' : 'Show'}
                    </button>
                  </div>
                  <input
                    type={showPin ? 'text' : 'password'}
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    maxLength={6}
                    value={newPin}
                    onChange={(e) => setNewPin(e.target.value.replace(/\D/g, '').slice(0, 6))}
                    placeholder="••••••"
                    required
                    className="mt-1 w-full rounded-xl border border-white/10 bg-slate-800/80 px-3.5 py-2.5 text-center text-xl font-mono tracking-widest text-cyan-300 placeholder-slate-600 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
                    Confirm New Secure PIN
                  </label>
                  <input
                    type={showPin ? 'text' : 'password'}
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    maxLength={6}
                    value={confirmNewPin}
                    onChange={(e) => setConfirmNewPin(e.target.value.replace(/\D/g, '').slice(0, 6))}
                    placeholder="••••••"
                    required
                    className="mt-1 w-full rounded-xl border border-white/10 bg-slate-800/80 px-3.5 py-2.5 text-center text-xl font-mono tracking-widest text-cyan-300 placeholder-slate-600 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400"
                  />
                </div>

                <button
                  type="submit"
                  disabled={isLoading || newPin.length !== 6 || newPin !== confirmNewPin}
                  className="w-full flex items-center justify-center gap-2 rounded-xl bg-cyan-400 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {isLoading ? (
                    <>
                      <RefreshCw className="size-4 animate-spin" />
                      Updating Secure PIN...
                    </>
                  ) : (
                    <>
                      Save New Secure PIN
                      <ArrowRight className="size-4" />
                    </>
                  )}
                </button>
              </form>
            )}

            <div className="mt-6 text-center border-t border-white/5 pt-4 text-xs text-slate-400">
              <Link href="/auth/login" className="font-semibold text-cyan-300 hover:text-cyan-200">
                Return to Login
              </Link>
            </div>
          </div>
        </div>
      </section>
    </main>
  )
}

export default function ResetSecurePinPage() {
  return (
    <Suspense fallback={<div className="p-8 text-slate-400">Loading reset form...</div>}>
      <ResetSecurePinContent />
    </Suspense>
  )
}
