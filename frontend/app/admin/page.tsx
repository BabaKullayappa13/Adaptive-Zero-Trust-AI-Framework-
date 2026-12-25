'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import {
  Activity,
  ArrowUpRight,
  BrainCircuit,
  ClipboardList,
  Gauge,
  LockKeyhole,
  Settings2,
  ShieldCheck,
  ShieldAlert,
  Flame,
  Radio,
  Users,
  FileDown
} from 'lucide-react'
import AdminHeader from '@/components/admin/admin-header'
import AdminSessionGuard from '@/components/admin-session-guard'
import AdminSidebar from '@/components/admin/admin-sidebar'
import AdminLiveMetrics from '@/components/admin-live-metrics'

const modules = [
  { href: '/admin/security', label: 'Live Threat Feed', description: 'Monitor threat indicators and real-time security events.', icon: ShieldAlert, tone: 'text-rose-400' },
  { href: '/admin/phase4', label: 'Threat Simulation', description: 'Simulate adversarial attack vectors against the live Adaptive Zero Trust AI engine to evaluate real-time policy enforcements.', icon: Flame, tone: 'text-amber-400' },
  { href: '/admin/policies', label: 'Security Policies', description: 'Configure adaptive risk and trust thresholds with dynamic enforcement.', icon: Settings2, tone: 'text-cyan-400' },
  { href: '/admin/users', label: 'Users & Identities', description: 'Manage user lifecycle, suspend/block states, and MFA enrollments.', icon: Users, tone: 'text-blue-400' },
  { href: '/admin/sessions', label: 'Active Sessions', description: 'Track continuous session telemetry and trigger step-up challenges.', icon: Radio, tone: 'text-emerald-400' },
  { href: '/admin/performance', label: 'Cloud Gateways', description: 'Inspect hybrid-cloud routing latency, API health, and gateway metrics.', icon: Gauge, tone: 'text-indigo-400' },
  { href: '/admin/xai', label: 'AI & Dataset Intelligence', description: 'Inspect CICIDS2017 unified dataset provenance, 17-class attack distribution, and trained model metrics.', icon: BrainCircuit, tone: 'text-cyan-300' },
  { href: '/admin/audit', label: 'Audit Activity', description: 'Cryptographically verifiable administrative event trail and logs.', icon: ClipboardList, tone: 'text-amber-300' },
  { href: '/admin/reports', label: 'Reports / Statement Download', description: 'Export statement of user activity in 1 Hour, 1 Day, or 1 Month intervals (PDF/CSV).', icon: FileDown, tone: 'text-teal-400' },
]

export default function AdminPage() {
  const [health, setHealth] = useState<{ status: string; database?: string; ai_engine?: string } | null>(null)

  useEffect(() => {
    let cancelled = false
    const load = async () => {
      try {
        const response = await fetch('/api/health', { cache: 'no-store' })
        const contentType = response.headers.get('content-type') || ''
        const body = await response.text()
        let data: { status: string; database?: string; ai_engine?: string } | null = null
        if (body.trim() && contentType.includes('application/json')) {
          try {
            data = JSON.parse(body) as { status: string; database?: string; ai_engine?: string }
          } catch {
            data = null
          }
        }
        if (!response.ok || !data) throw new Error('health unavailable')
        if (!cancelled) setHealth(data)
      } catch {
        if (!cancelled) setHealth({ status: 'unavailable' })
      }
    }
    void load()
    const interval = window.setInterval(load, 30000)
    return () => {
      cancelled = true
      window.clearInterval(interval)
    }
  }, [])

  return (
    <>
      <AdminSessionGuard />
      <div className="flex flex-col lg:flex-row min-h-screen bg-slate-950 text-slate-100">
        <AdminSidebar />
        <main className="flex-1 px-4 py-6 sm:px-8 lg:px-12 overflow-y-auto">
          <div className="mx-auto max-w-7xl space-y-8">
            <AdminHeader
              title="Admin Command Center"
              eyebrow="Adaptive Zero-Trust Control Plane"
              description="Centralized command console for user governance, explainable AI monitoring, hybrid cloud gateways, and security auditing."
              icon={LockKeyhole}
            />

            <AdminLiveMetrics />

            {/* Status cards */}
            <section className="grid gap-4 sm:grid-cols-3">
              <div className="soc-panel p-5">
                <p className="eyebrow">Session Status</p>
                <p className="mt-2 text-xl font-semibold text-emerald-300">RBAC Established</p>
                <p className="mt-1 text-xs text-slate-500">FastAPI JWT & Cookie Authentication</p>
              </div>
              <div className="soc-panel p-5">
                <p className="eyebrow">Control Surface</p>
                <p className="mt-2 text-xl font-semibold text-cyan-300">
                  {health?.status === 'healthy'
                    ? 'Operational'
                    : health?.status === 'degraded'
                    ? 'Degraded'
                    : health?.status === 'unavailable'
                    ? 'Unavailable'
                    : 'Checking'}
                </p>
                <p className="mt-1 text-xs text-slate-500 font-mono">
                  DB: {health?.database || 'connected'} · AI: {health?.ai_engine || 'active'}
                </p>
              </div>
              <div className="soc-panel p-5">
                <p className="eyebrow">Data Integrity Mode</p>
                <p className="mt-2 text-xl font-semibold text-violet-300">Strict Real-Data</p>
                <p className="mt-1 text-xs text-slate-500">Zero synthetic or fabricated records</p>
              </div>
            </section>

            {/* Modules Grid */}
            <div>
              <div className="mb-4 flex items-center justify-between">
                <div>
                  <p className="eyebrow">Administrative Architecture</p>
                  <h2 className="mt-1 text-xl font-semibold text-white">Security Modules & Workspaces</h2>
                </div>
                <span className="inline-flex items-center gap-2 text-xs text-slate-500">
                  <Activity className="size-4 text-cyan-300" />
                  {modules.length} Active Surfaces
                </span>
              </div>

              <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
                {modules.map(({ href, label, description, icon: Icon, tone }) => (
                  <Link
                    key={href}
                    href={href}
                    className="soc-panel group flex min-h-40 flex-col justify-between p-5 hover:border-cyan-400/40 transition"
                  >
                    <div className="flex items-start justify-between">
                      <span className={`flex size-10 items-center justify-center rounded-xl border border-white/10 bg-white/[.04] ${tone}`}>
                        <Icon className="size-5" />
                      </span>
                      <ArrowUpRight className="size-4 text-slate-600 transition group-hover:text-cyan-300 group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
                    </div>
                    <div>
                      <h3 className="mt-4 text-base font-semibold text-slate-100 group-hover:text-cyan-200 transition">
                        {label}
                      </h3>
                      <p className="mt-1.5 text-xs leading-5 text-slate-400">
                        {description}
                      </p>
                    </div>
                  </Link>
                ))}
              </section>
            </div>
          </div>
        </main>
      </div>
    </>
  )
}
