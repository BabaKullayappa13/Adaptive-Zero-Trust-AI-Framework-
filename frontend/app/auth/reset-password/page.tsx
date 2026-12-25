'use client'

import Link from 'next/link'
import { FormEvent, useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { apiClient, getApiErrorMessage } from '@/lib/api'

export default function ResetPasswordPage() {
  const router = useRouter()
  const [email, setEmail] = useState('')
  const [token, setToken] = useState('')
  const [password, setPassword] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)

  useEffect(() => {
    if (typeof window === 'undefined') return
    const params = new URLSearchParams(window.location.search)
    const emailParam = params.get('email')
    const tokenParam = params.get('token')
    if (emailParam) setEmail(emailParam)
    if (tokenParam) setToken(tokenParam)
  }, [])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    if (password.length < 8) return setError('Password must be at least 8 characters.')
    if (password !== confirmation) return setError('Passwords do not match.')
    setIsLoading(true)
    try {
      await apiClient.resetPassword(email, token, password)
      router.replace('/auth/login?reset=success')
    } catch (requestError: any) {
      setError(
        requestError?.response?.status === 429
          ? 'Too many requests. Please wait and try again.'
          : getApiErrorMessage(requestError, 'Unable to reset your password. The link may be invalid or expired.')
      )
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <main className="soc-shell flex min-h-screen items-center justify-center px-5 py-12">
      <section className="w-full max-w-md rounded-2xl border border-white/10 bg-slate-900/70 p-6 sm:p-8 backdrop-blur-xl shadow-2xl space-y-6">
        <div className="text-center space-y-2">
          <h1 className="text-2xl font-bold text-slate-100">Reset Password</h1>
          <p className="text-xs text-slate-400">Use the 6-digit Neon Auth OTP sent to your email to set a strong new password.</p>
        </div>
        <form onSubmit={handleSubmit} className="space-y-4">
          <input aria-label="Email Address" type="email" value={email} onChange={(event) => setEmail(event.target.value)} className="w-full rounded-xl border border-white/10 bg-slate-800/80 px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400" placeholder="Email Address" required disabled={isLoading} />
          <input aria-label="Verification OTP" value={token} onChange={(event) => setToken(event.target.value)} className="w-full rounded-xl border border-white/10 bg-slate-800/80 px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400" placeholder="6-digit OTP code" required disabled={isLoading} />
          <input aria-label="New password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} className="w-full rounded-xl border border-white/10 bg-slate-800/80 px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400" placeholder="New password" required disabled={isLoading} />
          <input aria-label="Confirm new password" type="password" value={confirmation} onChange={(event) => setConfirmation(event.target.value)} className="w-full rounded-xl border border-white/10 bg-slate-800/80 px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-cyan-400 focus:outline-none focus:ring-1 focus:ring-cyan-400" placeholder="Confirm new password" required disabled={isLoading} />
          {error && <p role="alert" className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-200">{error}</p>}
          <button type="submit" disabled={isLoading} className="w-full flex items-center justify-center gap-2 rounded-xl bg-cyan-400 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:opacity-50 disabled:cursor-not-allowed">{isLoading ? 'Resetting...' : 'Reset Password'}</button>
        </form>
        <div className="border-t border-white/10 pt-4 text-center text-xs">
          <Link href="/auth/login" className="font-semibold text-cyan-300 hover:text-cyan-200 hover:underline">Return to Sign In</Link>
        </div>
      </section>
    </main>
  )
}
