'use client'

import { useEffect, useState, useCallback } from 'react'
import Link from 'next/link'
import { ArrowLeft, Cpu, Database, Network, Play, RefreshCw, Server, ShieldCheck } from 'lucide-react'
import AdminHeader from '@/components/admin/admin-header'
import AdminSessionGuard from '@/components/admin-session-guard'
import { apiClient, getApiErrorMessage } from '@/lib/api'
import { formatTimestampIST } from '@/lib/date-utils'

export default function AdminFederatedLearningPage() {
  const [history, setHistory] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [training, setTraining] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)

  const fetchData = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await apiClient.getFederatedHistory(15)
      setHistory(Array.isArray(res.data) ? res.data : [])
    } catch (err) {
      console.warn('Failed to load FL history:', err)
      setError(getApiErrorMessage(err, 'Failed to load federated learning rounds.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void fetchData()
  }, [fetchData])

  const handleRunRound = async () => {
    if (training) return
    setTraining(true)
    setError(null)
    setSuccess(null)
    try {
      const res = await apiClient.triggerFederatedRound()
      if (res.data?.status === 'insufficient_training_data') {
        setError(res.data?.message || 'Insufficient federated training partitions available.')
      } else {
        setSuccess(`Simulation round ${res.data?.round_number ? `#${res.data.round_number} ` : ''}completed.`)
      }
      await fetchData()
    } catch (err) {
      console.error(err)
      setError(getApiErrorMessage(err, 'Failed to trigger federated simulation round.'))
    } finally {
      setTraining(false)
    }
  }

  return (
    <>
      <AdminSessionGuard />
      <main className="soc-shell min-h-screen px-4 py-6 text-slate-100 sm:px-8 lg:px-16 lg:py-12">
        <div className="mx-auto max-w-7xl">
          <Link href="/admin" className="mb-6 inline-flex items-center gap-2 text-xs font-semibold text-slate-400 hover:text-cyan-300">
            <ArrowLeft className="size-3.5" /> Back to Admin Console
          </Link>

          <div className="mb-8">
            <AdminHeader
              title="Federated Learning Privacy-Preserving Model Improvement"
              eyebrow="Decentralized Machine Learning Simulation"
              description="Manage and trigger FedAvg simulation rounds across Private Cloud (DC-West), Public Cloud (AWS-East), and Edge Gateway clients."
              icon={Network}
            >
              <button
                onClick={() => void fetchData()}
                disabled={loading}
                className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-slate-900/60 px-3.5 py-2 text-xs font-semibold text-slate-300 hover:border-cyan-300/40 hover:text-cyan-200"
              >
                <RefreshCw className={`size-3.5 ${loading ? 'animate-spin' : ''}`} />
                Refresh
              </button>
              <button
                onClick={handleRunRound}
                disabled={training}
                className="btn btn-primary"
              >
                <Play className={`size-3.5 ${training ? 'animate-spin' : ''}`} />
                {training ? 'Aggregating...' : 'Trigger Simulation Round'}
              </button>
            </AdminHeader>
          </div>

          {error && (
            <div role="alert" className="mb-4 rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-200">
              {error}
            </div>
          )}
          {success && (
            <div role="status" className="mb-4 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-200">
              {success}
            </div>
          )}

          <section className="soc-panel overflow-hidden">
            <div className="border-b border-white/10 p-5">
              <h3 className="text-base font-semibold text-white">Simulation Rounds Log</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[750px] text-left text-xs">
                <thead className="border-b border-white/10 bg-white/[.02] uppercase tracking-wider text-slate-400">
                  <tr>
                    <th className="px-5 py-3.5 font-semibold">Round</th>
                    <th className="px-5 py-3.5 font-semibold">Model Version</th>
                    <th className="px-5 py-3.5 font-semibold">Global Accuracy</th>
                    <th className="px-5 py-3.5 font-semibold">Loss</th>
                    <th className="px-5 py-3.5 font-semibold">Edge Clients</th>
                    <th className="px-5 py-3.5 font-semibold">Status</th>
                    <th className="px-5 py-3.5 font-semibold">Created At</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/[.06]">
                  {history.map((r, idx) => (
                    <tr key={r.round_id ?? idx} className="hover:bg-white/[.02]">
                      <td className="px-5 py-3.5 font-mono font-bold text-cyan-300">Round #{r.round_number ?? idx + 1}</td>
                      <td className="px-5 py-3.5 font-mono text-slate-200">{r.model_version || 'N/A'}</td>
                      <td className="px-5 py-3.5 font-mono text-emerald-300">
                        {typeof r.global_accuracy === 'number' ? `${(r.global_accuracy * 100).toFixed(2)}%` : 'N/A'}
                      </td>
                      <td className="px-5 py-3.5 font-mono text-slate-400">
                        {typeof r.global_loss === 'number' ? r.global_loss.toFixed(4) : 'N/A'}
                      </td>
                      <td className="px-5 py-3.5 text-slate-300">{r.total_participants || 0} Nodes</td>
                      <td className="px-5 py-3.5">
                        <span className="rounded-full bg-emerald-400/10 px-2 py-0.5 font-semibold text-emerald-300">
                          {String(r.status || 'UNKNOWN').toUpperCase()}
                        </span>
                      </td>
                      <td className="px-5 py-3.5 font-mono text-slate-400">{formatTimestampIST(r.created_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      </main>
    </>
  )
}
