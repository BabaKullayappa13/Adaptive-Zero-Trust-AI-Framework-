'use client'

import { useEffect, useState, useCallback } from 'react'
import {
  Users,
  KeyRound,
  ShieldAlert,
  ShieldCheck,
  RefreshCw,
  Search,
  UserX,
  UserCheck,
  Ban,
  Clock,
  Trash2,
  AlertTriangle,
  X,
  CheckCircle2
} from 'lucide-react'
import AdminSessionGuard from '@/components/admin-session-guard'
import AdminSidebar from '@/components/admin/admin-sidebar'
import AdminHeader from '@/components/admin/admin-header'
import { apiClient, getApiErrorMessage } from '@/lib/api'
import { formatTimestampIST } from '@/lib/date-utils'

interface UserItem {
  id: string
  email: string
  name: string
  role: string
  is_active: boolean
  mfa_enabled: boolean
  pin_configured: boolean
  is_suspended: boolean
  suspended_until?: string | null
  suspension_reason?: string | null
  is_blocked: boolean
  block_reason?: string | null
  last_login?: string
  created_at: string
}

export default function AdminUsersPage() {
  const [users, setUsers] = useState<UserItem[]>([])
  const [loading, setLoading] = useState(false)
  const [search, setSearch] = useState('')
  const [actionMsg, setActionMsg] = useState<{ type: 'success' | 'error'; text: string } | null>(null)

  // Modals state
  const [suspendModalUser, setSuspendModalUser] = useState<UserItem | null>(null)
  const [suspendReason, setSuspendReason] = useState('')
  const [suspendHours, setSuspendHours] = useState(24)

  const [blockModalUser, setBlockModalUser] = useState<UserItem | null>(null)
  const [blockReason, setBlockReason] = useState('')
  const [deleteConfirmUser, setDeleteConfirmUser] = useState<UserItem | null>(null)
  const [deletingUserId, setDeletingUserId] = useState<string | null>(null)

  const fetchUsers = useCallback(async () => {
    setLoading(true)
    try {
      const res = await apiClient.getAdminUsers()
      setUsers(Array.isArray(res.data) ? res.data : [])
    } catch (err) {
      console.warn('Failed to load users:', err)
      showFeedback('error', getApiErrorMessage(err, 'Failed to retrieve registered users directory.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void fetchUsers()
  }, [fetchUsers])

  const showFeedback = (type: 'success' | 'error', text: string) => {
    setActionMsg({ type, text })
    setTimeout(() => setActionMsg(null), 5000)
  }

  // Suspend action
  const handleSuspend = async () => {
    if (!suspendModalUser) return
    if (!suspendReason.trim()) {
      showFeedback('error', 'A suspension reason is mandatory.')
      return
    }
    try {
      await apiClient.suspendAdminUser(suspendModalUser.id, {
        reason: suspendReason.trim(),
        duration_hours: suspendHours
      })
      showFeedback('success', `User ${suspendModalUser.email} has been suspended for ${suspendHours} hours.`)
      setSuspendModalUser(null)
      setSuspendReason('')
      void fetchUsers()
    } catch (err: any) {
      showFeedback('error', err?.response?.data?.detail || 'Failed to suspend user.')
    }
  }

  // Restore action
  const handleRestore = async (u: UserItem) => {
    if (!confirm(`Restore ${u.email} to active status?`)) return
    try {
      await apiClient.restoreAdminUser(u.id)
      showFeedback('success', `User ${u.email} has been restored.`)
      void fetchUsers()
    } catch (err: any) {
      showFeedback('error', err?.response?.data?.detail || 'Failed to restore user.')
    }
  }

  // Block action
  const handleBlock = async () => {
    if (!blockModalUser) return
    if (!blockReason.trim()) {
      showFeedback('error', 'A reason is required to block an account.')
      return
    }
    try {
      await apiClient.blockAdminUser(blockModalUser.id, {
        reason: blockReason.trim()
      })
      showFeedback('success', `User ${blockModalUser.email} has been blocked.`)
      setBlockModalUser(null)
      setBlockReason('')
      void fetchUsers()
    } catch (err: any) {
      showFeedback('error', err?.response?.data?.detail || 'Failed to block user.')
    }
  }

  // Unblock action
  const handleUnblock = async (u: UserItem) => {
    if (!confirm(`Unblock ${u.email}?`)) return
    try {
      await apiClient.unblockAdminUser(u.id)
      showFeedback('success', `User ${u.email} has been unblocked.`)
      void fetchUsers()
    } catch (err: any) {
      showFeedback('error', err?.response?.data?.detail || 'Failed to unblock user.')
    }
  }

  // Revoke sessions
  const handleRevokeSessions = async (u: UserItem) => {
    if (!confirm(`Revoke all active sessions for ${u.email}?`)) return
    try {
      await apiClient.revokeAdminUserSessions(u.id)
      showFeedback('success', `Active sessions for ${u.email} revoked.`)
    } catch (err: any) {
      showFeedback('error', 'Failed to revoke user sessions.')
    }
  }

  // Delete user
  const handleDelete = (u: UserItem) => {
    if (deletingUserId) return
    setDeleteConfirmUser(u)
  }

  const confirmDeleteUser = async () => {
    if (!deleteConfirmUser || deletingUserId) return
    const targetUser = deleteConfirmUser
    setDeletingUserId(targetUser.id)
    try {
      const res = await apiClient.deleteAdminUser(targetUser.id)
      if (res.status < 200 || res.status >= 300 || (res.data?.status && res.data.status !== 'SUCCESS')) {
        throw new Error(res.data?.detail || res.data?.message || 'Failed to delete user account.')
      }
      setDeleteConfirmUser(null)
      setUsers((prev) => prev.filter((item) => item.id !== targetUser.id))
      showFeedback('success', 'User account deleted successfully.')
      try {
        const refreshed = await apiClient.getAdminUsers()
        if (Array.isArray(refreshed.data)) {
          setUsers(refreshed.data)
        }
      } catch {
        // Directory state already reflects the deleted account; ignore background refresh hiccups
      }
    } catch (err: any) {
      showFeedback('error', getApiErrorMessage(err, 'Failed to delete user account.'))
    } finally {
      setDeletingUserId(null)
    }
  }

  const filteredUsers = users.filter((u) =>
    String(u.email || '').toLowerCase().includes(search.toLowerCase()) ||
    String(u.name || '').toLowerCase().includes(search.toLowerCase()) ||
    String(u.role || '').toLowerCase().includes(search.toLowerCase())
  )
  const [currentPage, setCurrentPage] = useState(1)
  const pageSize = 25
  const totalPages = Math.max(1, Math.ceil(filteredUsers.length / pageSize))
  const safePage = Math.min(currentPage, totalPages)
  const paginatedUsers = filteredUsers.slice((safePage - 1) * pageSize, safePage * pageSize)

  useEffect(() => {
    setCurrentPage(1)
  }, [search])

  return (
    <>
      <AdminSessionGuard />
      <div className="flex flex-col lg:flex-row min-h-screen bg-slate-950 text-slate-100">
        <AdminSidebar />
        <main className="flex-1 px-4 py-6 sm:px-8 lg:px-12 overflow-y-auto">
          <div className="max-w-7xl mx-auto space-y-8">
            <AdminHeader
              title="Users & Identity Governance"
              eyebrow="Identity Governance & Lifecycle Control"
              description="Manage registered operators, enforce suspension and block states, review MFA enrollments, and revoke sessions."
              icon={Users}
            >
              <button
                onClick={() => void fetchUsers()}
                disabled={loading}
                className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-slate-900/60 px-4 py-2 text-xs font-semibold text-slate-300 hover:border-cyan-400/40 hover:text-cyan-200 transition"
              >
                <RefreshCw className={`size-3.5 ${loading ? 'animate-spin' : ''}`} />
                Refresh Directory
              </button>
            </AdminHeader>

            {actionMsg && (
              <div
                className={`p-4 rounded-xl text-xs flex items-center gap-2 border ${
                  actionMsg.type === 'success'
                    ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
                    : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
                }`}
              >
                {actionMsg.type === 'success' ? <CheckCircle2 className="size-4" /> : <AlertTriangle className="size-4" />}
                {actionMsg.text}
              </div>
            )}

            {/* Users Directory Table */}
            <section className="soc-panel overflow-hidden">
              <div className="p-5 border-b border-white/10 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                  <h2 className="text-base font-semibold text-white">Registered Accounts</h2>
                  <p className="text-xs text-slate-400 mt-1">
                    {users.length} enrolled accounts in authoritative database
                  </p>
                </div>
                <div className="relative max-w-xs w-full">
                  <Search className="size-4 text-slate-500 absolute left-3 top-2.5" />
                  <input
                    type="text"
                    placeholder="Search by email, name, role..."
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    className="w-full bg-slate-900 border border-white/10 rounded-xl pl-9 pr-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-cyan-400"
                  />
                </div>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full min-w-[900px] text-left text-xs">
                  <thead className="border-b border-white/10 bg-white/[.02] uppercase tracking-wider text-slate-400">
                    <tr>
                      <th className="px-5 py-3.5 font-semibold">Identity</th>
                      <th className="px-5 py-3.5 font-semibold">Role</th>
                      <th className="px-5 py-3.5 font-semibold">Account State</th>
                      <th className="px-5 py-3.5 font-semibold">MFA Enrolled</th>
                      <th className="px-5 py-3.5 font-semibold">Last Login</th>
                      <th className="px-5 py-3.5 font-semibold text-right">Lifecycle Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/[.06]">
                    {paginatedUsers.length > 0 ? (
                      paginatedUsers.map((u) => (
                        <tr key={u.id} className="hover:bg-white/[.02]">
                          <td className="px-5 py-3.5">
                            <p className="font-semibold text-slate-200">{u.name || 'Operator'}</p>
                            <p className="font-mono text-cyan-300 text-[11px]">{u.email}</p>
                          </td>
                          <td className="px-5 py-3.5 font-mono">
                            <span className={`px-2 py-0.5 rounded text-[10px] font-semibold uppercase ${
                              u.role === 'admin' ? 'bg-violet-500/20 text-violet-300 border border-violet-500/30' : 'bg-slate-800 text-slate-300'
                            }`}>
                              {u.role}
                            </span>
                          </td>
                          <td className="px-5 py-3.5">
                            {u.is_blocked ? (
                              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-rose-500/15 border border-rose-500/30 text-rose-300 font-semibold text-[11px]">
                                <Ban className="size-3" /> Blocked
                              </span>
                            ) : u.is_suspended ? (
                              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-amber-500/15 border border-amber-500/30 text-amber-300 font-semibold text-[11px]">
                                <Clock className="size-3" /> Suspended
                              </span>
                            ) : (
                              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 font-semibold text-[11px]">
                                <ShieldCheck className="size-3" /> Active
                              </span>
                            )}
                            {u.suspension_reason && (
                              <p className="text-[10px] text-amber-400/80 mt-1 truncate max-w-xs">
                                {u.suspension_reason}
                              </p>
                            )}
                            {u.block_reason && (
                              <p className="text-[10px] text-rose-400/80 mt-1 truncate max-w-xs">
                                {u.block_reason}
                              </p>
                            )}
                          </td>
                          <td className="px-5 py-3.5">
                            <div className="flex flex-wrap gap-1">
                              {u.pin_configured && (
                                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-300 text-[10px]">
                                  <KeyRound className="size-2.5" /> PIN
                                </span>
                              )}
                              {u.mfa_enabled && (
                                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-purple-500/10 text-purple-300 text-[10px]">
                                  TOTP MFA
                                </span>
                              )}
                              {!u.pin_configured && !u.mfa_enabled && (
                                <span className="text-[10px] text-slate-500">None</span>
                              )}
                            </div>
                          </td>
                          <td className="px-5 py-3.5 font-mono text-slate-400">
                            {u.last_login && u.last_login !== 'Never'
                              ? formatTimestampIST(u.last_login)
                              : 'Never'}
                          </td>
                          <td className="px-5 py-3.5 text-right">
                            <div className="inline-flex items-center gap-1.5">
                              {/* Suspend / Restore */}
                              {u.is_suspended ? (
                                <button
                                  onClick={() => void handleRestore(u)}
                                  className="px-2 py-1 rounded-lg border border-emerald-500/30 text-emerald-300 hover:bg-emerald-500/10 text-[11px] transition"
                                >
                                  Restore
                                </button>
                              ) : (
                                <button
                                  onClick={() => setSuspendModalUser(u)}
                                  className="px-2 py-1 rounded-lg border border-amber-500/30 text-amber-300 hover:bg-amber-500/10 text-[11px] transition"
                                >
                                  Suspend
                                </button>
                              )}

                              {/* Block / Unblock */}
                              {u.is_blocked ? (
                                <button
                                  onClick={() => void handleUnblock(u)}
                                  className="px-2 py-1 rounded-lg border border-cyan-500/30 text-cyan-300 hover:bg-cyan-500/10 text-[11px] transition"
                                >
                                  Unblock
                                </button>
                              ) : (
                                <button
                                  onClick={() => setBlockModalUser(u)}
                                  className="px-2 py-1 rounded-lg border border-rose-500/30 text-rose-300 hover:bg-rose-500/10 text-[11px] transition"
                                >
                                  Block
                                </button>
                              )}

                              {/* Revoke Sessions */}
                              <button
                                onClick={() => void handleRevokeSessions(u)}
                                title="Revoke all active sessions"
                                className="p-1 rounded-lg border border-white/10 text-slate-400 hover:text-white hover:bg-white/[0.04] transition"
                              >
                                <UserX className="size-3.5" />
                              </button>

                              {/* Delete */}
                              <button
                                type="button"
                                onClick={() => handleDelete(u)}
                                disabled={deletingUserId === u.id}
                                title="Delete user"
                                aria-label={`Delete user ${u.email}`}
                                className="p-1 rounded-lg border border-rose-500/20 text-rose-400 hover:bg-rose-500/10 disabled:opacity-50 disabled:cursor-not-allowed transition"
                              >
                                <Trash2 className="size-3.5" />
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))
                    ) : (
                      <tr>
                        <td colSpan={6} className="px-5 py-8 text-center text-slate-500">
                          {loading ? 'Loading user directory...' : 'No accounts matching search criteria.'}
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
              {filteredUsers.length > pageSize && (
                <div className="flex flex-wrap items-center justify-between gap-3 border-t border-white/10 bg-slate-900/40 px-5 py-3 text-xs text-slate-400">
                  <span>
                    Showing {(safePage - 1) * pageSize + 1}–{Math.min(safePage * pageSize, filteredUsers.length)} of {filteredUsers.length} accounts
                  </span>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                      disabled={safePage <= 1}
                      className="rounded-lg border border-white/10 bg-slate-900 px-3 py-1 font-semibold text-slate-300 hover:border-cyan-400/40 hover:text-cyan-200 disabled:opacity-40 disabled:cursor-not-allowed"
                    >
                      Previous
                    </button>
                    <span className="font-mono text-slate-300">
                      Page {safePage} / {totalPages}
                    </span>
                    <button
                      type="button"
                      onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                      disabled={safePage >= totalPages}
                      className="rounded-lg border border-white/10 bg-slate-900 px-3 py-1 font-semibold text-slate-300 hover:border-cyan-400/40 hover:text-cyan-200 disabled:opacity-40 disabled:cursor-not-allowed"
                    >
                      Next
                    </button>
                  </div>
                </div>
              )}
            </section>
          </div>
        </main>
      </div>

      {/* Delete Confirmation Modal */}
      {deleteConfirmUser && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="delete-user-dialog-title"
          className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4"
        >
          <div className="bg-slate-900 border border-rose-500/30 rounded-2xl p-6 max-w-md w-full space-y-4 shadow-2xl">
            <div className="flex justify-between items-center">
              <h3 id="delete-user-dialog-title" className="text-base font-semibold text-white flex items-center gap-2">
                <Trash2 className="size-5 text-rose-400" />
                Delete User Account
              </h3>
              <button
                type="button"
                onClick={() => !deletingUserId && setDeleteConfirmUser(null)}
                disabled={Boolean(deletingUserId)}
                aria-label="Close delete confirmation"
                className="text-slate-400 hover:text-white disabled:opacity-50"
              >
                <X className="size-5" />
              </button>
            </div>
            <p className="text-xs leading-5 text-slate-300">
              Are you sure you want to permanently delete{' '}
              <span className="font-mono font-semibold text-cyan-300">{deleteConfirmUser.email}</span>?
              This action cannot be undone. Existing security audit records will be preserved for compliance.
            </p>
            <div className="flex items-center justify-end gap-2.5 pt-2">
              <button
                type="button"
                onClick={() => setDeleteConfirmUser(null)}
                disabled={Boolean(deletingUserId)}
                className="px-4 py-2 rounded-xl border border-white/10 bg-slate-800 text-xs font-semibold text-slate-300 hover:bg-slate-700 disabled:opacity-50"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => void confirmDeleteUser()}
                disabled={Boolean(deletingUserId)}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-rose-500 text-xs font-semibold text-white hover:bg-rose-400 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {deletingUserId === deleteConfirmUser.id ? (
                  <>
                    <RefreshCw className="size-3.5 animate-spin" />
                    Deleting...
                  </>
                ) : (
                  'Confirm Delete'
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Suspend User Modal */}
      {suspendModalUser && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-white/10 rounded-2xl p-6 max-w-md w-full space-y-4">
            <div className="flex justify-between items-center">
              <h3 className="text-base font-semibold text-white flex items-center gap-2">
                <Clock className="size-5 text-amber-400" />
                Suspend Account: {suspendModalUser.email}
              </h3>
              <button
                onClick={() => setSuspendModalUser(null)}
                className="text-slate-400 hover:text-white"
              >
                <X className="size-5" />
              </button>
            </div>

            <p className="text-xs text-slate-400 leading-relaxed">
              Suspended accounts cannot log in and will have all currently active sessions immediately terminated.
            </p>

            <div className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">
                  Suspension Duration (Hours)
                </label>
                <input
                  type="number"
                  min="1"
                  max="720"
                  value={suspendHours}
                  onChange={(e) => setSuspendHours(Number(e.target.value) || 24)}
                  className="w-full bg-slate-950 border border-white/10 rounded-xl px-3 py-2 text-xs text-white"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">
                  Mandatory Reason
                </label>
                <textarea
                  rows={3}
                  value={suspendReason}
                  onChange={(e) => setSuspendReason(e.target.value)}
                  placeholder="e.g. Unusual behavioral anomaly detected, awaiting security review..."
                  className="w-full bg-slate-950 border border-white/10 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-amber-400"
                />
              </div>
            </div>

            <div className="flex justify-end gap-3 pt-2">
              <button
                onClick={() => setSuspendModalUser(null)}
                className="px-4 py-2 text-xs font-semibold rounded-xl border border-white/10 text-slate-400 hover:text-white"
              >
                Cancel
              </button>
              <button
                onClick={() => void handleSuspend()}
                className="px-4 py-2 text-xs font-bold rounded-xl bg-amber-500 text-slate-950 hover:bg-amber-400 transition"
              >
                Confirm Suspension
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Block User Modal */}
      {blockModalUser && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-white/10 rounded-2xl p-6 max-w-md w-full space-y-4">
            <div className="flex justify-between items-center">
              <h3 className="text-base font-semibold text-white flex items-center gap-2">
                <Ban className="size-5 text-rose-400" />
                Block Account: {blockModalUser.email}
              </h3>
              <button
                onClick={() => setBlockModalUser(null)}
                className="text-slate-400 hover:text-white"
              >
                <X className="size-5" />
              </button>
            </div>

            <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-300 text-xs">
              Blocking is an indefinite administrative restriction. The account will not be allowed to log in until an administrator manually unblocks it.
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">
                Mandatory Reason
              </label>
              <textarea
                rows={3}
                value={blockReason}
                onChange={(e) => setBlockReason(e.target.value)}
                placeholder="e.g. Critical policy violation or compromised credentials..."
                className="w-full bg-slate-950 border border-white/10 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-600 focus:outline-none focus:border-rose-400"
              />
            </div>

            <div className="flex justify-end gap-3 pt-2">
              <button
                onClick={() => setBlockModalUser(null)}
                className="px-4 py-2 text-xs font-semibold rounded-xl border border-white/10 text-slate-400 hover:text-white"
              >
                Cancel
              </button>
              <button
                onClick={() => void handleBlock()}
                className="px-4 py-2 text-xs font-bold rounded-xl bg-rose-500 text-white hover:bg-rose-400 transition"
              >
                Confirm Block
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  )
}
