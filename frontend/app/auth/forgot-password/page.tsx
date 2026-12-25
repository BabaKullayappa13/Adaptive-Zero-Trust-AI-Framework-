'use client'

import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { FormEvent, useEffect, useState } from 'react'
import { CheckCircle2, KeyRound, Lock, Mail, RefreshCw, ShieldAlert, ShieldCheck } from 'lucide-react'
import { apiClient, getApiErrorMessage } from '@/lib/api'

type RecoveryStep = 'EMAIL' | 'OTP' | 'NEW_PASSWORD'

export default function ForgotPasswordPage() {
  const router = useRouter()
  const [step, setStep] = useState<RecoveryStep>('EMAIL')
  const [email, setEmail] = useState('')
  const [otp, setOtp] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [resendCooldown, setResendCooldown] = useState(0)

  useEffect(() => {
    if (typeof window === 'undefined') return
    const params = new URLSearchParams(window.location.search)
    const emailParam = params.get('email')
    if (emailParam) setEmail(emailParam)
  }, [])

  useEffect(() => {
    if (resendCooldown <= 0) return
    const t = window.setTimeout(() => setResendCooldown((prev) => Math.max(0, prev - 1)), 1000)
    return () => window.clearTimeout(t)
  }, [resendCooldown])

  const trimmedEmail = email.trim()

  async function handleRequestOtp(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setMessage('')
    if (!trimmedEmail || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail)) {
      setError('Please enter a valid email address.')
      return
    }
    setIsLoading(true)
    try {
      const response = await apiClient.forgotPassword(trimmedEmail)
      setMessage(
        response.data?.message ||
          'If an account exists for this email address, a verification OTP has been sent via Neon Auth.'
      )
      setResendCooldown(30)
      setStep('OTP')
    } catch (requestError: any) {
      setError(
        requestError?.response?.status === 429
          ? 'Too many requests. Please wait before requesting another OTP.'
          : getApiErrorMessage(requestError, 'Unable to request password reset OTP right now. Please try again.')
      )
    } finally {
      setIsLoading(false)
    }
  }

  async function handleResendOtp() {
    if (resendCooldown > 0 || isLoading) return
    setError('')
    setMessage('')
    setIsLoading(true)
    try {
      const response = await apiClient.forgotPassword(trimmedEmail)
      setMessage(
        response.data?.message ||
          'If an account exists for this email address, a fresh verification OTP has been sent.'
      )
      setResendCooldown(30)
    } catch (requestError: any) {
      setError(
        requestError?.response?.status === 429
          ? 'Too many OTP requests. Please wait and try again.'
          : getApiErrorMessage(requestError, 'Unable to resend OTP right now.')
      )
    } finally {
      setIsLoading(false)
    }
  }

  async function handleVerifyOtp(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setMessage('')
    const otpClean = otp.trim()
    if (!/^\d{6}$/.test(otpClean)) {
      setError('Please enter the 6-digit numeric verification OTP from your email.')
      return
    }
    setIsLoading(true)
    try {
      const response = await apiClient.verifyResetOtp(trimmedEmail, otpClean)
      setMessage(response.data?.message || 'OTP verified successfully. Please set your new password.')
      setStep('NEW_PASSWORD')
    } catch (requestError: any) {
      setError(
        requestError?.response?.status === 429
          ? 'Too many verification attempts. Please wait or request a new OTP.'
          : getApiErrorMessage(requestError, 'Invalid or expired verification OTP.')
      )
    } finally {
      setIsLoading(false)
    }
  }

  const passwordRules = {
    length: newPassword.length >= 8,
    upper: /[A-Z]/.test(newPassword),
    lower: /[a-z]/.test(newPassword),
    digit: /\d/.test(newPassword),
    special: /[^A-Za-z0-9]/.test(newPassword),
  }
  const passwordValid = Object.values(passwordRules).every(Boolean)

  async function handleResetPassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setMessage('')
    if (!passwordValid) {
      setError('Password must be at least 8 characters and include uppercase, lowercase, number, and special character.')
      return
    }
    if (newPassword !== confirmPassword) {
      setError('New password and confirmation password do not match.')
      return
    }
    setIsLoading(true)
    try {
      const response = await apiClient.resetPassword(trimmedEmail, otp.trim(), newPassword)
      setMessage(response.data?.message || 'Password reset successfully. Redirecting to Sign In...')
      setOtp('')
      setNewPassword('')
      setConfirmPassword('')
      window.setTimeout(() => {
        router.replace('/auth/login?reset=success')
      }, 1000)
    } catch (requestError: any) {
      const detail = getApiErrorMessage(requestError, 'Unable to reset password right now.')
      setError(detail)
      if (detail.toLowerCase().includes('otp') || detail.toLowerCase().includes('expired')) {
        setStep('OTP')
      }
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <main className="soc-shell flex min-h-screen items-center justify-center px-5 py-12">
      <section className="w-full max-w-md rounded-2xl border border-white/10 bg-slate-900/70 p-6 sm:p-8 backdrop-blur-xl shadow-2xl space-y-6">
        <div className="text-center space-y-2">
          <Link href="/" className="inline-flex items-center gap-2 text-xs font-bold tracking-wider text-slate-200 mb-2">
            <ShieldCheck className="size-4 text-cyan-300" />
            ADAPTIVE ZERO TRUST AI
          </Link>
          <div className="mx-auto flex size-12 items-center justify-center rounded-2xl border border-cyan-400/30 bg-cyan-400/10 text-cyan-300">
            <KeyRound className="size-6" />
          </div>
          <h1 className="text-2xl font-bold text-slate-100">Forgot Password</h1>
          <p className="text-xs text-slate-400">
            {step === 'EMAIL' && 'Step 1 of 3: Enter your registered email to receive a Neon Auth verification OTP.'}
            {step === 'OTP' && 'Step 2 of 3: Enter the 6-digit OTP sent to your email address.'}
            {step === 'NEW_PASSWORD' && 'Step 3 of 3: Create a strong new password for your account.'}
          </p>
        </div>

        {/* Step Indicator */}
        <div className="grid grid-cols-3 gap-2 text-[10px] font-semibold uppercase tracking-wider text-center">
          <div className={`rounded-lg py-1.5 border ${step === 'EMAIL' ? 'border-cyan-400/50 bg-cyan-400/15 text-cyan-200' : 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'}`}>
            1. Email
          </div>
          <div className={`rounded-lg py-1.5 border ${step === 'OTP' ? 'border-cyan-400/50 bg-cyan-400/15 text-cyan-200' : step === 'NEW_PASSWORD' ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300' : 'border-white/10 bg-white/[.02] text-slate-500'}`}>
            2. Verify OTP
          </div>
          <div className={`rounded-lg py-1.5 border ${step === 'NEW_PASSWORD' ? 'border-cyan-400/50 bg-cyan-400/15 text-cyan-200' : 'border-white/10 bg-white/[.02] text-slate-500'}`}>
            3. New Password
          </div>
        </div>

        {message && (
          <div role="status" className="flex items-start gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-200">
            <CheckCircle2 className="size-4 shrink-0 text-emerald-400 mt-0.5" />
            <span>{message}</span>
          </div>
        )}
        {error && (
          <div role="alert" className="flex items-start gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-200">
            <ShieldAlert className="size-4 shrink-0 text-rose-400 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        {step === 'EMAIL' && (
          <form onSubmit={handleRequestOtp} className="space-y-4">
            <div className="space-y-1.5">
              <label htmlFor="email" className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
                Email Address
              </label>
              <div className="relative">
                <Mail className="absolute left-3.5 top-3 size-4 text-slate-500" />
                <input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="operator@zerotrust.ai"
                  className="w-full rounded-xl border border-white/10 bg-slate-800/80 pl-10 pr-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400"
                  required
                  disabled={isLoading}
                />
              </div>
            </div>
            <button
              type="submit"
              disabled={isLoading}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-cyan-400 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isLoading && <RefreshCw className="size-4 animate-spin" />}
              {isLoading ? 'Sending OTP...' : 'Send Reset OTP'}
            </button>
          </form>
        )}

        {step === 'OTP' && (
          <form onSubmit={handleVerifyOtp} className="space-y-4">
            <div className="space-y-1.5">
              <label htmlFor="reset-otp" className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
                6-Digit Verification OTP
              </label>
              <input
                id="reset-otp"
                type="text"
                inputMode="numeric"
                autoComplete="one-time-code"
                maxLength={6}
                value={otp}
                onChange={(event) => setOtp(event.target.value.replace(/\D/g, '').slice(0, 6))}
                placeholder="Enter 6-digit OTP"
                className="w-full rounded-xl border border-white/10 bg-slate-800/80 px-3.5 py-2.5 text-center font-mono text-xl tracking-[0.35em] text-cyan-300 placeholder-slate-600 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400"
                required
                disabled={isLoading}
              />
            </div>
            <button
              type="submit"
              disabled={isLoading || otp.length !== 6}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-cyan-400 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isLoading && <RefreshCw className="size-4 animate-spin" />}
              {isLoading ? 'Verifying OTP...' : 'Verify OTP'}
            </button>
            <div className="flex items-center justify-between text-xs pt-1">
              <button
                type="button"
                onClick={() => { setStep('EMAIL'); setError(''); setMessage('') }}
                className="text-slate-400 hover:text-slate-200"
              >
                Change Email
              </button>
              <button
                type="button"
                onClick={() => void handleResendOtp()}
                disabled={resendCooldown > 0 || isLoading}
                className="font-semibold text-cyan-300 hover:text-cyan-200 disabled:text-slate-500 disabled:cursor-not-allowed"
              >
                {resendCooldown > 0 ? `Resend OTP in ${resendCooldown}s` : 'Resend OTP'}
              </button>
            </div>
          </form>
        )}

        {step === 'NEW_PASSWORD' && (
          <form onSubmit={handleResetPassword} className="space-y-4">
            <div className="space-y-1.5">
              <label htmlFor="new-password" className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
                New Password
              </label>
              <div className="relative">
                <Lock className="absolute left-3.5 top-3 size-4 text-slate-500" />
                <input
                  id="new-password"
                  type="password"
                  value={newPassword}
                  onChange={(event) => setNewPassword(event.target.value)}
                  placeholder="Enter strong new password"
                  className="w-full rounded-xl border border-white/10 bg-slate-800/80 pl-10 pr-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400"
                  required
                  disabled={isLoading}
                />
              </div>
            </div>
            <div className="space-y-1.5">
              <label htmlFor="confirm-password" className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
                Confirm New Password
              </label>
              <div className="relative">
                <Lock className="absolute left-3.5 top-3 size-4 text-slate-500" />
                <input
                  id="confirm-password"
                  type="password"
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  placeholder="Confirm new password"
                  className="w-full rounded-xl border border-white/10 bg-slate-800/80 pl-10 pr-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400"
                  required
                  disabled={isLoading}
                />
              </div>
            </div>
            <div className="rounded-xl border border-white/10 bg-white/[.02] p-3 text-[11px] text-slate-400 grid grid-cols-2 gap-1.5">
              <span className={passwordRules.length ? 'text-emerald-300' : ''}>8+ characters</span>
              <span className={passwordRules.upper ? 'text-emerald-300' : ''}>Uppercase letter</span>
              <span className={passwordRules.lower ? 'text-emerald-300' : ''}>Lowercase letter</span>
              <span className={passwordRules.digit ? 'text-emerald-300' : ''}>Number</span>
              <span className={passwordRules.special ? 'text-emerald-300' : ''}>Special symbol</span>
              <span className={newPassword && newPassword === confirmPassword ? 'text-emerald-300' : ''}>Passwords match</span>
            </div>
            <button
              type="submit"
              disabled={isLoading || !passwordValid || newPassword !== confirmPassword}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-cyan-400 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isLoading && <RefreshCw className="size-4 animate-spin" />}
              {isLoading ? 'Resetting Password...' : 'Reset Password'}
            </button>
          </form>
        )}

        <div className="border-t border-white/10 pt-4 text-center text-xs">
          <Link href="/auth/login" className="font-semibold text-cyan-300 hover:text-cyan-200 hover:underline">
            Return to Sign In
          </Link>
        </div>
      </section>
    </main>
  )
}
