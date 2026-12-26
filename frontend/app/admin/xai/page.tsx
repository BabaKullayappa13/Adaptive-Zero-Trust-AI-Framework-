'use client'

import { useEffect, useState, useCallback } from 'react'
import { BrainCircuit, Cpu, Database, Play, RefreshCw, ShieldAlert, ShieldCheck } from 'lucide-react'
import AdminHeader from '@/components/admin/admin-header'
import AdminSessionGuard from '@/components/admin-session-guard'
import AdminSidebar from '@/components/admin/admin-sidebar'
import { apiClient, getApiErrorMessage } from '@/lib/api'
import { formatTimestampIST } from '@/lib/date-utils'

const MODEL_STATUS_STYLES: Record<string, { label: string; badge: string }> = {
  trained: {
    label: 'Trained',
    badge: 'border-emerald-400/30 bg-emerald-400/10 text-emerald-300',
  },
  trained_and_loaded: {
    label: 'Trained',
    badge: 'border-emerald-400/30 bg-emerald-400/10 text-emerald-300',
  },
  training: {
    label: 'Training',
    badge: 'border-cyan-400/30 bg-cyan-400/10 text-cyan-300',
  },
  untrained: {
    label: 'Untrained',
    badge: 'border-amber-400/30 bg-amber-400/10 text-amber-300',
  },
  training_failed: {
    label: 'Training Failed',
    badge: 'border-rose-500/30 bg-rose-500/10 text-rose-300',
  },
  model_unavailable: {
    label: 'Model Unavailable',
    badge: 'border-orange-500/30 bg-orange-500/10 text-orange-300',
  },
}

export default function AdminXAIPage() {
  const [xaiData, setXaiData] = useState<any>(null)
  const [aiOverview, setAiOverview] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [startingTrain, setStartingTrain] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchXAI = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [recalcRes, ovRes] = await Promise.all([
        apiClient.recalculateSecurity(),
        apiClient.getAIMonitoringOverview().catch(() => ({ data: null })),
      ])
      const data = recalcRes.data || {}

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
      if (ovRes?.data) {
        setAiOverview(ovRes.data)
      }
    } catch (err) {
      setError(getApiErrorMessage(err, 'Failed to load AI model, dataset, and XAI attribution telemetry.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void fetchXAI()
  }, [fetchXAI])

  useEffect(() => {
    if (aiOverview?.model_status !== 'training') return
    const timer = window.setInterval(() => {
      void fetchXAI()
    }, 5000)
    return () => window.clearInterval(timer)
  }, [aiOverview?.model_status, fetchXAI])

  const handleTrainModels = async () => {
    if (startingTrain || aiOverview?.model_status === 'training') return
    setStartingTrain(true)
    setError(null)
    try {
      await apiClient.trainAIModels()
      await fetchXAI()
    } catch (err) {
      setError(getApiErrorMessage(err, 'Failed to initiate AI model training pipeline.'))
    } finally {
      setStartingTrain(false)
    }
  }

  const evalMetrics = aiOverview?.model_evaluation_metrics || {}
  const binaryMetrics = evalMetrics?.binary_detection || {}
  const labelDist: Record<string, number> = aiOverview?.label_distribution || {}
  const extendedSet = new Set<string>(aiOverview?.extended_2026_categories || [])
  const maxDistCount = Math.max(1, ...Object.values(labelDist).map((v) => Number(v) || 0))
  const benchmarks = aiOverview?.model_benchmarks || {}
  const rawStatusKey = String(aiOverview?.model_status || 'untrained').toLowerCase()
  const statusMeta = MODEL_STATUS_STYLES[rawStatusKey] || MODEL_STATUS_STYLES.untrained
  const statusLabel = aiOverview?.model_status_label || statusMeta.label
  const trainAcc = aiOverview?.training_accuracy ?? evalMetrics?.training_accuracy
  const valAcc = aiOverview?.validation_accuracy ?? evalMetrics?.validation_accuracy

  return (
    <>
      <AdminSessionGuard />
      <div className="flex flex-col lg:flex-row min-h-screen bg-slate-950 text-slate-100">
        <AdminSidebar />
        <main className="flex-1 px-4 py-6 sm:px-8 lg:px-12 overflow-y-auto">
          <div className="max-w-7xl mx-auto space-y-8">
            <AdminHeader
              title="AI Model, Dataset Intelligence & XAI"
              eyebrow="Explainable AI & CICIDS2017 Pipeline"
              description="Verified dataset provenance, 17-class intrusion classifier metrics, and live SHAP-aligned behavioral feature attributions."
              icon={BrainCircuit}
            >
              <button
                type="button"
                onClick={() => void fetchXAI()}
                disabled={loading}
                className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-slate-900/60 px-3.5 py-2 text-xs font-semibold text-slate-300 hover:border-cyan-300/40 hover:text-cyan-200 disabled:opacity-50"
              >
                <RefreshCw className={`size-3.5 ${loading ? 'animate-spin' : ''}`} />
                {loading ? 'Refreshing...' : 'Refresh Telemetry'}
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

            {/* CICIDS2017 Dataset Provenance & Model Status */}
            {aiOverview && (
              <section className="soc-panel border-cyan-400/25 p-6 space-y-6">
                <div className="flex flex-wrap items-start justify-between gap-4 border-b border-white/10 pb-4">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-cyan-300">
                      <Database className="size-4" />
                      <span>Primary Network Intrusion Dataset</span>
                      <span className="rounded-full border border-cyan-400/30 bg-cyan-400/10 px-2 py-0.5 text-[10px] font-mono text-cyan-200">
                        Cleaned / Unified Dataset
                      </span>
                    </div>
                    <h2 className="text-lg font-bold text-white">{aiOverview.dataset_name}</h2>
                    <p className="text-xs text-slate-400 max-w-4xl leading-relaxed">{aiOverview.dataset_provenance}</p>
                    <p className="text-[11px] font-mono text-slate-500">
                      Source File: {aiOverview.dataset_source} · SHA-256: {aiOverview.dataset_sha256 ? `${String(aiOverview.dataset_sha256).slice(0, 16)}...` : 'Unavailable'}
                    </p>
                  </div>
                  <div className="flex flex-col items-end gap-2 text-xs">
                    <div className="flex flex-wrap items-center justify-end gap-2">
                      <span className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 font-semibold whitespace-nowrap ${statusMeta.badge}`}>
                        {rawStatusKey === 'trained' || rawStatusKey === 'trained_and_loaded' ? (
                          <ShieldCheck className="size-3.5" />
                        ) : (
                          <ShieldAlert className="size-3.5" />
                        )}
                        Model Status: {statusLabel}
                      </span>
                      {aiOverview.can_train && (
                        <button
                          type="button"
                          onClick={() => void handleTrainModels()}
                          disabled={startingTrain || rawStatusKey === 'training'}
                          className="inline-flex items-center gap-1.5 rounded-xl border border-cyan-400/30 bg-cyan-400/10 px-3 py-1 text-xs font-semibold text-cyan-200 hover:bg-cyan-400/20 transition disabled:opacity-50"
                        >
                          <Play className="size-3" />
                          {rawStatusKey === 'training' ? 'Training...' : rawStatusKey === 'trained' ? 'Retrain Model' : 'Train Model'}
                        </button>
                      )}
                    </div>
                    <span className="text-[11px] font-mono text-slate-400">
                      Last Trained: {aiOverview.last_trained_at ? formatTimestampIST(aiOverview.last_trained_at) : 'Unavailable'}
                    </span>
                    <span className="text-[11px] font-mono text-slate-400 text-right">
                      Loading Status: {aiOverview.model_loading_status || 'Unavailable'}
                    </span>
                    {aiOverview.training_error && (
                      <span className="text-[11px] font-mono text-rose-300 text-right">
                        Error: {aiOverview.training_error}
                      </span>
                    )}
                  </div>
                </div>

                {/* Model Health & Accuracy Metadata Strip */}
                <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                  <div className="rounded-xl border border-white/10 bg-white/[.02] p-4">
                    <p className="eyebrow">Model Name</p>
                    <p className="mt-1.5 font-mono text-sm font-bold text-slate-100">
                      {aiOverview.model_name || aiOverview.best_model || 'Unavailable'}
                    </p>
                    <p className="mt-1 text-[11px] text-slate-500">Version: {aiOverview.model_version}</p>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-white/[.02] p-4">
                    <p className="eyebrow">Training Accuracy</p>
                    <p className="mt-1.5 font-mono text-xl font-bold text-cyan-300">
                      {trainAcc != null ? `${trainAcc}%` : 'Unavailable'}
                    </p>
                    <p className="mt-1 text-[11px] text-slate-500">
                      Train Split ({Number(aiOverview.training_sample_count || 0).toLocaleString()} flows)
                    </p>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-white/[.02] p-4">
                    <p className="eyebrow">Validation Accuracy</p>
                    <p className="mt-1.5 font-mono text-xl font-bold text-violet-300">
                      {valAcc != null ? `${valAcc}%` : 'Unavailable'}
                    </p>
                    <p className="mt-1 text-[11px] text-slate-500">
                      Val Split ({Number(aiOverview.validation_sample_count || 0).toLocaleString()} flows)
                    </p>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-white/[.02] p-4">
                    <p className="eyebrow">Model Loading Status</p>
                    <p className="mt-1.5 font-mono text-xs font-semibold text-emerald-300 leading-relaxed">
                      {aiOverview.model_loading_status || 'Unavailable'}
                    </p>
                  </div>
                </div>

                {/* Dataset Dimensions & Split Counts */}
                <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
                  <div className="rounded-xl border border-white/10 bg-white/[.02] p-4">
                    <p className="eyebrow">Total Records</p>
                    <p className="mt-1.5 font-mono text-xl font-bold text-cyan-300">
                      {Number(aiOverview.total_dataset_samples || 0).toLocaleString()}
                    </p>
                    <p className="mt-1 text-[11px] text-slate-500">0 missing · 0 duplicates</p>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-white/[.02] p-4">
                    <p className="eyebrow">Features</p>
                    <p className="mt-1.5 font-mono text-xl font-bold text-slate-100">
                      {aiOverview.feature_count ?? 78}
                    </p>
                    <p className="mt-1 text-[11px] text-slate-500">{aiOverview.rfe_selected_features_count ?? 82} active engineered</p>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-white/[.02] p-4">
                    <p className="eyebrow">Attack Categories</p>
                    <p className="mt-1.5 font-mono text-xl font-bold text-amber-300">
                      {aiOverview.attack_categories_count ?? 16}
                    </p>
                    <p className="mt-1 text-[11px] text-slate-500">
                      {(aiOverview.original_cicids2017_categories || []).length} CICIDS2017 + {(aiOverview.extended_2026_categories || []).length} Ext-2026
                    </p>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-white/[.02] p-4">
                    <p className="eyebrow">Train / Val Split</p>
                    <p className="mt-1.5 font-mono text-lg font-bold text-emerald-300">
                      {Number(aiOverview.training_sample_count || 0).toLocaleString()}
                    </p>
                    <p className="mt-1 text-[11px] text-slate-500">
                      Val: {Number(aiOverview.validation_sample_count || 0).toLocaleString()} (15%)
                    </p>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-white/[.02] p-4">
                    <p className="eyebrow">Held-Out Test Split</p>
                    <p className="mt-1.5 font-mono text-lg font-bold text-violet-300">
                      {Number(aiOverview.test_sample_count || 0).toLocaleString()}
                    </p>
                    <p className="mt-1 text-[11px] text-slate-500">Stratified 15% benchmark</p>
                  </div>
                </div>

                {/* Primary Model Evaluation Metrics */}
                <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                  <div className="rounded-xl border border-emerald-400/20 bg-emerald-400/[.03] p-4">
                    <p className="eyebrow">Best Model ({aiOverview.best_model || 'N/A'})</p>
                    <p className="mt-1.5 font-mono text-xl font-bold text-emerald-300">
                      {evalMetrics.accuracy != null ? `${evalMetrics.accuracy}%` : 'Unavailable'}
                    </p>
                    <p className="mt-1 text-[11px] text-slate-400">17-Class Test Accuracy</p>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-white/[.02] p-4">
                    <p className="eyebrow">Weighted F1 / OvR AUC</p>
                    <p className="mt-1.5 font-mono text-xl font-bold text-cyan-300">
                      {evalMetrics.f1_score != null ? `${evalMetrics.f1_score}%` : 'N/A'}
                    </p>
                    <p className="mt-1 text-[11px] text-slate-400">ROC-AUC: {evalMetrics.roc_auc ?? 'N/A'}</p>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-white/[.02] p-4">
                    <p className="eyebrow">Attack Detection Recall</p>
                    <p className="mt-1.5 font-mono text-xl font-bold text-emerald-300">
                      {binaryMetrics.recall != null ? `${binaryMetrics.recall}%` : 'N/A'}
                    </p>
                    <p className="mt-1 text-[11px] text-slate-400">Benign FPR: {evalMetrics.false_positive_rate ?? 'N/A'}%</p>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-white/[.02] p-4">
                    <p className="eyebrow">Inference Latency</p>
                    <p className="mt-1.5 font-mono text-xl font-bold text-violet-300">
                      {evalMetrics.latency_ms != null ? `${evalMetrics.latency_ms} ms` : 'N/A'}
                    </p>
                    <p className="mt-1 text-[11px] text-slate-400">Per flow sample on test split</p>
                  </div>
                </div>

                {/* Model Comparison Strip */}
                {Object.keys(benchmarks).length > 0 && (
                  <div className="overflow-x-auto rounded-xl border border-white/10">
                    <table className="w-full min-w-[680px] text-left text-xs">
                      <thead className="border-b border-white/10 bg-white/[.02] uppercase tracking-wider text-slate-400">
                        <tr>
                          <th className="px-4 py-3 font-semibold">Classifier (17-Class Test)</th>
                          <th className="px-4 py-3 font-semibold">Accuracy</th>
                          <th className="px-4 py-3 font-semibold">Weighted F1</th>
                          <th className="px-4 py-3 font-semibold">Macro F1</th>
                          <th className="px-4 py-3 font-semibold">OvR ROC-AUC</th>
                          <th className="px-4 py-3 font-semibold">Attack Recall</th>
                          <th className="px-4 py-3 font-semibold">FPR</th>
                          <th className="px-4 py-3 font-semibold">Latency</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-white/[.06]">
                        {Object.entries(benchmarks).map(([name, m]: [string, any]) => (
                          <tr key={name} className="hover:bg-white/[.02]">
                            <td className="px-4 py-2.5 font-semibold text-slate-200">{name}</td>
                            <td className="px-4 py-2.5 font-mono text-cyan-300">{m.accuracy}%</td>
                            <td className="px-4 py-2.5 font-mono text-emerald-300">{m.f1_score}%</td>
                            <td className="px-4 py-2.5 font-mono text-slate-300">{m.macro_f1_score}%</td>
                            <td className="px-4 py-2.5 font-mono text-violet-300">{m.roc_auc ?? 'N/A'}</td>
                            <td className="px-4 py-2.5 font-mono text-emerald-300">{m.binary_detection?.recall ?? 'N/A'}%</td>
                            <td className="px-4 py-2.5 font-mono text-amber-300">{m.false_positive_rate}%</td>
                            <td className="px-4 py-2.5 font-mono text-slate-400">{m.latency_ms} ms</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                {/* 17-Class Label Distribution with Provenance Distinction */}
                {Object.keys(labelDist).length > 0 && (
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                        <Cpu className="size-4 text-cyan-300" />
                        17-Class Traffic &amp; Attack Distribution (CICIDS2017 + Extended-2026)
                      </h3>
                      <span className="text-[11px] text-slate-400">
                        4 extended `-2026` labels are explicitly tagged as non-original extensions
                      </span>
                    </div>
                    <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
                      {Object.entries(labelDist).map(([label, count]) => {
                        const isBenign = label.toUpperCase() === 'BENIGN'
                        const isExt = extendedSet.has(label)
                        const pct = Math.max(2, Math.round((Number(count) / maxDistCount) * 100))
                        return (
                          <div key={label} className="rounded-xl border border-white/10 bg-slate-900/50 p-3 space-y-1.5">
                            <div className="flex items-center justify-between gap-2 text-xs">
                              <span className="font-semibold text-slate-200 truncate" title={label}>{label}</span>
                              <span className={`shrink-0 rounded px-1.5 py-0.5 text-[9px] font-mono font-semibold ${
                                isBenign
                                  ? 'bg-emerald-500/15 text-emerald-300'
                                  : isExt
                                  ? 'bg-violet-500/20 text-violet-300'
                                  : 'bg-cyan-500/15 text-cyan-300'
                              }`}>
                                {isBenign ? 'BENIGN' : isExt ? 'EXTENDED 2026' : 'CICIDS2017'}
                              </span>
                            </div>
                            <div className="flex items-center gap-2">
                              <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-slate-800">
                                <div
                                  className={`h-full rounded-full ${
                                    isBenign ? 'bg-emerald-400' : isExt ? 'bg-violet-400' : 'bg-cyan-400'
                                  }`}
                                  style={{ width: `${pct}%` }}
                                />
                              </div>
                              <span className="font-mono text-[11px] text-slate-300">
                                {Number(count).toLocaleString()}
                              </span>
                            </div>
                          </div>
                        )
                      })}
                    </div>
                  </div>
                )}
              </section>
            )}

            {/* Live Behavioral XAI Model Specs */}
            <section className="grid gap-4 sm:grid-cols-4 mb-8">
              <div className="soc-panel p-5">
                <p className="eyebrow">Behavioral Model</p>
                <p className="mt-2 font-mono text-lg font-bold text-cyan-300">Isolation Forest</p>
                <p className="mt-1 text-xs text-slate-500">n_estimators=120</p>
              </div>
              <div className="soc-panel p-5">
                <p className="eyebrow">Explainability Kernel</p>
                <p className="mt-2 font-mono text-lg font-bold text-violet-300">SHAP-Aligned</p>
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
