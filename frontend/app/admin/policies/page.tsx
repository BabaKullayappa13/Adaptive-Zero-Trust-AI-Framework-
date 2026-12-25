'use client'

import { useEffect, useState, useCallback } from 'react'
import { Edit3, LockKeyhole, Plus, RefreshCw, Settings2, ShieldAlert, Trash2 } from 'lucide-react'
import AdminHeader from '@/components/admin/admin-header'
import AdminSessionGuard from '@/components/admin-session-guard'
import AdminSidebar from '@/components/admin/admin-sidebar'
import { apiClient, getApiErrorMessage } from '@/lib/api'

interface PolicyFormState {
  name: string
  description: string
  policy_type: string
  priority: number
  enabled: boolean
  min_trust_score: string
  max_risk_score: string
}

const DEFAULT_FORM: PolicyFormState = {
  name: '',
  description: '',
  policy_type: 'adaptive_mfa',
  priority: 10,
  enabled: true,
  min_trust_score: '70',
  max_risk_score: '60',
}

export default function AdminPoliciesPage() {
  const [policies, setPolicies] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [editingPolicy, setEditingPolicy] = useState<any | null>(null)
  const [deletingPolicy, setDeletingPolicy] = useState<any | null>(null)
  const [formState, setFormState] = useState<PolicyFormState>(DEFAULT_FORM)
  const [submitting, setSubmitting] = useState(false)
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(null)

  const fetchPolicies = useCallback(async () => {
    setLoading(true)
    setFeedback((prev) => (prev?.type === 'error' ? null : prev))
    try {
      const res = await apiClient.getActivePolicies(true)
      const data = res?.data
      const list = Array.isArray(data)
        ? data
        : Array.isArray(data?.policies)
        ? data.policies
        : []
      setPolicies(list)
    } catch (err) {
      console.warn('Failed to load policies:', err)
      setPolicies([])
      setFeedback({ type: 'error', text: getApiErrorMessage(err, 'Unable to load Zero Trust policies.') })
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void fetchPolicies()
  }, [fetchPolicies])

  const openCreateModal = () => {
    setFormState(DEFAULT_FORM)
    setShowCreateModal(true)
  }

  const openEditModal = (policy: any) => {
    setFormState({
      name: String(policy.name || ''),
      description: String(policy.description || ''),
      policy_type: String(policy.policy_type || 'adaptive_mfa'),
      priority: Number(policy.priority ?? 10),
      enabled: Boolean(policy.enabled ?? true),
      min_trust_score: policy.min_trust_score != null ? String(policy.min_trust_score) : '',
      max_risk_score: policy.max_risk_score != null ? String(policy.max_risk_score) : '',
    })
    setEditingPolicy(policy)
  }

  const validatePolicyForm = (): string | null => {
    if (formState.name.trim().length < 2) {
      return 'Policy name must be at least 2 characters.'
    }
    if (!Number.isFinite(formState.priority) || formState.priority < 1 || formState.priority > 100) {
      return 'Priority must be between 1 and 100.'
    }
    if (formState.min_trust_score.trim()) {
      const t = Number(formState.min_trust_score)
      if (!Number.isFinite(t) || t < 0 || t > 100) return 'Minimum trust score must be between 0 and 100.'
    }
    if (formState.max_risk_score.trim()) {
      const r = Number(formState.max_risk_score)
      if (!Number.isFinite(r) || r < 0 || r > 100) return 'Maximum risk score must be between 0 and 100.'
    }
    return null
  }

  const handleCreatePolicy = async (e: React.FormEvent) => {
    e.preventDefault()
    if (submitting) return
    const validationErr = validatePolicyForm()
    if (validationErr) {
      setFeedback({ type: 'error', text: validationErr })
      return
    }

    setSubmitting(true)
    setFeedback(null)
    try {
      await apiClient.createPolicy(
        formState.name.trim(),
        formState.description.trim(),
        formState.policy_type.trim() || 'adaptive_mfa',
        Number(formState.priority)
      )
      setShowCreateModal(false)
      setFormState(DEFAULT_FORM)
      setFeedback({ type: 'success', text: 'Zero Trust policy created successfully.' })
      await fetchPolicies()
    } catch (err) {
      console.error(err)
      setFeedback({ type: 'error', text: getApiErrorMessage(err, 'Failed to create Zero Trust policy.') })
    } finally {
      setSubmitting(false)
    }
  }

  const handleUpdatePolicy = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!editingPolicy || submitting) return
    const validationErr = validatePolicyForm()
    if (validationErr) {
      setFeedback({ type: 'error', text: validationErr })
      return
    }

    const pid = editingPolicy.policy_id ?? editingPolicy.id
    setSubmitting(true)
    setFeedback(null)
    try {
      await apiClient.updatePolicy(pid, {
        name: formState.name.trim(),
        description: formState.description.trim(),
        policy_type: formState.policy_type.trim() || 'adaptive_mfa',
        priority: Number(formState.priority),
        enabled: formState.enabled,
        min_trust_score: formState.min_trust_score.trim() ? Number(formState.min_trust_score) : undefined,
        max_risk_score: formState.max_risk_score.trim() ? Number(formState.max_risk_score) : undefined,
      })
      setEditingPolicy(null)
      setFeedback({ type: 'success', text: `Policy "${formState.name.trim()}" updated successfully.` })
      await fetchPolicies()
    } catch (err) {
      console.error(err)
      setFeedback({ type: 'error', text: getApiErrorMessage(err, 'Failed to update Zero Trust policy.') })
    } finally {
      setSubmitting(false)
    }
  }

  const handleConfirmDelete = async () => {
    if (!deletingPolicy || submitting) return
    const pid = deletingPolicy.policy_id ?? deletingPolicy.id
    const pname = deletingPolicy.name
    setSubmitting(true)
    setFeedback(null)
    try {
      await apiClient.deletePolicy(pid)
      setDeletingPolicy(null)
      setFeedback({ type: 'success', text: `Zero Trust policy "${pname}" deleted successfully.` })
      await fetchPolicies()
    } catch (err) {
      console.error(err)
      setFeedback({ type: 'error', text: getApiErrorMessage(err, 'Failed to delete Zero Trust policy.') })
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <>
      <AdminSessionGuard />
      <div className="flex flex-col lg:flex-row min-h-screen bg-slate-950 text-slate-100">
        <AdminSidebar />
        <main className="flex-1 px-4 py-6 sm:px-8 lg:px-12 overflow-y-auto">
          <div className="max-w-7xl mx-auto space-y-8">
            <AdminHeader
              title="Zero Trust Policy Management"
              eyebrow="Access Governance"
              description="Configure, edit, and retire adaptive authorization rules, Secret PIN challenge triggers, and session termination thresholds."
              icon={Settings2}
            >
              <button
                type="button"
                onClick={() => void fetchPolicies()}
                disabled={loading}
                className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-slate-900/60 px-3.5 py-2 text-xs font-semibold text-slate-300 hover:border-cyan-300/40 hover:text-cyan-200"
              >
                <RefreshCw className={`size-3.5 ${loading ? 'animate-spin' : ''}`} />
                Refresh
              </button>
              <button
                type="button"
                onClick={openCreateModal}
                className="btn btn-primary"
              >
                <Plus className="size-4" />
                Add Policy
              </button>
            </AdminHeader>

            {feedback && (
              <div
                role={feedback.type === 'error' ? 'alert' : 'status'}
                className={`rounded-xl border p-3.5 text-xs ${
                  feedback.type === 'success'
                    ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-200'
                    : 'border-rose-500/30 bg-rose-500/10 text-rose-200'
                }`}
              >
                {feedback.text}
              </div>
            )}

            <section className="space-y-4">
              {policies.map((p) => {
                const pid = p.policy_id ?? p.id
                return (
                  <article key={pid} className="soc-panel p-6">
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-white/10 pb-4">
                      <div>
                        <div className="flex flex-wrap items-center gap-3">
                          <LockKeyhole className="size-4 text-cyan-300" />
                          <h2 className="text-base font-semibold text-white">{p.name}</h2>
                          <span className="font-mono text-[11px] text-slate-500">ID #{pid}</span>
                        </div>
                        <p className="mt-1 text-xs text-slate-400">{p.description || 'No description configured.'}</p>
                        <div className="mt-2 flex flex-wrap items-center gap-3 text-[11px] font-mono text-slate-400">
                          <span>Type: {p.policy_type || 'adaptive_mfa'}</span>
                          {p.min_trust_score != null && <span>Min Trust: {p.min_trust_score}</span>}
                          {p.max_risk_score != null && <span>Max Risk: {p.max_risk_score}</span>}
                        </div>
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded-full border border-cyan-400/30 bg-cyan-400/10 px-2.5 py-0.5 text-xs font-semibold text-cyan-300">
                          Priority {p.priority}
                        </span>
                        <span
                          className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${
                            p.enabled
                              ? 'border-emerald-400/30 bg-emerald-400/10 text-emerald-300'
                              : 'border-slate-600 bg-slate-800 text-slate-400'
                          }`}
                        >
                          {p.enabled ? 'Active' : 'Disabled'}
                        </span>
                        <button
                          type="button"
                          aria-label={`Edit policy ${p.name}`}
                          onClick={() => openEditModal(p)}
                          className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-400/30 bg-cyan-400/10 px-3 py-1.5 text-xs font-semibold text-cyan-200 hover:bg-cyan-400/20 transition"
                        >
                          <Edit3 className="size-3.5" />
                          Edit
                        </button>
                        <button
                          type="button"
                          aria-label={`Delete policy ${p.name}`}
                          onClick={() => setDeletingPolicy(p)}
                          className="inline-flex items-center gap-1.5 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-1.5 text-xs font-semibold text-rose-300 hover:bg-rose-500/20 transition"
                        >
                          <Trash2 className="size-3.5" />
                          Delete
                        </button>
                      </div>
                    </div>

                    <div className="mt-4 space-y-2">
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Rules in Policy:</p>
                      {p.rules && p.rules.length > 0 ? (
                        p.rules.map((r: any) => (
                          <div key={r.rule_id} className="flex items-center justify-between rounded-lg border border-white/10 bg-white/[.02] p-3 text-xs">
                            <span className="font-semibold text-slate-200">{r.rule_name}</span>
                            <div className="flex items-center gap-2">
                              <span className="text-slate-400">Condition: {r.condition_type}</span>
                              <span className="rounded bg-cyan-400/10 px-2 py-0.5 font-mono text-[11px] font-bold text-cyan-300">
                                {String(r.action || 'ALLOW').toUpperCase()}
                              </span>
                            </div>
                          </div>
                        ))
                      ) : (
                        <p className="text-xs text-slate-500">Uses global adaptive risk and trust evaluation thresholds.</p>
                      )}
                    </div>
                  </article>
                )
              })}
            </section>

            {/* Create or Edit Policy Modal */}
            {(showCreateModal || editingPolicy) && (
              <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm">
                <div role="dialog" aria-modal="true" className="w-full max-w-md rounded-2xl border border-white/15 bg-slate-900 p-6 shadow-2xl">
                  <h3 className="text-lg font-semibold text-white mb-4">
                    {editingPolicy ? 'Edit Zero Trust Policy' : 'Create New Zero Trust Policy'}
                  </h3>
                  <form onSubmit={editingPolicy ? handleUpdatePolicy : handleCreatePolicy} className="space-y-4">
                    <div>
                      <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                        Policy Name
                      </label>
                      <input
                        type="text"
                        value={formState.name}
                        onChange={(e) => setFormState((prev) => ({ ...prev, name: e.target.value }))}
                        placeholder="e.g. Critical High-Security Cloud Vault Policy"
                        className="input"
                        required
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                        Description
                      </label>
                      <input
                        type="text"
                        value={formState.description}
                        onChange={(e) => setFormState((prev) => ({ ...prev, description: e.target.value }))}
                        placeholder="Policy enforcement parameters and risk thresholds"
                        className="input"
                      />
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                          Policy Type
                        </label>
                        <select
                          value={formState.policy_type}
                          onChange={(e) => setFormState((prev) => ({ ...prev, policy_type: e.target.value }))}
                          className="input"
                        >
                          <option value="adaptive_mfa">Adaptive MFA</option>
                          <option value="continuous_auth">Continuous Auth</option>
                          <option value="cloud_gateway">Cloud Gateway</option>
                          <option value="risk_threshold">Risk Threshold</option>
                        </select>
                      </div>
                      <div>
                        <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                          Priority (1–100)
                        </label>
                        <input
                          type="number"
                          value={formState.priority}
                          onChange={(e) => setFormState((prev) => ({ ...prev, priority: Number(e.target.value) }))}
                          className="input"
                          min={1}
                          max={100}
                        />
                      </div>
                    </div>

                    {editingPolicy && (
                      <>
                        <div className="grid grid-cols-2 gap-3">
                          <div>
                            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                              Min Trust Score
                            </label>
                            <input
                              type="number"
                              value={formState.min_trust_score}
                              onChange={(e) => setFormState((prev) => ({ ...prev, min_trust_score: e.target.value }))}
                              className="input"
                              min={0}
                              max={100}
                            />
                          </div>
                          <div>
                            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1">
                              Max Risk Score
                            </label>
                            <input
                              type="number"
                              value={formState.max_risk_score}
                              onChange={(e) => setFormState((prev) => ({ ...prev, max_risk_score: e.target.value }))}
                              className="input"
                              min={0}
                              max={100}
                            />
                          </div>
                        </div>
                        <label className="flex items-center gap-2.5 text-xs font-medium text-slate-200 pt-1">
                          <input
                            type="checkbox"
                            checked={formState.enabled}
                            onChange={(e) => setFormState((prev) => ({ ...prev, enabled: e.target.checked }))}
                            className="size-4 rounded border-white/20 bg-slate-800 accent-cyan-400"
                          />
                          Policy Enabled in Live Evaluation
                        </label>
                      </>
                    )}

                    <div className="flex items-center justify-end gap-3 pt-2">
                      <button
                        type="button"
                        onClick={() => {
                          setShowCreateModal(false)
                          setEditingPolicy(null)
                        }}
                        className="btn btn-secondary text-xs"
                      >
                        Cancel
                      </button>
                      <button
                        type="submit"
                        disabled={submitting}
                        className="btn btn-primary text-xs"
                      >
                        {submitting ? 'Saving...' : editingPolicy ? 'Update Policy' : 'Save Policy'}
                      </button>
                    </div>
                  </form>
                </div>
              </div>
            )}

            {/* Delete Policy Confirmation Dialog */}
            {deletingPolicy && (
              <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm">
                <div role="dialog" aria-modal="true" className="w-full max-w-md rounded-2xl border border-rose-500/30 bg-slate-900 p-6 shadow-2xl space-y-4">
                  <div className="flex items-center gap-3">
                    <div className="flex size-10 items-center justify-center rounded-xl bg-rose-500/15 text-rose-400">
                      <ShieldAlert className="size-5" />
                    </div>
                    <div>
                      <h3 className="text-base font-semibold text-white">Delete Zero Trust Policy</h3>
                      <p className="text-xs text-slate-400">Policy ID #{deletingPolicy.policy_id ?? deletingPolicy.id}</p>
                    </div>
                  </div>
                  <p className="text-xs text-slate-300 leading-relaxed">
                    Are you sure you want to delete <strong className="text-white">{deletingPolicy.name}</strong>? Associated policy rules will be removed and an administrative audit event will be recorded.
                  </p>
                  <div className="flex items-center justify-end gap-3 pt-2">
                    <button
                      type="button"
                      onClick={() => setDeletingPolicy(null)}
                      disabled={submitting}
                      className="btn btn-secondary text-xs"
                    >
                      Cancel
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleConfirmDelete()}
                      disabled={submitting}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-rose-500 px-4 py-2 text-xs font-bold text-white hover:bg-rose-400 transition disabled:opacity-50"
                    >
                      {submitting ? 'Deleting...' : 'Confirm Delete'}
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>
        </main>
      </div>
    </>
  )
}
