'use client'

import { Suspense, useEffect, useRef, useState } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { ArrowRight, CheckCircle2, KeyRound, Mail, RefreshCw, ShieldAlert, ShieldCheck } from 'lucide-react'
import { getAuthErrorMessage, getRetryAfterSeconds, useAuthStore } from '@/lib/auth-store'
import Link from 'next/link'

function ForgotSecurePinContent() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const initialEmail = searchParams.get('email') || ''
  const { forgotSecurePin, isLoading } = useAuthStore()

  const [email, setEmail] = useState(initialEmail)
  const [localError, setLocalError] = useState('')
  const [localSuccess, setLocalSuccess] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [cooldown, setCooldown] = useState(0)
  const requestInFlight = useRef(false)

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
    if (cooldown <= 0) return
    const timer = setTimeout(() => setCooldown((value) => Math.max(0, value - 1)), 1000)
    return () => clearTimeout(timer)
  }, [cooldown])

  const busy = submitting || isLoading

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault()
    if (busy || requestInFlight.current || cooldown > 0) return
    setLocalError('')
    setLocalSuccess('')

    const trimmedEmail = email.trim()
    if (!trimmedEmail) {
      setLocalError('Please enter your account email address.')
      return
    }

    requestInFlight.current = true
    setSubmitting(true)
    try {
      const res = await forgotSecurePin(trimmedEmail)
      const cooldownSeconds =
        typeof res.cooldown_seconds === 'number' && res.cooldown_seconds > 0 ? res.cooldown_seconds : 30
      const otpExpiresIn =
        typeof res.expires_in_seconds === 'number' && res.expires_in_seconds > 0 ? res.expires_in_seconds : 300

      if (typeof window !== 'undefined') {
        sessionStorage.setItem('azt_pin_recovery_email', trimmedEmail.toLowerCase())
        sessionStorage.setItem('azt_pin_recovery_resend_at', String(Date.now() + cooldownSeconds * 1000))
        sessionStorage.setItem('azt_pin_recovery_otp_expires_at', String(Date.now() + otpExpiresIn * 1000))
      }

      setLocalSuccess(res?.message || 'Verification code sent to your registered email.')
      setCooldown(cooldownSeconds)
      setTimeout(() => {
        router.push(`/reset-secure-pin?email=${encodeURIComponent(trimmedEmail)}`)
      }, 900)
    } catch (err: any) {
      const waitSeconds = getRetryAfterSeconds(err)
      if (waitSeconds) setCooldown(waitSeconds)
      setLocalError(getAuthErrorMessage(err, 'Failed to send verification code. Please try again.'))
    } finally {
      requestInFlight.current = false
      setSubmitting(false)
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
          <p className="eyebrow text-cyan-300">Self-Service Account Recovery</p>
          <h1 className="mt-5 text-5xl font-semibold leading-[1.08] tracking-tight text-slate-50">
            Forgot Your<br />
            <span className="text-cyan-300">Secure PIN?</span>
          </h1>
          <p className="mt-6 max-w-lg text-base leading-7 text-slate-400">
            We provide verified recovery channels to reset your 6-digit Secure PIN without compromising Zero Trust session governance.
          </p>

          <div className="mt-8 flex items-center gap-3 rounded-2xl border border-cyan-400/20 bg-cyan-950/20 p-4 text-xs text-cyan-200">
            <Mail className="size-5 shrink-0 text-cyan-400" />
            <span>Enter your registered email address to receive a one-time recovery code for your Secure PIN reset.</span>
          </div>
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
              <h2 className="text-xl font-bold text-slate-100">Reset Secure PIN</h2>
              <p className="mt-1 text-xs text-slate-400">
                Verify your identity with a one-time recovery code to set a new 6-digit Secure PIN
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

            <form onSubmit={handleRequest} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
                  Registered Email Address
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

              <button
                type="submit"
                disabled={busy || !email.trim() || cooldown > 0}
                aria-busy={busy}
                className="w-full flex items-center justify-center gap-2 rounded-xl bg-cyan-400 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {busy ? (
                  <>
                    <RefreshCw className="size-4 animate-spin" />
                    Sending OTP...
                  </>
                ) : cooldown > 0 ? (
                  <>
                    <RefreshCw className="size-4" />
                    Try again in {cooldown}s
                  </>
                ) : (
                  <>
                    Send Recovery OTP
                    <ArrowRight className="size-4" />
                  </>
                )}
              </button>
            </form>

            <div className="mt-6 text-center border-t border-white/5 pt-4 text-xs text-slate-400">
              <span>Remembered your PIN? </span>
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

export default function ForgotSecurePinPage() {
  return (
    <Suspense fallback={<div className="p-8 text-slate-400">Loading PIN recovery form...</div>}>
      <ForgotSecurePinContent />
    </Suspense>
  )
}
