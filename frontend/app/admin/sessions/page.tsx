'use client'

import { useEffect, useState, useCallback, useMemo } from 'react'
import {
  Radio,
  RefreshCw,
  AlertTriangle,
  Search,
  X,
  ArrowUpDown,
} from 'lucide-react'
import AdminSessionGuard from '@/components/admin-session-guard'
import AdminSidebar from '@/components/admin/admin-sidebar'
import AdminHeader from '@/components/admin/admin-header'
import { apiClient, getApiErrorMessage } from '@/lib/api'
import { formatTimestampIST } from '@/lib/date-utils'
import { formatFixed, toFiniteNumber } from '@/lib/number-utils'

export default function AdminSessionsPage() {
  const [sessions, setSessions] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [fetchError, setFetchError] = useState<string | null>(null)
  const [searchQuery, setSearchQuery] = useState('')
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('asc')

  const fetchSessions = useCallback(async (queryText: string = searchQuery, order: 'asc' | 'desc' = sortOrder) => {
    setLoading(true)
    setFetchError(null)
    try {
      const res = await apiClient.getAdminSessions({
        search: queryText.trim() || undefined,
        sortOrder: order,
        limit: 250,
      })
      const rows = Array.isArray(res.data) ? res.data : []
      // Enforce consistent numerical ordering by numeric session_id
      rows.sort((a: any, b: any) =>
        order === 'asc'
          ? Number(a.session_id) - Number(b.session_id)
          : Number(b.session_id) - Number(a.session_id)
      )
      setSessions(rows)
    } catch (err) {
      setFetchError(getApiErrorMessage(err, 'Failed to load active sessions.'))
    } finally {
      setLoading(false)
    }
  }, [searchQuery, sortOrder])

  useEffect(() => {
    const timer = setTimeout(() => {
      void fetchSessions(searchQuery, sortOrder)
    }, 180)
    return () => clearTimeout(timer)
  }, [searchQuery, sortOrder, fetchSessions])

  const displayedSessions = useMemo(() => {
    const q = searchQuery.trim().toLowerCase()
    const filtered = !q
      ? sessions
      : sessions.filter((s) => {
          const uname = String(s.user_name || '').toLowerCase()
          const email = String(s.email || '').toLowerCase()
          const uid = String(s.user_id || '').toLowerCase()
          const sid = String(s.session_id ?? '').toLowerCase()
          return uname.includes(q) || email.includes(q) || uid.includes(q) || sid.includes(q)
        })
    return [...filtered].sort((a, b) =>
      sortOrder === 'asc'
        ? Number(a.session_id) - Number(b.session_id)
        : Number(b.session_id) - Number(a.session_id)
    )
  }, [sessions, searchQuery, sortOrder])

  return (
    <>
      <AdminSessionGuard />
      <div className="flex flex-col lg:flex-row min-h-screen bg-slate-950 text-slate-100">
        <AdminSidebar />
        <main className="flex-1 px-4 py-6 sm:px-8 lg:px-12 overflow-y-auto">
          <div className="max-w-7xl mx-auto space-y-8">
            <AdminHeader
              title="Active Zero-Trust Sessions"
              eyebrow="Continuous Authentication Monitoring"
              description="Live session telemetry, continuous risk evaluation, and step-up MFA indicators across active client devices."
              icon={Radio}
            >
              <button
                type="button"
                onClick={() => setSortOrder((prev) => (prev === 'asc' ? 'desc' : 'asc'))}
                className="inline-flex items-center gap-1.5 rounded-xl border border-white/10 bg-slate-900/60 px-3.5 py-2 text-xs font-semibold text-slate-300 hover:border-cyan-400/40 hover:text-cyan-200 transition"
              >
                <ArrowUpDown className="size-3.5" />
                Session ID: {sortOrder === 'asc' ? 'Ascending (1, 2, 3...)' : 'Descending'}
              </button>
              <button
                type="button"
                onClick={() => void fetchSessions(searchQuery, sortOrder)}
                disabled={loading}
                className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-slate-900/60 px-4 py-2 text-xs font-semibold text-slate-300 hover:border-cyan-400/40 hover:text-cyan-200 transition disabled:opacity-50"
              >
                <RefreshCw className={`size-3.5 ${loading ? 'animate-spin' : ''}`} />
                Refresh Sessions
              </button>
            </AdminHeader>

            {fetchError && (
              <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-xs text-rose-200">
                <span>{fetchError}</span>
                <button
                  type="button"
                  onClick={() => void fetchSessions(searchQuery, sortOrder)}
                  className="rounded-lg border border-rose-400/40 px-3 py-1 font-semibold hover:bg-rose-500/20"
                >
                  Retry
                </button>
              </div>
            )}

            <section className="soc-panel overflow-hidden">
              <div className="p-5 border-b border-white/10 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                  <h2 className="text-base font-semibold text-white">Live Session Inventory</h2>
                  <p className="text-xs text-slate-400 mt-1">
                    {displayedSessions.filter((s) => s.is_active).length} active · Showing {displayedSessions.length} matching sessions
                  </p>
                </div>
                <div className="relative max-w-sm w-full">
                  <Search className="size-4 text-slate-500 absolute left-3 top-2.5" />
                  <input
                    type="text"
                    aria-label="Search sessions by username, email, user ID, or session ID"
                    placeholder="Search username, email, user ID, session ID..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="w-full bg-slate-900 border border-white/10 rounded-xl pl-9 pr-16 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-cyan-400"
                  />
                  {searchQuery && (
                    <button
                      type="button"
                      onClick={() => setSearchQuery('')}
                      aria-label="Clear session search"
                      className="absolute right-2 top-1 inline-flex items-center gap-1 rounded-lg border border-white/10 bg-slate-800 px-2 py-0.5 text-[11px] font-semibold text-slate-300 hover:text-white"
                    >
                      <X className="size-3" /> Clear
                    </button>
                  )}
                </div>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full min-w-[780px] text-left text-xs">
                  <thead className="border-b border-white/10 bg-white/[.02] uppercase tracking-wider text-slate-400">
                    <tr>
                      <th className="px-5 py-3.5 font-semibold">Session ID</th>
                      <th className="px-5 py-3.5 font-semibold">Username / Email</th>
                      <th className="px-5 py-3.5 font-semibold">Trust Score</th>
                      <th className="px-5 py-3.5 font-semibold">Risk Score</th>
                      <th className="px-5 py-3.5 font-semibold">Status</th>
                      <th className="px-5 py-3.5 font-semibold">IP Address</th>
                      <th className="px-5 py-3.5 font-semibold">Started At</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/[.06]">
                    {displayedSessions.length > 0 ? (
                      displayedSessions.map((s) => (
                        <tr key={s.session_id} className="hover:bg-white/[.02]">
                          <td className="px-5 py-3.5 font-mono text-[11px] font-bold text-cyan-300">
                            #{s.session_id}
                          </td>
                          <td className="px-5 py-3.5">
                            <div className="font-semibold text-slate-100">{s.user_name || 'Operator'}</div>
                            <div className="font-mono text-[11px] text-cyan-300">{s.email}</div>
                            <div className="font-mono text-[10px] text-slate-500">ID: {s.user_id}</div>
                          </td>
                          <td className="px-5 py-3.5 font-semibold text-emerald-400">
                            {formatFixed(s.trust_score, 1)}
                          </td>
                          <td className="px-5 py-3.5 font-semibold">
                            {(() => {
                              const riskNum = toFiniteNumber(s.risk_score)
                              return (
                                <span
                                  className={`px-2 py-0.5 rounded-full text-[10px] ${
                                    riskNum !== null && riskNum >= 60
                                      ? 'bg-rose-500/20 text-rose-300'
                                      : riskNum !== null && riskNum >= 30
                                      ? 'bg-amber-500/20 text-amber-300'
                                      : 'bg-emerald-500/20 text-emerald-300'
                                  }`}
                                >
                                  {formatFixed(s.risk_score, 1)}
                                </span>
                              )
                            })()}
                          </td>
                          <td className="px-5 py-3.5">
                            {s.is_active ? (
                              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-emerald-400/10 text-emerald-300 font-semibold text-[11px]">
                                <span className="size-1.5 rounded-full bg-emerald-400 animate-pulse" />
                                Active
                              </span>
                            ) : (
                              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-slate-800 text-slate-500 text-[11px]">
                                Terminated
                              </span>
                            )}
                            {s.step_up_required && (
                              <span className="ml-2 inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-amber-400/10 text-amber-300 text-[10px]">
                                <AlertTriangle className="size-2.5" /> Step-Up
                              </span>
                            )}
                          </td>
                          <td className="px-5 py-3.5 font-mono text-slate-400">
                            {s.ip_address || '127.0.0.1'}
                          </td>
                          <td className="px-5 py-3.5 font-mono text-slate-500">
                            {formatTimestampIST(s.created_at)}
                          </td>
                        </tr>
                      ))
                    ) : (
                      <tr>
                        <td colSpan={7} className="px-5 py-8 text-center text-slate-400">
                          {loading
                            ? 'Loading active sessions...'
                            : searchQuery.trim()
                            ? `No sessions matched "${searchQuery.trim()}". Try clearing or adjusting your search.`
                            : 'No active sessions detected.'}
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
