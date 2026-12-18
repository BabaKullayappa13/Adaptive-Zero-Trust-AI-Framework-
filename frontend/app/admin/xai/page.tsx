'use client'

import { useEffect, useState, useCallback } from 'react'
import Link from 'next/link'
import { ArrowLeft, BrainCircuit, CheckCircle2, Cpu, RefreshCw, Sparkles, Terminal } from 'lucide-react'
import AdminHeader from '@/components/admin/admin-header'
import AdminSessionGuard from '@/components/admin-session-guard'
import AdminSidebar from '@/components/admin/admin-sidebar'
import { apiClient, getApiErrorMessage } from '@/lib/api'

export default function AdminXAIPage() {
  const [xaiData, setXaiData] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchXAI = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await apiClient.recalculateSecurity()
      const data = res.data || {}

      const featureList = data.feature_contributions
        ? Object.entries(data.feature_contributions).map(([k, v]: [string, any]) => {
            const numericVal = Number(v)
            const absVal = Number.isFinite(numericVal) ? Math.abs(numericVal) : 0
            const pct = absVal <= 1 ? Math.round(absVal * 100) : Math.round(absVal)
            return {
              feature: k,
              importance_weight: Number.isFinite(numericVal) ? Number(absVal.toFixed(2)) : 0,
              shap_value: Number.isFinite(numericVal) ? Number(numericVal.toFixed(3)) : 0,
              contribution_percent: pct,
              direction: numericVal >= 0 ? 'Increases Trust' : 'Increases Risk',
              impact_level: pct >= 30 ? 'high' : pct >= 15 ? 'medium' : 'low',
            }
          })
        : []

      setXaiData({
        ...data,
        feature_importance: featureList,
      })
    } catch (err) {
      setError(getApiErrorMessage(err, 'Failed to calculate live XAI feature attributions.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void fetchXAI()
  }, [fetchXAI])

  return (
    <>
      <AdminSessionGuard />
      <div className="flex flex-col lg:flex-row min-h-screen bg-slate-950 text-slate-100">
        <AdminSidebar />
        <main className="flex-1 px-4 py-6 sm:px-8 lg:px-12 overflow-y-auto">
          <div className="max-w-7xl mx-auto space-y-8">
            <AdminHeader
              title="Model Decision & Feature Attribution"
              eyebrow="Explainable AI (XAI) Architecture"
              description="Technical SHAP-aligned mathematical attributions and decision tree paths for Isolation Forest anomaly scoring."
              icon={BrainCircuit}
            >
              <button
                type="button"
                onClick={() => void fetchXAI()}
                disabled={loading}
                className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-slate-900/60 px-3.5 py-2 text-xs font-semibold text-slate-300 hover:border-cyan-300/40 hover:text-cyan-200 disabled:opacity-50"
              >
                <RefreshCw className={`size-3.5 ${loading ? 'animate-spin' : ''}`} />
                {loading ? 'Recalculating...' : 'Recalculate Attributions'}
              </button>
            </AdminHeader>

            {error && (
              <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-xs text-rose-200">
                <span>{error}</span>
                <button
                  type="button"
                  onClick={() => void fetchXAI()}
                  className="rounded-lg border border-rose-400/40 px-3 py-1 font-semibold hover:bg-rose-500/20"
                >
                  Retry
                </button>
              </div>
            )}

          {/* Model Specs */}
          <section className="grid gap-4 sm:grid-cols-4 mb-8">
            <div className="soc-panel p-5">
              <p className="eyebrow">Anomaly Model</p>
              <p className="mt-2 font-mono text-lg font-bold text-cyan-300">Isolation Forest</p>
              <p className="mt-1 text-xs text-slate-500">n_estimators=120</p>
            </div>
            <div className="soc-panel p-5">
              <p className="eyebrow">Explainability Kernel</p>
              <p className="mt-2 font-mono text-lg font-bold text-violet-300">TreeSHAP Approx</p>
              <p className="mt-1 text-xs text-slate-500">Dual-tier output</p>
            </div>
            <div className="soc-panel p-5">
              <p className="eyebrow">Evaluated Risk</p>
              <p className="mt-2 font-mono text-2xl font-bold text-emerald-300">
                {xaiData?.risk_score != null ? `${xaiData.risk_score}/100` : 'N/A'}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {xaiData?.risk_level ? `${xaiData.risk_level} Risk state` : 'Awaiting evaluation'}
              </p>
            </div>
            <div className="soc-panel p-5">
              <p className="eyebrow">Calculated Trust</p>
              <p className="mt-2 font-mono text-2xl font-bold text-cyan-300">
                {xaiData?.trust_score != null ? `${xaiData.trust_score}/100` : 'N/A'}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {xaiData?.trust_score != null ? (xaiData.trust_score >= 70 ? 'High Confidence' : 'Elevated Scrutiny') : 'Awaiting evaluation'}
              </p>
            </div>
          </section>

          {/* Detailed Feature Importance Table */}
          <section className="soc-panel overflow-hidden">
            <div className="border-b border-white/10 p-5">
              <h3 className="text-base font-semibold text-white">Mathematical Feature Attribution Breakdown</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[700px] text-left text-xs">
                <thead className="border-b border-white/10 bg-white/[.02] uppercase tracking-wider text-slate-400">
                  <tr>
                    <th className="px-5 py-3.5 font-semibold">Feature Dimension</th>
                    <th className="px-5 py-3.5 font-semibold">Importance Weight</th>
                    <th className="px-5 py-3.5 font-semibold">SHAP Contribution</th>
                    <th className="px-5 py-3.5 font-semibold">Relative Impact (%)</th>
                    <th className="px-5 py-3.5 font-semibold">Direction</th>
                    <th className="px-5 py-3.5 font-semibold">Impact Tier</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/[.06]">
                  {xaiData?.feature_importance?.length > 0 ? (
                    xaiData.feature_importance.map((f: any) => (
                      <tr key={f.feature} className="hover:bg-white/[.02]">
                        <td className="px-5 py-3.5 font-semibold text-slate-200 capitalize">
                          {f.feature.replace(/_/g, ' ')}
                        </td>
                        <td className="px-5 py-3.5 font-mono text-slate-400">
                          {f.importance_weight}x
                        </td>
                        <td className="px-5 py-3.5 font-mono text-violet-300">
                          {f.shap_value}
                        </td>
                        <td className="px-5 py-3.5 font-mono font-bold text-cyan-300">
                          {f.contribution_percent}%
                        </td>
                        <td className="px-5 py-3.5 text-slate-400">
                          {f.direction}
                        </td>
                        <td className="px-5 py-3.5">
                          <span className={`rounded-full px-2 py-0.5 font-semibold uppercase text-[10px] ${
                            f.impact_level === 'high' ? 'bg-amber-400/10 text-amber-300' :
                            f.impact_level === 'medium' ? 'bg-cyan-400/10 text-cyan-300' : 'bg-slate-800 text-slate-400'
                          }`}>
                            {f.impact_level}
                          </span>
                        </td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td colSpan={6} className="px-5 py-10 text-center text-slate-400">
                        {loading ? 'Calculating live feature attributions...' : 'No feature attributions returned for this evaluation yet.'}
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
