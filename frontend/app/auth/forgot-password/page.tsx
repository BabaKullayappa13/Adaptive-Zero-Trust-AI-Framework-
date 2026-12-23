'use client'

import Link from 'next/link'
import { FormEvent, useEffect, useState } from 'react'
import { KeyRound, Mail, RefreshCw, ShieldCheck } from 'lucide-react'
import { apiClient, getApiErrorMessage } from '@/lib/api'

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)

  useEffect(() => {
    if (typeof window === 'undefined') return
    const params = new URLSearchParams(window.location.search)
    const emailParam = params.get('email')
    if (emailParam) setEmail(emailParam)
  }, [])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setMessage('')
    const trimmed = email.trim()
    if (!trimmed || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmed)) {
      setError('Please enter a valid email address.')
      return
    }
    setIsLoading(true)
    try {
      const response = await apiClient.forgotPassword(trimmed)
      setMessage(response.data?.message ?? 'If the account exists, a reset link has been sent.')
    } catch (requestError: any) {
      setError(
        requestError?.response?.status === 429
          ? 'Too many requests. Please wait and try again.'
          : getApiErrorMessage(requestError, 'Unable to process the reset request right now. Please try again.')
      )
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
          <p className="text-xs text-slate-400">Enter your email address to receive a time-limited password reset link.</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <label htmlFor="email" className="block text-xs font-semibold uppercase tracking-wider text-slate-300">Email Address</label>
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
          {message && <p role="status" className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-200">{message}</p>}
          {error && <p role="alert" className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-200">{error}</p>}
          <button
            type="submit"
            disabled={isLoading}
            className="w-full flex items-center justify-center gap-2 rounded-xl bg-cyan-400 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isLoading && <RefreshCw className="size-4 animate-spin" />}
            {isLoading ? 'Sending...' : 'Send Reset Link'}
          </button>
        </form>

        <div className="border-t border-white/10 pt-4 text-center text-xs">
          <Link href="/auth/login" className="font-semibold text-cyan-300 hover:text-cyan-200 hover:underline">Return to Sign In</Link>
        </div>
      </section>
    </main>
  )
}
