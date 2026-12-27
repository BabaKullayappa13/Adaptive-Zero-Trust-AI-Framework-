'use client'

import { useEffect, useMemo, useRef, useState } from 'react'
import { useRouter } from 'next/navigation'
import { ArrowRight, CheckCircle2, Eye, EyeOff, Lock, Mail, RefreshCw, ShieldAlert, ShieldCheck, User, XCircle } from 'lucide-react'
import { getAuthErrorMessage, useAuthStore } from '@/lib/auth-store'
import Link from 'next/link'

export default function RegisterPage() {
  const router = useRouter()
  const { register, isLoading } = useAuthStore()

  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)
  const [localError, setLocalError] = useState('')
  const [localSuccess, setLocalSuccess] = useState('')
  const errorRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (localError) {
      errorRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' })
    }
  }, [localError])

  const passwordRules = useMemo(() => {
    const hasUpper = /[A-Z]/.test(password)
    const hasLower = /[a-z]/.test(password)
    const hasDigit = /[0-9]/.test(password)
    const hasSpecial = /[^A-Za-z0-9\s]/.test(password)
    const hasMinLen = password.length >= 8
    return [
      { id: 'upper', label: 'At least one uppercase letter (A–Z)', met: hasUpper },
      { id: 'lower', label: 'At least one lowercase letter (a–z)', met: hasLower },
      { id: 'digit', label: 'At least one number (0–9)', met: hasDigit },
      { id: 'special', label: 'At least one special character (@, #, $, %, &, !, *)', met: hasSpecial },
      { id: 'length', label: 'Minimum 8 characters in length', met: hasMinLen },
    ]
  }, [password])

  const metCount = useMemo(() => passwordRules.filter((r) => r.met).length, [passwordRules])
  const allRulesMet = metCount === passwordRules.length
  const passwordsMatch = Boolean(password) && password === confirmPassword

  const strengthInfo = useMemo(() => {
    if (!password) return { label: 'None', color: 'text-slate-500', bar: 'bg-slate-700', width: 'w-0' }
    if (allRulesMet && password.length >= 12) return { label: 'Strong', color: 'text-emerald-400', bar: 'bg-emerald-400', width: 'w-full' }
    if (allRulesMet) return { label: 'Strong', color: 'text-emerald-400', bar: 'bg-emerald-400', width: 'w-5/6' }
    if (metCount >= 3) return { label: 'Medium', color: 'text-amber-300', bar: 'bg-amber-400', width: 'w-3/5' }
    return { label: 'Weak', color: 'text-rose-400', bar: 'bg-rose-500', width: 'w-1/4' }
  }, [password, allRulesMet, metCount])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLocalError('')
    setLocalSuccess('')

    if (!email || !password || !confirmPassword) {
      setLocalError('Please fill in all required fields.')
      return
    }

    if (!allRulesMet) {
      const missing = passwordRules.filter((r) => !r.met).map((r) => r.label)
      setLocalError(`Password requirements not met: ${missing.join(', ')}.`)
      return
    }

    if (password !== confirmPassword) {
      setLocalError('Passwords do not match.')
      return
    }

    try {
      const res = await register(email.trim(), password, name.trim() || 'Security Operator')
      if (res?.status !== 'SUCCESS' || res?.email_verified === true) {
        throw new Error(res?.message || 'Registration was not accepted. Please try again.')
      }
      setLocalSuccess(res.message || 'Account created. Verification code sent. Redirecting to email verification...')
      setTimeout(() => {
        router.push('/verify-email?email=' + encodeURIComponent(email.trim()))
      }, 1400)
    } catch (err: any) {
      setLocalError(getAuthErrorMessage(err, 'Registration failed. Please try again.'))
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
          <p className="eyebrow text-cyan-300">Next-Generation Zero Trust Identity</p>
          <h1 className="mt-5 text-5xl font-semibold leading-[1.08] tracking-tight text-slate-50">
            Continuous MFA &<br />
            <span className="text-cyan-300">Adaptive Risk Engine</span>
          </h1>
          <p className="mt-6 max-w-lg text-base leading-7 text-slate-400">
            Register your operator account with password security and software-only multi-factor protection. After registration, complete email verification and one-time Secure PIN setup.
          </p>

          <div className="mt-8 space-y-3">
            <div className="flex items-center gap-3 rounded-2xl border border-white/10 bg-white/[.03] p-3 text-xs text-slate-300">
              <span className="flex size-6 items-center justify-center rounded-lg bg-cyan-400/10 font-mono text-cyan-300 font-bold">1</span>
              <span>Account Registration & Verification Email</span>
            </div>
            <div className="flex items-center gap-3 rounded-2xl border border-white/10 bg-white/[.03] p-3 text-xs text-slate-300">
              <span className="flex size-6 items-center justify-center rounded-lg bg-cyan-400/10 font-mono text-cyan-300 font-bold">2</span>
              <span>One-Time Permanent 6-Digit Secure PIN Setup</span>
            </div>
            <div className="flex items-center gap-3 rounded-2xl border border-white/10 bg-white/[.03] p-3 text-xs text-slate-300">
              <span className="flex size-6 items-center justify-center rounded-lg bg-cyan-400/10 font-mono text-cyan-300 font-bold">3</span>
              <span>Zero Trust Continuous Behavioral Monitoring</span>
            </div>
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
                <ShieldCheck className="size-6" />
              </div>
              <h2 className="text-xl font-bold text-slate-100">Create Operator Account</h2>
              <p className="mt-1 text-xs text-slate-400">
                Begin onboarding into the Zero Trust MFA Architecture
              </p>
            </div>

            {localError && (
              <div
                ref={errorRef}
                role="alert"
                className="mb-4 flex items-start gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-300"
              >
                <ShieldAlert className="mt-0.5 size-4 shrink-0 text-rose-400" />
                <span>
                  {localError}
                  {localError.toLowerCase().includes('not verified') && email.trim() && (
                    <>
                      {' '}
                      <Link
                        href={`/verify-email?email=${encodeURIComponent(email.trim())}`}
                        className="font-semibold text-cyan-300 underline hover:text-cyan-200"
                      >
                        Go to email verification
                      </Link>
                    </>
                  )}
                </span>
              </div>
            )}

            {localSuccess && (
              <div className="mb-4 flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-300">
                <CheckCircle2 className="size-4 shrink-0 text-emerald-400" />
                <span>{localSuccess}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
                  Full Name / Operator Alias
                </label>
                <div className="relative mt-1">
                  <User className="absolute left-3.5 top-3 size-4 text-slate-500" />
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Security Operator"
                    className="w-full rounded-xl border border-white/10 bg-slate-800/80 pl-10 pr-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
                  Corporate / Operator Email
                </label>
                <div className="relative mt-1">
                  <Mail className="absolute left-3.5 top-3 size-4 text-slate-500" />
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="operator@zerotrust.ai"
                    required
                    className="w-full rounded-xl border border-white/10 bg-slate-800/80 pl-10 pr-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400"
                  />
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between">
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
                    Account Password
                  </label>
                  {password && (
                    <span className={`text-[11px] font-semibold ${strengthInfo.color}`}>
                      Strength: {strengthInfo.label}
                    </span>
                  )}
                </div>
                <div className="relative mt-1">
                  <Lock className="absolute left-3.5 top-3 size-4 text-slate-500" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••••••"
                    required
                    className="w-full rounded-xl border border-white/10 bg-slate-800/80 pl-10 pr-10 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400"
                  />
                  <button
                    type="button"
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    onClick={() => setShowPassword((v) => !v)}
                    className="absolute right-3 top-2.5 rounded p-0.5 text-slate-400 hover:text-cyan-300"
                  >
                    {showPassword ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
                  </button>
                </div>

                {/* Strength meter + real-time checklist */}
                <div className="mt-2.5 space-y-2 rounded-xl border border-white/10 bg-slate-950/60 p-3">
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                    <div className={`h-full transition-all duration-200 ${strengthInfo.bar} ${strengthInfo.width}`} />
                  </div>
                  <ul className="space-y-1">
                    {passwordRules.map((rule) => (
                      <li
                        key={rule.id}
                        className={`flex items-center gap-2 text-[11px] transition-colors ${
                          rule.met ? 'text-emerald-300' : 'text-slate-400'
                        }`}
                      >
                        {rule.met ? (
                          <CheckCircle2 className="size-3.5 shrink-0 text-emerald-400" />
                        ) : (
                          <XCircle className="size-3.5 shrink-0 text-slate-500" />
                        )}
                        <span>{rule.label}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between">
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
                    Confirm Password
                  </label>
                  {confirmPassword && (
                    <span className={`text-[11px] font-semibold ${passwordsMatch ? 'text-emerald-400' : 'text-rose-400'}`}>
                      {passwordsMatch ? 'Passwords match' : 'Passwords do not match'}
                    </span>
                  )}
                </div>
                <div className="relative mt-1">
                  <Lock className="absolute left-3.5 top-3 size-4 text-slate-500" />
                  <input
                    type={showConfirmPassword ? 'text' : 'password'}
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder="••••••••••••"
                    required
                    className="w-full rounded-xl border border-white/10 bg-slate-800/80 pl-10 pr-10 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400"
                  />
                  <button
                    type="button"
                    aria-label={showConfirmPassword ? 'Hide confirm password' : 'Show confirm password'}
                    onClick={() => setShowConfirmPassword((v) => !v)}
                    className="absolute right-3 top-2.5 rounded p-0.5 text-slate-400 hover:text-cyan-300"
                  >
                    {showConfirmPassword ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={isLoading || !allRulesMet || !passwordsMatch || !email.trim()}
                className="w-full flex items-center justify-center gap-2 rounded-xl bg-cyan-400 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {isLoading ? (
                  <>
                    <RefreshCw className="size-4 animate-spin" />
                    Registering Account...
                  </>
                ) : (
                  <>
                    Continue to Email Verification
                    <ArrowRight className="size-4" />
                  </>
                )}
              </button>
            </form>

            <div className="mt-6 text-center border-t border-white/5 pt-4 text-xs text-slate-400">
              <span>Already have an account? </span>
              <Link href="/auth/login" className="font-semibold text-cyan-300 hover:text-cyan-200">
                Sign In
              </Link>
            </div>
          </div>
        </div>
      </section>
    </main>
  )
}
