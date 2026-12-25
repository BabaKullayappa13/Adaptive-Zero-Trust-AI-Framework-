'use client'

import { useEffect, useState, useCallback, useMemo } from 'react'
import { RefreshCw, ShieldAlert, Search, X } from 'lucide-react'
import AdminSessionGuard from '@/components/admin-session-guard'
import AdminSidebar from '@/components/admin/admin-sidebar'
import AdminHeader from '@/components/admin/admin-header'
import { apiClient, getApiErrorMessage } from '@/lib/api'
import { formatTimestampIST } from '@/lib/date-utils'
import { formatFixed } from '@/lib/number-utils'

function getSessionStateLabel(s: any): string {
  if (s.step_up_required) return 'STEP-UP REQUIRED'
  if (s.session_status && String(s.session_status).trim()) return String(s.session_status).toUpperCase()
  return s.is_active ? 'ACTIVE' : 'REVOKED'
}

function getSessionRiskLevel(s: any): string {
  if (s.risk_level && String(s.risk_level).trim()) return String(s.risk_level).toUpperCase()
  const score = Number(s.risk_score ?? 0)
  if (!Number.isFinite(score) || score <= 29) return 'LOW'
  if (score <= 59) return 'MEDIUM'
  if (score <= 79) return 'HIGH'
  return 'CRITICAL'
}

export default function AdminSecurityPage() {
  const [sessions, setSessions] = useState<any[]>([])
  const [authStats, setAuthStats] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [fetchError, setFetchError] = useState<string | null>(null)
  const [searchQuery, setSearchQuery] = useState('')

  const fetchData = useCallback(async () => {
    setLoading(true)
    setFetchError(null)
    try {
      const [sessRes, statsRes] = await Promise.all([
        apiClient.getAdminSessions({ limit: 250 }),
        apiClient.getAdminAuthStats(),
      ])
      setSessions(Array.isArray(sessRes.data) ? sessRes.data : [])
      setAuthStats(statsRes.data || null)
    } catch (err) {
      setFetchError(getApiErrorMessage(err, 'Failed to load live security posture telemetry.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void fetchData()
    const timer = window.setInterval(() => {
      void fetchData()
    }, 20000)
    return () => window.clearInterval(timer)
  }, [fetchData])

  const filteredSessions = useMemo(() => {
    const raw = searchQuery.trim().toLowerCase()
    if (!raw) return sessions
    const normalizedIdQuery = raw.startsWith('#') ? raw.slice(1) : raw
    return sessions.filter((s) => {
      const userName = String(s.user_name || '').toLowerCase()
      const email = String(s.email || '').toLowerCase()
      const sid = String(s.session_id ?? '').toLowerCase()
      const ip = String(s.ip_address || '').toLowerCase()
      const statusText = getSessionStateLabel(s).toLowerCase()
      const activeText = s.is_active ? 'active' : 'revoked'
      const riskLevel = getSessionRiskLevel(s).toLowerCase()
      return (
        userName.includes(raw) ||
        email.includes(raw) ||
        sid.includes(normalizedIdQuery) ||
        `#${sid}`.includes(raw) ||
        ip.includes(raw) ||
        statusText.includes(raw) ||
        activeText.includes(raw) ||
        riskLevel.includes(raw)
      )
    })
  }, [sessions, searchQuery])

  return (
    <>
      <AdminSessionGuard />
      <div className="flex flex-col lg:flex-row min-h-screen bg-slate-950 text-slate-100">
        <AdminSidebar />
        <main className="flex-1 px-4 py-6 sm:px-8 lg:px-12 overflow-y-auto">
          <div className="max-w-7xl mx-auto space-y-8">
            <AdminHeader
              title="Live Threat Feed & Security Posture"
              eyebrow="Security Operations Center"
              description="Live Zero Trust session inventory, real-time risk scores, and step-up MFA enforcement."
              icon={ShieldAlert}
            >
              <button
                type="button"
                onClick={() => void fetchData()}
                disabled={loading}
                className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-slate-900/60 px-4 py-2 text-xs font-semibold text-slate-300 hover:border-cyan-400/40 hover:text-cyan-200 transition disabled:opacity-50"
              >
                <RefreshCw className={`size-3.5 ${loading ? 'animate-spin' : ''}`} />
                Refresh Telemetry
              </button>
            </AdminHeader>

            {fetchError && (
              <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-xs text-rose-200">
                <span>{fetchError}</span>
                <button
                  type="button"
                  onClick={() => void fetchData()}
                  className="rounded-lg border border-rose-400/40 px-3 py-1 font-semibold hover:bg-rose-500/20"
                >
                  Retry
                </button>
              </div>
            )}

            {/* Stats Bar */}
            <section className="grid gap-4 sm:grid-cols-4">
              <div className="soc-panel p-5">
                <p className="eyebrow">Successful Logins</p>
                <p className="mt-2 font-mono text-2xl font-bold text-emerald-300">{authStats?.successful_logins ?? 0}</p>
                <p className="mt-1 text-xs text-slate-500">MFA Completed Logins</p>
              </div>
              <div className="soc-panel p-5">
                <p className="eyebrow">Secret PIN Checks</p>
                <p className="mt-2 font-mono text-2xl font-bold text-cyan-300">{authStats?.secret_pin_verifications ?? 0}</p>
                <p className="mt-1 text-xs text-slate-500">Zero-Knowledge Verification</p>
              </div>
              <div className="soc-panel p-5">
                <p className="eyebrow">Step-Up Challenges</p>
                <p className="mt-2 font-mono text-2xl font-bold text-amber-300">{authStats?.continuous_step_ups_triggered ?? 0}</p>
                <p className="mt-1 text-xs text-slate-500">Continuous Risk Elevation</p>
              </div>
              <div className="soc-panel p-5">
                <p className="eyebrow">MFA Adoption Rate</p>
                <p className="mt-2 font-mono text-2xl font-bold text-violet-300">{authStats?.mfa_adoption_rate_percent ?? 100.0}%</p>
                <p className="mt-1 text-xs text-slate-500">Enrolled Users</p>
              </div>
            </section>

            {/* Sessions Table */}
            <section className="soc-panel overflow-hidden">
              <div className="border-b border-white/10 p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                  <h3 className="text-base font-semibold text-white">Live Zero Trust User Sessions</h3>
                  <p className="text-xs text-slate-400 mt-1">
                    Showing {filteredSessions.length} of {sessions.length} live sessions
                  </p>
                </div>
                <div className="relative w-full sm:w-96">
                  <Search className="size-4 text-slate-500 absolute left-3 top-2.5 pointer-events-none" />
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    aria-label="Search live Zero Trust user sessions by username, email, session ID, IP address, session status, or risk level"
                    placeholder="Search username, email, session ID, IP, status, risk..."
                    className="w-full rounded-xl border border-white/10 bg-slate-900 pl-9 pr-20 py-2 text-xs text-slate-200 placeholder-slate-500 focus:border-cyan-400 focus:outline-none"
                  />
                  {searchQuery && (
                    <button
                      type="button"
                      onClick={() => setSearchQuery('')}
                      aria-label="Clear search query"
                      className="absolute right-2 top-1.5 inline-flex items-center gap-1 rounded-lg border border-white/10 bg-slate-800 px-2 py-0.5 text-[11px] font-semibold text-slate-300 hover:text-white transition"
                    >
                      <X className="size-3" />
                      Clear
                    </button>
                  )}
                </div>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[860px] text-left text-xs">
                  <thead className="border-b border-white/10 bg-white/[.02] uppercase tracking-wider text-slate-400">
                    <tr>
                      <th className="px-5 py-3.5 font-semibold">Session ID</th>
                      <th className="px-5 py-3.5 font-semibold">User</th>
                      <th className="px-5 py-3.5 font-semibold">Trust Score</th>
                      <th className="px-5 py-3.5 font-semibold">Risk</th>
                      <th className="px-5 py-3.5 font-semibold">Status</th>
                      <th className="px-5 py-3.5 font-semibold">IP Address</th>
                      <th className="px-5 py-3.5 font-semibold">Started At</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/[.06]">
                    {filteredSessions.length > 0 ? (
                      filteredSessions.map((s) => {
                        const stateLabel = getSessionStateLabel(s)
                        const riskLevel = getSessionRiskLevel(s)
                        const riskBadgeClass =
                          riskLevel === 'CRITICAL'
                            ? 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                            : riskLevel === 'HIGH'
                            ? 'bg-orange-500/15 text-orange-300 border-orange-500/30'
                            : riskLevel === 'MEDIUM'
                            ? 'bg-amber-400/10 text-amber-300 border-amber-400/30'
                            : 'bg-emerald-400/10 text-emerald-300 border-emerald-400/30'
                        return (
                          <tr key={s.session_id} className="hover:bg-white/[.02]">
                            <td className="px-5 py-3.5 font-mono font-bold text-cyan-300">#{s.session_id}</td>
                            <td className="px-5 py-3.5">
                              <div className="font-semibold text-slate-200">{s.user_name || 'Operator'}</div>
                              <div className="text-[11px] text-slate-400">{s.email}</div>
                            </td>
                            <td className="px-5 py-3.5 font-mono text-emerald-300">{formatFixed(s.trust_score, 1)}/100</td>
                            <td className="px-5 py-3.5">
                              <div className="flex items-center gap-2">
                                <span className="font-mono text-slate-200">{formatFixed(s.risk_score, 1)}/100</span>
                                <span className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${riskBadgeClass}`}>
                                  {riskLevel}
                                </span>
                              </div>
                            </td>
                            <td className="px-5 py-3.5">
                              <span className={`rounded-full px-2.5 py-0.5 font-semibold ${
                                s.step_up_required
                                  ? 'bg-amber-400/15 text-amber-300'
                                  : s.is_active
                                  ? 'bg-emerald-400/10 text-emerald-300'
                                  : 'bg-rose-400/10 text-rose-300'
                              }`}>
                                {stateLabel}
                              </span>
                            </td>
                            <td className="px-5 py-3.5 font-mono text-slate-400">{s.ip_address || '127.0.0.1'}</td>
                            <td className="px-5 py-3.5 font-mono text-slate-400">{formatTimestampIST(s.created_at)}</td>
                          </tr>
                        )
                      })
                    ) : (
                      <tr>
                        <td colSpan={7} className="px-5 py-10 text-center text-slate-400">
                          {loading && sessions.length === 0 ? (
                            'Loading sessions...'
                          ) : searchQuery.trim() ? (
                            <div className="flex flex-col items-center gap-2">
                              <span className="font-medium text-slate-300">No matching sessions found</span>
                              <button
                                type="button"
                                onClick={() => setSearchQuery('')}
                                className="rounded-lg border border-white/10 bg-slate-900 px-3 py-1 text-xs font-semibold text-cyan-300 hover:border-cyan-400/40"
                              >
                                Clear Search
                              </button>
                            </div>
                          ) : (
                            'No active sessions recorded.'
                          )}
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </section>
          </div>
        </main>
      </div>
    </>
  )
}
