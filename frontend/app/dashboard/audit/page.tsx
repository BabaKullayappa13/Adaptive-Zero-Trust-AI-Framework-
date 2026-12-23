'use client'

import React, { useEffect, useState, useCallback, useMemo } from 'react'
import Link from 'next/link'
import {
  Activity, AlertTriangle, ArrowLeft, CheckCircle2,
  ClipboardList, RefreshCw, ShieldAlert, ShieldCheck
} from 'lucide-react'
import Navbar from '@/components/navbar'
import { useAuthStore } from '@/lib/auth-store'
import { apiClient, getApiErrorMessage } from '@/lib/api'
import { formatTimestampIST } from '@/lib/date-utils'

const ACTIVITY_LABELS: Record<string, { label: string; category: string }> = {
  USER_REGISTERED: { label: 'Account Registration', category: 'Registration' },
  EMAIL_VERIFIED: { label: 'Email Verification', category: 'Registration' },
  EMAIL_VERIFIED_CODE: { label: 'Email Verification Code Confirmed', category: 'Registration' },
  LOGIN_SUCCESS: { label: 'User Login', category: 'Authentication' },
  LOGIN_SUCCESS_MFA_COMPLETED: { label: 'MFA-Verified Login', category: 'MFA Verification' },
  LOGIN_FAILED: { label: 'Failed Login Attempt', category: 'Security Alert' },
  LOGIN_DENIED_BY_POLICY: { label: 'Login Restricted by Policy', category: 'Security Alert' },
  LOGOUT: { label: 'User Logout', category: 'Session Termination' },
  USER_LOGOUT: { label: 'User Logout', category: 'Session Termination' },
  PASSWORD_RESET_SUCCESS: { label: 'Password Reset Completed', category: 'Account Recovery' },
  PASSWORD_CHANGED: { label: 'Password Changed', category: 'Password Changes' },
  SECURE_PIN_CONFIGURED: { label: 'Secure PIN Setup', category: 'PIN Setup & Verification' },
  PIN_SETUP_TOKEN_ISSUED: { label: 'PIN Setup Token Issued', category: 'PIN Setup & Verification' },
  PIN_SETUP_TOKEN_DENIED: { label: 'PIN Setup Token Denied', category: 'Security Alert' },
  PIN_VERIFIED: { label: 'Secure PIN Verified', category: 'PIN Setup & Verification' },
  PIN_VERIFICATION_FAILED: { label: 'Secure PIN Verification Failed', category: 'Security Alert' },
  PIN_CHANGED_BY_USER: { label: 'Secure PIN Updated', category: 'PIN Setup & Verification' },
  PIN_RESET_SUCCESS: { label: 'Secure PIN Recovered', category: 'Account Recovery' },
  MFA_VERIFIED: { label: 'MFA Factor Verified', category: 'MFA Verification' },
  MFA_STEP_UP_VERIFIED: { label: 'Step-Up MFA Verified', category: 'MFA Verification' },
  SESSION_CREATED: { label: 'Session Created', category: 'Session Lifecycle' },
  SESSION_REVOKED: { label: 'Session Terminated', category: 'Session Termination' },
  SESSION_LOCKED_INACTIVITY: { label: 'Session Locked (Inactivity)', category: 'Security Alert' },
  DEVICE_REGISTERED: { label: 'Device Registered', category: 'Device Registration' },
  PROFILE_UPDATED: { label: 'Security Profile Updated', category: 'Account Activity' },
}

function formatActivityInfo(actionRaw: string) {
  const key = String(actionRaw || 'ACCOUNT_ACTIVITY').toUpperCase()
  if (ACTIVITY_LABELS[key]) return ACTIVITY_LABELS[key]
  return {
    label: key.replace(/_/g, ' ').toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase()),
    category: key.includes('ALERT') || key.includes('FAIL') || key.includes('DENY') ? 'Security Alert' : 'Account Activity',
  }
}

export default function UserAuditActivitiesPage() {
  const { user, logout, loadUser } = useAuthStore()
  const [timeRange, setTimeRange] = useState<string>('1d')
  const [statusFilter, setStatusFilter] = useState<string>('ALL')
  const [activities, setActivities] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)
  const [expandedId, setExpandedId] = useState<string | null>(null)

  useEffect(() => {
    void loadUser()
  }, [loadUser])

  const fetchActivities = useCallback(async () => {
    setLoading(true)
    setErrorMsg(null)
    try {
      const res = await apiClient.getAuditLogs(undefined, 100, timeRange, 'desc', 'user')
      setActivities(Array.isArray(res.data) ? res.data : [])
    } catch (err) {
      setErrorMsg(getApiErrorMessage(err, 'Unable to load your audit activities right now.'))
    } finally {
      setLoading(false)
    }
  }, [timeRange])

  useEffect(() => {
    void fetchActivities()
  }, [fetchActivities])

  const filteredActivities = useMemo(() => {
    if (statusFilter === 'ALL') return activities
    return activities.filter((item) => String(item.status || '').toUpperCase() === statusFilter)
  }, [activities, statusFilter])

  const summaryStats = useMemo(() => {
    const total = activities.length
    const successes = activities.filter((a) => String(a.status || '').toUpperCase() === 'SUCCESS').length
    const alerts = activities.filter((a) => {
      const s = String(a.status || '').toUpperCase()
      return s === 'FAILURE' || s === 'DENIED' || s === 'WARNING' || s === 'LOCKED'
    }).length
    const latestTs = activities[0]?.recorded_at || activities[0]?.created_at || activities[0]?.timestamp || null
    return { total, successes, alerts, latestTs }
  }, [activities])

  return (
    <div className="soc-shell text-slate-100">
      <Navbar user={user} onLogout={logout} />

      <main className="mx-auto flex max-w-[1480px] flex-col gap-6 px-4 py-6 pb-24 sm:px-6 lg:ml-72 lg:px-12 lg:py-10">
        <header className="mb-2 flex flex-col gap-4 border-b border-white/10 pb-6 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <Link
              href="/dashboard"
              className="mb-3 inline-flex items-center gap-2 text-xs font-semibold text-slate-400 hover:text-cyan-300"
            >
              <ArrowLeft className="size-3.5" /> Back to Dashboard
            </Link>
            <div className="flex flex-wrap items-center gap-2 mb-1.5">
              <span className="rounded-full border border-cyan-400/30 bg-cyan-400/10 px-2.5 py-0.5 text-[11px] font-mono font-semibold text-cyan-300">
                User Activity Ledger
              </span>
              <span className="rounded-full border border-emerald-400/30 bg-emerald-400/10 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-300">
                Account Isolated
              </span>
            </div>
            <h1 className="text-3xl font-semibold tracking-tight text-white">User Audit Activities</h1>
            <p className="mt-2 max-w-2xl text-sm text-slate-400">
              Chronological record of your authenticated account activities: login and logout, registration, password changes, PIN setup and verification, MFA verification, sessions, device registrations, security alerts, and account recovery.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <div className="flex flex-wrap items-center gap-1 rounded-xl border border-slate-800 bg-slate-950/70 p-1">
              {[
                { id: '1h', label: '1 Hour' },
                { id: '1d', label: '1 Day' },
                { id: '7d', label: '7 Days' },
                { id: '30d', label: '30 Days' },
                { id: 'all', label: 'All Time' },
              ].map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setTimeRange(t.id)}
                  className={`rounded-lg px-2.5 py-1.5 text-xs font-semibold transition-all ${
                    timeRange === t.id
                      ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 shadow-sm'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>

            <button
              type="button"
              onClick={() => void fetchActivities()}
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-slate-900/60 px-3.5 py-2 text-xs font-semibold text-slate-300 hover:border-cyan-300/40 hover:text-cyan-200 disabled:opacity-60"
            >
              <RefreshCw className={`size-3.5 ${loading ? 'animate-spin' : ''}`} />
              Refresh
            </button>
          </div>
        </header>

        {/* Summary Cards */}
        <section className="grid grid-cols-2 gap-4 sm:grid-cols-4">
          <div className="soc-panel p-4">
            <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">Recorded Activities</span>
            <p className="mt-1 font-mono text-2xl font-bold text-white">{summaryStats.total}</p>
            <p className="text-[10px] text-slate-400">Your authenticated events</p>
          </div>

          <div className="soc-panel p-4">
            <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">Completed Actions</span>
            <p className="mt-1 font-mono text-2xl font-bold text-emerald-300">{summaryStats.successes}</p>
            <p className="text-[10px] text-emerald-400/80">Verified successes</p>
          </div>

          <div className="soc-panel p-4">
            <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">Security Alerts</span>
            <p className={`mt-1 font-mono text-2xl font-bold ${summaryStats.alerts > 0 ? 'text-rose-400' : 'text-slate-300'}`}>
              {summaryStats.alerts}
            </p>
            <p className="text-[10px] text-slate-400">Failures &amp; alerts</p>
          </div>

          <div className="soc-panel p-4">
            <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">Latest Activity</span>
            <p className="mt-1 font-mono text-xs font-semibold text-cyan-300 leading-5">
              {summaryStats.latestTs ? formatTimestampIST(summaryStats.latestTs) : 'No events yet'}
            </p>
          </div>
        </section>

        {/* Status Filter Pills */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-xs text-slate-400 font-semibold mr-1">Filter Status:</span>
            {['ALL', 'SUCCESS', 'FAILURE', 'WARNING'].map((status) => (
              <button
                key={status}
                type="button"
                onClick={() => setStatusFilter(status)}
                className={`rounded-lg px-3 py-1 text-xs font-semibold transition-all ${
                  statusFilter === status
                    ? status === 'SUCCESS'
                      ? 'border border-emerald-400/50 bg-emerald-400/20 text-emerald-300'
                      : status === 'FAILURE'
                      ? 'border border-rose-400/50 bg-rose-400/20 text-rose-300'
                      : status === 'WARNING'
                      ? 'border border-amber-400/50 bg-amber-400/20 text-amber-300'
                      : 'border border-white/30 bg-white/10 text-white'
                    : 'border border-white/5 bg-slate-900 text-slate-400 hover:text-slate-200'
                }`}
              >
                {status}
              </button>
            ))}
          </div>
          <span className="text-xs text-slate-500 font-mono">
            Showing {filteredActivities.length} user audit {filteredActivities.length === 1 ? 'activity' : 'activities'}
          </span>
        </div>

        {errorMsg && (
          <div role="alert" className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-xs text-rose-300 flex items-center gap-2">
            <ShieldAlert className="size-4 shrink-0 text-rose-400" />
            <span>{errorMsg}</span>
          </div>
        )}

        {!errorMsg && filteredActivities.length === 0 && !loading && (
          <div className="rounded-2xl border border-white/10 bg-slate-900/60 p-6 text-center space-y-2">
            <ClipboardList className="size-8 mx-auto text-cyan-400" />
            <h3 className="text-sm font-bold text-slate-200">No user audit activities found for this period.</h3>
            <p className="text-xs text-slate-400 max-w-md mx-auto">
              Sign-ins, logouts, PIN updates, MFA verifications, device registrations, and recovery events on your account appear here once recorded.
            </p>
          </div>
        )}

        {/* User Audit Activities Table */}
        <section className="soc-panel overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[850px] text-left text-xs">
              <thead className="border-b border-white/10 bg-white/[.02] uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="px-5 py-3.5 font-semibold">Recorded At</th>
                  <th className="px-5 py-3.5 font-semibold">Activity</th>
                  <th className="px-5 py-3.5 font-semibold">Category</th>
                  <th className="px-5 py-3.5 font-semibold">Status</th>
                  <th className="px-5 py-3.5 font-semibold">Risk / Trust</th>
                  <th className="px-5 py-3.5 font-semibold">Source IP</th>
                  <th className="px-5 py-3.5 font-semibold">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[.06]">
                {filteredActivities.length > 0 ? (
                  filteredActivities.map((item: any) => {
                    const isExpanded = expandedId === item.id
                    const statusStr = String(item.status || 'SUCCESS').toUpperCase()
                    const info = formatActivityInfo(item.action_type || item.action)
                    const hasDetails =
                      item.details &&
                      ((typeof item.details === 'object' && Object.keys(item.details).length > 0) ||
                        (typeof item.details === 'string' && item.details.trim() !== '' && item.details.trim() !== '{}'))

                    return (
                      <React.Fragment key={item.id}>
                        <tr className="hover:bg-white/[.02] transition-colors">
                          <td className="px-5 py-3.5 font-mono text-slate-300 whitespace-nowrap">
                            {formatTimestampIST(item.recorded_at || item.created_at || item.timestamp)}
                          </td>
                          <td className="px-5 py-3.5 font-semibold text-slate-100">
                            <div>{info.label}</div>
                            <span className="font-mono text-[10px] text-slate-500">{item.action_type || item.action}</span>
                          </td>
                          <td className="px-5 py-3.5 text-slate-300">{info.category}</td>
                          <td className="px-5 py-3.5 whitespace-nowrap">
                            <span
                              className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                                statusStr === 'SUCCESS'
                                  ? 'border border-emerald-400/30 bg-emerald-400/10 text-emerald-300'
                                  : statusStr === 'WARNING'
                                  ? 'border border-amber-400/30 bg-amber-400/10 text-amber-300'
                                  : 'border border-rose-400/30 bg-rose-400/10 text-rose-300'
                              }`}
                            >
                              {statusStr === 'SUCCESS' ? <CheckCircle2 className="size-3" /> : <AlertTriangle className="size-3" />}
                              {statusStr}
                            </span>
                          </td>
                          <td className="px-5 py-3.5 font-mono text-slate-300">
                            <span>{item.risk_level || 'LOW'}</span>
                            <span className="text-slate-500"> &middot; </span>
                            <span className="text-cyan-300">{item.trust_level || 'TRUSTED'}</span>
                          </td>
                          <td className="px-5 py-3.5 font-mono text-slate-400">
                            {item.ip_address || 'Unavailable'}
                          </td>
                          <td className="px-5 py-3.5">
                            {hasDetails ? (
                              <button
                                type="button"
                                onClick={() => setExpandedId(isExpanded ? null : item.id)}
                                className="rounded px-2 py-1 text-[11px] font-semibold text-cyan-300 hover:bg-cyan-400/10 transition"
                              >
                                {isExpanded ? 'Hide' : 'View'}
                              </button>
                            ) : (
                              <span className="text-slate-500">None</span>
                            )}
                          </td>
                        </tr>
                        {isExpanded && hasDetails && (
                          <tr className="bg-slate-950/60">
                            <td colSpan={7} className="px-5 py-4">
                              <div className="rounded-xl border border-white/10 bg-slate-900/80 p-4 font-mono text-[11px] text-slate-300 space-y-2">
                                <p className="text-xs font-bold uppercase tracking-wider text-cyan-200 flex items-center gap-1.5">
                                  <Activity className="size-3.5" /> Stored Activity Record Details
                                </p>
                                <pre className="overflow-x-auto whitespace-pre-wrap">
                                  {typeof item.details === 'string'
                                    ? item.details
                                    : JSON.stringify(item.details, null, 2)}
                                </pre>
                              </div>
                            </td>
                          </tr>
                        )}
                      </React.Fragment>
                    )
                  })
                ) : (
                  <tr>
                    <td colSpan={7} className="px-5 py-12 text-center text-slate-500">
                      {loading ? 'Loading user audit activities...' : 'No matching audit activities.'}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>
      </main>
    </div>
  )
}
