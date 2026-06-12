import { useState, useEffect, useMemo } from "react"
import {
  TrendingUp, ArrowUpRight, AlertTriangle,
  Server, FileWarning, ShieldAlert, ArrowUp,
  ArrowDown, Minus, Globe, Mail, Network, Cloud, Lock,
  Zap, FileBarChart2, RefreshCw
} from "lucide-react"
import { dashboardApi, executiveApi, scansApi } from "@/lib/api"
import type {
  DashboardOverview, ModuleScore, TrendData, RiskHeatmap,
  ComplianceData, Recommendation, MaturityData
} from "@/types"

// ── API data shape ──────────────────────────────────────────────

interface DashboardData {
  overview: DashboardOverview | null
  modules: ModuleScore[]
  trends: TrendData[]
  heatmap: RiskHeatmap[]
  recent_scans: any[]
}

// ── Helpers ──────────────────────────────────────────────────────

function cn(...classes: (string | false | null | undefined)[]) {
  return classes.filter(Boolean).join(" ")
}

function scoreColor(s: number | null | undefined): string {
  if (s === null || s === undefined) return "#6B7280"
  if (s >= 90) return "#10B981"
  if (s >= 80) return "#FACC15"
  if (s >= 70) return "#F97316"
  return "#EF4444"
}

function gradeColor(g: string | null | undefined): string {
  if (!g) return "#6B7280"
  if (g.startsWith("A")) return "#10B981"
  if (g.startsWith("B")) return "#FACC15"
  if (g.startsWith("C")) return "#F97316"
  return "#EF4444"
}

function severityColor(s: string): string {
  const map: Record<string, string> = { critical: "#EF4444", high: "#F97316", medium: "#FACC15", low: "#3B82F6", info: "#6B7280" }
  return map[s.toLowerCase()] || "#6B7280"
}

function formatPct(v: number | null | undefined): string {
  if (v === null || v === undefined) return "N/A"
  return `${Math.round(v)}`
}

// ── Sub-components ──────────────────────────────────────────────

function Card({ title, action, children, className = "" }: {
  title?: string; action?: React.ReactNode; children: React.ReactNode; className?: string
}) {
  return (
    <div className={`rounded border border-surface-border bg-surface ${className}`}>
      {title && (
        <div className="flex items-center justify-between border-b border-surface-border px-4 h-10">
          <div className="flex items-center gap-2">
            <span className="h-1 w-1 rounded-full bg-sev-ok" />
            <span className="text-[12.5px] font-medium text-white tracking-tight">{title}</span>
          </div>
          {action}
        </div>
      )}
      <div className="p-4">{children}</div>
    </div>
  )
}

function GradePill({ grade }: { grade: string | null | undefined }) {
  const g = grade || "N/A"
  const color = gradeColor(g)
  return (
    <span className="font-mono text-[11px] rounded px-1.5 py-0.5"
      style={{ color, border: `1px solid ${color}50`, background: `${color}15` }}>
      {g}
    </span>
  )
}

// ── Strip ───────────────────────────────────────────────────────

function Strip({ overview }: { overview: DashboardOverview | null }) {
  const items = [
    { label: "Security Grade", value: overview?.overall_grade || "N/A", sub: "Overall assessment" },
    { label: "Overall Score", value: overview?.overall_score != null ? `${Math.round(overview.overall_score)}` : "N/A", sub: "/100 · latest scan" },
    { label: "Risk Level", value: overview?.risk_level || "N/A", sub: "Current posture" },
    { label: "Maturity", value: overview?.maturity_level || "N/A", sub: overview?.maturity_score != null ? `Score: ${Math.round(overview.maturity_score)}` : "Not assessed" },
    { label: "Total Scans", value: `${overview?.total_scans || 0}`, sub: `${overview?.total_assets || 0} assets` },
  ]
  return (
    <div className="grid grid-cols-5 gap-2">
      {items.map((s, i) => (
        <div key={i} className="rounded border border-surface-border bg-surface px-3 py-2.5">
          <div className="text-[10px] uppercase tracking-wider font-mono text-text-dim">{s.label}</div>
          <div className="mt-0.5 flex items-baseline gap-1">
            <span className="text-[20px] font-mono font-semibold text-white leading-tight">{s.value}</span>
          </div>
          <div className="text-[10.5px] text-text-muted mt-0.5">{s.sub}</div>
        </div>
      ))}
    </div>
  )
}

// ── Quick Stats ─────────────────────────────────────────────────

function QuickStats({ overview }: { overview: DashboardOverview | null }) {
  const items = [
    { label: "Assets", value: overview?.total_assets || 0, color: "#3B82F6", Icon: Server },
    { label: "Findings", value: (overview?.critical_findings || 0) + (overview?.high_findings || 0) + (overview?.medium_findings || 0) + (overview?.low_findings || 0), color: "#F9FAFB", Icon: FileWarning },
    { label: "Critical", value: overview?.critical_findings || 0, color: "#EF4444", Icon: AlertTriangle },
    { label: "High", value: overview?.high_findings || 0, color: "#F97316", Icon: ArrowUp },
    { label: "Medium", value: overview?.medium_findings || 0, color: "#FACC15", Icon: Minus },
    { label: "Low", value: overview?.low_findings || 0, color: "#3B82F6", Icon: ShieldAlert },
  ]
  return (
    <div className="grid grid-cols-6 gap-2">
      {items.map(it => (
        <div key={it.label} className="flex items-center gap-2.5 rounded border border-surface-border bg-surface px-3 py-2">
          <div className="flex h-7 w-7 items-center justify-center rounded border border-surface-border bg-canvas">
            <it.Icon size={13} style={{ color: it.color }} />
          </div>
          <div>
            <div className="text-[10px] uppercase tracking-wider font-mono text-text-dim">{it.label}</div>
            <div className="font-mono text-[16px] font-semibold text-white leading-tight">{it.value}</div>
          </div>
        </div>
      ))}
    </div>
  )
}

// ── Gauge ───────────────────────────────────────────────────────

const LAYER_CONFIG: Record<string, { name: string; Icon: React.ElementType }> = {
  web: { name: "Web Security", Icon: Globe },
  ssl: { name: "SSL/TLS", Icon: Lock },
  email: { name: "Email Security", Icon: Mail },
  dns: { name: "DNS Security", Icon: Network },
  cloud: { name: "Cloud Security", Icon: Cloud },
}

function Gauge({ overview, modules }: { overview: DashboardOverview | null; modules: ModuleScore[] }) {
  const score = overview?.overall_score != null ? Math.round(overview.overall_score) : 0
  const r = 62
  const C = 2 * Math.PI * r
  const dash = (score / 100) * C

  return (
    <Card className="col-span-2" action={
      <div className="flex items-center gap-1 text-[11px] font-mono text-sev-ok">
        <TrendingUp size={12} /> Latest assessment
      </div>
    }>
      <div className="flex items-center gap-5">
        <svg width={160} height={160} viewBox="0 0 160 160" className="shrink-0">
          <defs>
            <linearGradient id="gaugeGrad" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#10B981" />
              <stop offset="100%" stopColor="#34D399" />
            </linearGradient>
          </defs>
          <circle cx="80" cy="80" r={r} stroke="#1F2937" strokeWidth="9" fill="none" />
          <circle cx="80" cy="80" r={r + 12} stroke="#1F2937" strokeWidth="0.8" fill="none" strokeDasharray="2 3" />
          <circle cx="80" cy="80" r={r - 12} stroke="#1F2937" strokeWidth="0.8" fill="none" />
          <circle cx="80" cy="80" r={r} stroke="url(#gaugeGrad)" strokeWidth="9" fill="none"
            strokeDasharray={`${dash} ${C - dash}`} strokeLinecap="round" transform="rotate(-90 80 80)" />
          {Array.from({ length: 36 }).map((_, i) => {
            const a = (i / 36) * Math.PI * 2 - Math.PI / 2
            const x1 = 80 + Math.cos(a) * (r - 12)
            const y1 = 80 + Math.sin(a) * (r - 12)
            const x2 = 80 + Math.cos(a) * (r - 17)
            const y2 = 80 + Math.sin(a) * (r - 17)
            return <line key={i} x1={x1} y1={y1} x2={x2} y2={y2} stroke="#1F2937" strokeWidth="0.8" />
          })}
          <text x="80" y="78" textAnchor="middle" fill="#F9FAFB" fontSize="26" fontFamily="ui-monospace,monospace" fontWeight="600">{score}</text>
          <text x="80" y="94" textAnchor="middle" fill="#9CA3AF" fontSize="9.5" fontFamily="ui-monospace,monospace">/ 100</text>
          <text x="80" y="114" textAnchor="middle" fill="#10B981" fontSize="9" fontFamily="ui-monospace,monospace">
            {overview?.overall_grade ? `GRADE ${overview.overall_grade}` : "N/A"}
          </text>
        </svg>

        <div className="flex-1 space-y-1.5">
          {modules.map(mod => {
            const cfg = LAYER_CONFIG[mod.module]
            if (!cfg) return null
            const Icon = cfg.Icon
            const s = mod.score
            const barColor = scoreColor(s)
            return (
              <div key={mod.module} className="grid grid-cols-[120px_1fr_36px_auto] items-center gap-2">
                <div className="flex items-center gap-1.5 text-[11.5px] text-white">
                  <Icon size={11} className="text-text-dim" />
                  <span>{cfg.name}</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="h-1 flex-1 rounded-full bg-surface-border overflow-hidden">
                    <div className="h-full rounded-full transition-all" style={{ width: `${Math.max(s || 0, 0)}%`, background: barColor }} />
                  </div>
                  <span className="font-mono text-[11px] text-text-muted w-7 text-right">{s != null ? s : "N/A"}</span>
                </div>
                <div className="flex items-center justify-end gap-1 text-[10px] font-mono text-text-muted">
                  <GradePill grade={mod.grade} />
                  <span>{mod.findings_count || 0}</span>
                </div>
              </div>
            )
          })}
          <div className="pt-1.5 mt-1 border-t border-surface-border flex items-center justify-between text-[10.5px] font-mono">
            <span className="text-text-dim">Weighted aggregate · {modules.reduce((s, m) => s + (m.findings_count || 0), 0)} total findings</span>
          </div>
        </div>
      </div>
    </Card>
  )
}

// ── Compliance Coverage ─────────────────────────────────────────

function ComplianceCoverage({ data }: { data: ComplianceData | null }) {
  const fws = data?.frameworks ? Object.entries(data.frameworks) : []
  const avgPct = fws.length > 0 ? Math.round(fws.reduce((s, [, f]) => s + (f.coverage_pct || 0), 0) / fws.length) : 0

  const fwColors = ["#3B82F6", "#10B981", "#F97316", "#FACC15", "#8B5CF6"]

  return (
    <Card title="Compliance Coverage" className="col-span-2" action={
      data ? <div className="flex items-center gap-1 text-[11px] font-mono text-sev-ok"><TrendingUp size={12} /> {data.coverage?.controls_mapped || 0} controls</div> : undefined
    }>
      <div className="flex items-center gap-3 pb-3 border-b border-surface-border">
        <div className="text-[28px] font-mono font-semibold text-white leading-none">
          {avgPct || "N/A"}<span className="text-[14px] text-text-dim">%</span>
        </div>
        <div className="text-[11px] text-text-muted">average coverage<br />across {fws.length} frameworks</div>
      </div>
      <div className="mt-2 space-y-2">
        {fws.map(([name, fw], i) => {
          const pct = fw.coverage_pct || 0
          const color = fwColors[i % fwColors.length]
          return (
            <div key={name}>
              <div className="flex items-center justify-between text-[11.5px]">
                <div className="flex items-center gap-2">
                  <span className="h-1.5 w-1.5 rounded-full" style={{ background: color }} />
                  <span className="font-mono font-semibold text-white">{name}</span>
                  <span className="text-text-dim text-[10.5px]">{fw.status}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-[10.5px] text-text-muted">
                    {fw.passed}<span className="text-text-dim"> pass</span> / {fw.failed}<span className="text-text-dim"> fail</span>
                  </span>
                  <span className="font-mono text-[12px] font-semibold text-white w-10 text-right">{pct}%</span>
                </div>
              </div>
              <div className="mt-1 h-1 rounded-full bg-surface-border overflow-hidden">
                <div className="h-full rounded-full transition-all" style={{ width: `${pct}%`, background: color }} />
              </div>
            </div>
          )
        })}
        {fws.length === 0 && (
          <div className="text-[12px] text-text-muted text-center py-4">No compliance data available. Run a scan to see framework coverage.</div>
        )}
      </div>
    </Card>
  )
}

// ── Maturity Card ───────────────────────────────────────────────

function MaturityCard({ data, overview }: { data: MaturityData | null; overview: DashboardOverview | null }) {
  const level = data?.level ?? 0
  const pct = data?.score ?? 0
  return (
    <Card title="Security Maturity" className="col-span-1" action={
      data ? <span className="font-mono text-[11px] rounded px-1.5 py-0.5 border border-emerald-900/60 bg-emerald-950/40 text-sev-ok">L{level}</span> : undefined
    }>
      <div className="flex items-center justify-between">
        <div>
          <div className="text-[26px] font-mono font-semibold text-white leading-none">{data ? `L${level}` : "N/A"}</div>
          <div className="mt-1 text-[11.5px] text-text-muted">{data?.name || overview?.maturity_level || "Not assessed"}</div>
        </div>
      </div>

      <div className="mt-3 text-[10.5px] font-mono uppercase tracking-wider text-text-dim">
        Progress to Level {level + 1}
      </div>

      <div className="mt-1.5 flex gap-0.5">
        {[1, 2, 3, 4, 5].map(i => (
          <div key={i} className="flex-1">
            <div className="h-1.5 rounded-sm" style={{
              background: i <= level ? "#10B981" : "#1F2937",
              opacity: i === level ? 0.5 : 1,
            }} />
          </div>
        ))}
      </div>
      <div className="mt-1 flex justify-between text-[9.5px] font-mono text-text-dim">
        <span>L1 Init</span><span>L2</span><span>L3</span><span>L4</span><span>L5 Opt</span>
      </div>

      <div className="mt-3 grid grid-cols-2 gap-1.5 text-[11px] font-mono">
        <div className="rounded border border-surface-border bg-canvas px-2 py-1.5">
          <div className="text-[9.5px] uppercase tracking-wider text-text-dim">Score</div>
          <div className="font-mono text-[14px] font-semibold text-white">{formatPct(pct)}<span className="text-[10px] text-text-dim">%</span></div>
        </div>
        <div className="rounded border border-surface-border bg-canvas px-2 py-1.5">
          <div className="text-[9.5px] uppercase tracking-wider text-text-dim">Next Level</div>
          <div className="font-mono text-[14px] font-semibold text-white">{data?.progress_to_next != null ? `${Math.round(data.progress_to_next)}%` : "—"}</div>
        </div>
      </div>
    </Card>
  )
}

// ── Top Risks ───────────────────────────────────────────────────

function TopRisks({ modules }: { modules: ModuleScore[] }) {
  const risks = useMemo(() => {
    return modules
      .filter(m => m.score != null && m.score < 80)
      .sort((a, b) => (a.score ?? 100) - (b.score ?? 100))
      .slice(0, 5)
      .map((m, i) => ({
        rank: i + 1,
        title: `${m.module.charAt(0).toUpperCase() + m.module.slice(1)} — ${m.risk_level || "Unknown"} Risk`,
        severity: (m.risk_level || "medium").toLowerCase(),
        module: m.module,
        score: m.score,
        findings: m.findings_count,
      }))
  }, [modules])

  if (risks.length === 0) {
    return (
      <Card title="Top Risks" className="col-span-2" action={
        <span className="text-[10.5px] font-mono text-text-dim">no risks identified</span>
      }>
        <div className="flex items-center justify-center h-20 text-[13px] text-text-muted">
          <ShieldAlert size={16} className="mr-2 text-sev-ok" /> No significant risks detected
        </div>
      </Card>
    )
  }

  return (
    <Card title="Top Risks" className="col-span-2" action={
      <button className="flex items-center gap-1 text-[11px] font-mono text-sev-ok hover:text-sev-ok/80">
        View all <ArrowUpRight size={12} />
      </button>
    }>
      <div className="space-y-1.5">
        {risks.map(r => {
          const color = severityColor(r.severity)
          const priority = r.severity === "critical" || r.severity === "high" ? "P1" : r.severity === "medium" ? "P2" : "P3"
          const prioColor = priority === "P1" ? "#EF4444" : priority === "P2" ? "#FACC15" : "#6B7280"
          return (
            <div key={r.rank} className="grid grid-cols-[28px_1fr_auto] items-start gap-2.5 rounded border border-surface-border bg-canvas p-2">
              <div className="flex h-7 w-7 items-center justify-center rounded border font-mono text-[11px] font-semibold"
                style={{ borderColor: `${color}55`, background: `${color}15`, color }}>
                {r.rank}
              </div>
              <div className="min-w-0">
                <div className="flex items-center gap-1.5 flex-wrap">
                  <span className="text-[12px] text-white">{r.title}</span>
                  <span className="font-mono text-[9.5px] uppercase tracking-wider px-1.5 py-0.5 rounded"
                    style={{ color, border: `1px solid ${color}55`, background: `${color}15` }}>
                    {r.severity}
                  </span>
                  <span className="font-mono text-[9.5px] px-1.5 py-0.5 rounded border border-surface-border bg-surface text-text-muted">
                    {r.module}
                  </span>
                  <span className="font-mono text-[9.5px] px-1.5 py-0.5 rounded border"
                    style={{ color: prioColor, borderColor: `${prioColor}55`, background: `${prioColor}15` }}>
                    {priority}
                  </span>
                </div>
                <div className="mt-0.5 text-[10.5px] text-text-muted font-mono">
                  Score: {r.score != null ? r.score : "N/A"} · {r.findings} finding{r.findings !== 1 ? "s" : ""}
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </Card>
  )
}

// ── Attack Surface Preview ──────────────────────────────────────

function AttackSurfacePreview({ modules }: { modules: ModuleScore[] }) {
  const healthy = modules.filter(m => (m.score ?? 0) >= 80).length
  const warnings = modules.filter(m => (m.score ?? 0) >= 50 && (m.score ?? 0) < 80).length
  const criticals = modules.filter(m => (m.score ?? 0) < 50).length
  const total = modules.length

  const nodes = [
    { id: "org", label: "ESPAP", x: 150, y: 22, status: "healthy", Icon: ShieldAlert },
    ...modules.map((m, i) => {
      const positions = [
        { x: 150, y: 70 },
        { x: 100, y: 130 },
        { x: 200, y: 130 },
        { x: 50, y: 180 },
        { x: 250, y: 180 },
      ]
      const pos = positions[i] || { x: 150, y: 130 }
      const s = m.score ?? 0
      const status = s >= 80 ? "healthy" : s >= 50 ? "warning" : "critical"
      const iconMap: Record<string, React.ElementType> = { web: Globe, ssl: Lock, email: Mail, dns: Network, cloud: Cloud }
      return { id: m.module, label: m.module, x: pos.x, y: pos.y, status, Icon: iconMap[m.module] || Server }
    }),
  ]
  const edges: [string, string][] = nodes.slice(1).map(n => ["org", n.id])

  const statusColors: Record<string, string> = { critical: "#EF4444", warning: "#FACC15", healthy: "#10B981" }
  const nodeMap = Object.fromEntries(nodes.map(n => [n.id, n]))

  return (
    <Card title="Module Topology" className="col-span-2" action={
      <span className="text-[10.5px] font-mono text-text-dim">{total} modules</span>
    }>
      <div className="relative h-[210px] rounded border border-surface-border bg-canvas overflow-hidden">
        <svg className="absolute inset-0" viewBox="0 0 300 210" width="100%" height="100%">
          <defs>
            <pattern id="mgrid" width="20" height="20" patternUnits="userSpaceOnUse">
              <path d="M 20 0 L 0 0 0 20" fill="none" stroke="#1F2937" strokeWidth="0.4" />
            </pattern>
          </defs>
          <rect width="300" height="210" fill="url(#mgrid)" />
          {edges.map(([a, b], i) => {
            const A = nodeMap[a], B = nodeMap[b]
            const color = A.status === "critical" || B.status === "critical" ? "#EF444455" :
              A.status === "warning" || B.status === "warning" ? "#FACC1555" : "#10B98155"
            return <line key={i} x1={A.x} y1={A.y} x2={B.x} y2={B.y} stroke={color} strokeWidth="1" strokeDasharray="2 2" />
          })}
        </svg>
        {nodes.map(n => {
          const c = statusColors[n.status]
          return (
            <div key={n.id} className="absolute flex flex-col items-center -translate-x-1/2 -translate-y-1/2"
              style={{ left: `${(n.x / 300) * 100}%`, top: `${(n.y / 210) * 100}%` }}>
              <div className="flex h-6 w-6 items-center justify-center rounded-full border bg-surface"
                style={{ borderColor: c, boxShadow: `0 0 8px 0 ${c}55` }}>
                <n.Icon size={11} style={{ color: c }} />
              </div>
              <div className="mt-0.5 text-[9px] font-mono text-text-muted whitespace-nowrap">{n.label}</div>
            </div>
          )
        })}
      </div>
      <div className="mt-2 grid grid-cols-3 gap-1.5 text-[10.5px] font-mono">
        <div className="rounded border border-surface-border bg-canvas px-2 py-1.5 flex items-center justify-between">
          <span className="text-text-dim">Total</span>
          <span className="text-white font-semibold">{total}</span>
        </div>
        <div className="rounded border border-surface-border bg-canvas px-2 py-1.5 flex items-center justify-between">
          <span className="text-text-dim">Critical</span>
          <span className="text-sev-critical font-semibold">{criticals}</span>
        </div>
        <div className="rounded border border-surface-border bg-canvas px-2 py-1.5 flex items-center justify-between">
          <span className="text-text-dim">Warning</span>
          <span className="text-[#FACC15] font-semibold">{warnings}</span>
        </div>
      </div>
    </Card>
  )
}

// ── Trend Widget ────────────────────────────────────────────────

function TrendWidget({ trends }: { trends: TrendData[] }) {
  if (trends.length < 2) {
    return (
      <Card title="Score History" className="col-span-1" action={<span className="font-mono text-[10.5px] text-text-dim">last 30 days</span>}>
        <div className="flex items-center justify-center h-24 text-[13px] text-text-muted">Not enough data yet</div>
      </Card>
    )
  }

  const data = trends.slice(-30)
  const first = data[0].score ?? 0
  const last = data[data.length - 1].score ?? 0
  const delta = last - first
  const improvementPct = first > 0 ? Math.round((delta / first) * 100) : 0
  const w = 280, h = 80, pad = 4
  const scores = data.map(d => d.score ?? 0)
  const min = Math.min(...scores) - 2
  const max = Math.max(...scores) + 2
  const pts = data.map((d, i) => {
    const x = pad + (i * (w - pad * 2)) / (data.length - 1)
    const y = pad + (1 - ((d.score ?? 0) - min) / (max - min)) * (h - pad * 2)
    return `${x},${y}`
  }).join(" ")
  const areaPts = `${pad},${h - pad} ${pts} ${w - pad},${h - pad}`

  return (
    <Card title="Score History" className="col-span-1" action={
      <span className="font-mono text-[10.5px] text-text-dim">last 30 records</span>
    }>
      <div className="flex items-baseline gap-2">
        <span className="font-mono text-[24px] font-semibold text-white">{last}</span>
        <span className={`font-mono text-[11px] flex items-center gap-0.5 ${delta >= 0 ? "text-sev-ok" : "text-sev-critical"}`}>
          <TrendingUp size={11} className={delta < 0 ? "rotate-180" : ""} /> {delta > 0 ? "+" : ""}{Math.round(delta)}
        </span>
        <span className="font-mono text-[10.5px] text-text-dim">({Math.abs(improvementPct)}% change)</span>
      </div>
      <div className="mt-2">
        <svg viewBox={`0 0 ${w} ${h}`} width="100%" height="80">
          <defs>
            <linearGradient id="trendFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#10B981" stopOpacity="0.25" />
              <stop offset="100%" stopColor="#10B981" stopOpacity="0" />
            </linearGradient>
          </defs>
          <polygon points={areaPts} fill="url(#trendFill)" />
          <polyline points={pts} fill="none" stroke="#10B981" strokeWidth="1.5" />
          <circle cx={w - pad} cy={Number(pts.split(" ").pop()!.split(",")[1])} r="2.5" fill="#10B981" />
        </svg>
      </div>
      <div className="mt-1 flex items-center justify-between text-[10px] font-mono text-text-dim">
        <span>{data[0]?.score ?? 0}</span>
        <span>{last}</span>
      </div>
    </Card>
  )
}

// ── Recommendations ─────────────────────────────────────────────

function RecommendationsSection({ data }: { data: Recommendation[] | null }) {
  const recs = data?.slice(0, 5) || []

  if (recs.length === 0) {
    return (
      <Card title="Recommendations" className="col-span-3" action={
        <span className="text-[10.5px] font-mono text-text-dim">no pending recommendations</span>
      }>
        <div className="flex items-center justify-center h-16 text-[13px] text-text-muted">All clear — no recommendations at this time</div>
      </Card>
    )
  }

  return (
    <Card title="Recommendations" className="col-span-3" action={
      <span className="text-[10.5px] font-mono text-text-dim">top risk-reduction actions</span>
    }>
      <div className="space-y-1.5">
        {recs.map(r => {
          const prioColor = r.priority_rank <= 2 ? "#EF4444" : r.priority_rank <= 4 ? "#FACC15" : "#6B7280"
          const prio = r.priority_rank <= 2 ? "P1" : r.priority_rank <= 4 ? "P2" : "P3"
          return (
            <div key={r.priority_rank} className="grid grid-cols-[24px_1fr_auto_auto] items-center gap-2.5 rounded border border-surface-border bg-canvas px-2.5 py-2">
              <span className="font-mono text-[11px] text-text-dim">{r.priority_rank.toString().padStart(2, "0")}</span>
              <div className="min-w-0">
                <div className="text-[12px] text-white">{r.title}</div>
                <div className="mt-0.5 flex items-center gap-2 text-[10px] font-mono text-text-dim">
                  <span className="flex items-center gap-1"><Server size={9} /> {r.module}</span>
                  <span className="text-surface-border">·</span>
                  <span className="flex items-center gap-1"><Zap size={9} className="text-sev-ok" /> {r.risk_reduction}</span>
                </div>
              </div>
              <span className="font-mono text-[9.5px] px-1.5 py-0.5 rounded border"
                style={{ color: prioColor, borderColor: `${prioColor}55`, background: `${prioColor}15` }}>
                {prio}
              </span>
            </div>
          )
        })}
      </div>
    </Card>
  )
}

// ── Scanner Health ──────────────────────────────────────────────

function ScannerHealth({ modules }: { modules: ModuleScore[] }) {
  const STATUS_COLOR: Record<string, string> = { completed: "#10B981", failed: "#EF4444", partial: "#FACC15", not_assessed: "#6B7280" }
  return (
    <Card title="Scanner Health" className="col-span-2" action={
      <span className="flex items-center gap-1 text-[10.5px] font-mono text-text-dim">
        <span className="h-1.5 w-1.5 rounded-full bg-sev-ok animate-pulse" /> Live
      </span>
    }>
      <div className="space-y-1.5">
        {modules.map(mod => {
          const cfg = LAYER_CONFIG[mod.module]
          if (!cfg) return null
          const Icon = cfg.Icon
          const status = mod.status || "not_assessed"
          const c = STATUS_COLOR[status] || "#6B7280"
          return (
            <div key={mod.module} className="grid grid-cols-[auto_1fr_auto_auto] items-center gap-2.5 rounded border border-surface-border bg-canvas px-2.5 py-1.5">
              <span className="h-2 w-2 rounded-full" style={{ background: c, boxShadow: `0 0 6px 0 ${c}80` }} />
              <div className="flex items-center gap-1.5 text-[12px] text-white">
                <Icon size={11} className="text-text-dim" />
                {cfg.name}
              </div>
              <span className="font-mono text-[10.5px] text-text-dim capitalize">{status.replace("_", " ")}</span>
              <span className="font-mono text-[10.5px] text-text-muted">
                {mod.findings_count || 0} <span className="text-text-dim">findings</span>
              </span>
            </div>
          )
        })}
      </div>
    </Card>
  )
}

// ── Heatmap ─────────────────────────────────────────────────────

function Heatmap({ data }: { data: RiskHeatmap[] }) {
  const categories = ["Web", "SSL", "Email", "DNS", "Cloud"]
  const sevs = ["Critical", "High", "Medium", "Low"]
  const sevKeys = ["critical", "high", "medium", "low"]
  const colColors = ["#EF4444", "#F97316", "#FACC15", "#3B82F6"]

  const matrix = categories.map(cat => {
    const row = data.find(h => h.category.toLowerCase() === cat.toLowerCase())
    return sevKeys.map(k => row ? (row as any)[k] || 0 : 0)
  })

  const maxVal = Math.max(...matrix.flat(), 1)
  const weight = [4, 3, 2, 1]

  return (
    <Card title="Risk Heatmap" className="col-span-5" action={
      <span className="text-[10.5px] font-mono text-text-dim">severity by module</span>
    }>
      <table className="w-full text-[12px] font-mono">
        <thead>
          <tr className="text-[10.5px] uppercase tracking-wider text-text-dim">
            <th className="text-left font-normal py-1.5 w-28">Module</th>
            {sevs.map((s, i) => (
              <th key={s} className="text-center font-normal py-1.5 px-2" style={{ color: colColors[i] }}>{s}</th>
            ))}
            <th className="text-center font-normal py-1.5 text-text-muted">Σ</th>
          </tr>
        </thead>
        <tbody>
          {categories.map((cat, row) => {
            const cells = matrix[row]
            const rowSum = cells.reduce((a, b) => a + b, 0)
            return (
              <tr key={cat} className="border-t border-surface-border">
                <td className="py-1.5 text-[11.5px] font-mono text-text-muted">{cat}</td>
                {cells.map((v, col) => {
                  const intensity = (v * weight[col]) / (maxVal * 4)
                  const bg = `${colColors[col]}${Math.min(Math.round(intensity * 200), 200).toString(16).padStart(2, "0")}`
                  return (
                    <td key={col} className="p-1">
                      <div className="h-10 w-full flex items-center justify-center rounded text-white text-[12px] font-medium"
                        style={{ background: bg }}>
                        {v}
                      </div>
                    </td>
                  )
                })}
                <td className="text-center text-text-muted py-1.5">{rowSum}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </Card>
  )
}

// ── Page ────────────────────────────────────────────────────────

export default function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null)
  const [compliance, setCompliance] = useState<ComplianceData | null>(null)
  const [recommendations, setRecommendations] = useState<Recommendation[] | null>(null)
  const [maturity, setMaturity] = useState<MaturityData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")

  const fetchData = async () => {
    setLoading(true)
    setError("")
    try {
      const [overviewRes, modulesRes, trendsRes, heatmapRes, scansRes] = await Promise.all([
        dashboardApi.overview(),
        dashboardApi.modules(),
        dashboardApi.trends(90),
        dashboardApi.heatmap(),
        scansApi.list(0, 1),
      ])

      const overview = overviewRes.data
      const modules = modulesRes.data.modules || []
      const trends = trendsRes.data.trends || []
      const heatmap = heatmapRes.data.heatmap || []
      const scans = scansRes.data?.scans || []
      const latestScan = scans.length > 0 ? scans[0] : null

      setData({ overview, modules, trends, heatmap, recent_scans: scans })

      // Fetch executive data if we have a scan ID
      if (latestScan?.id) {
        const [compRes, recsRes, matRes] = await Promise.all([
          executiveApi.compliance(latestScan.id),
          executiveApi.recommendations(latestScan.id),
          executiveApi.maturity(latestScan.id),
        ])
        setCompliance(compRes.data)
        setRecommendations(recsRes.data)
        setMaturity(matRes.data)
      }
    } catch (err: any) {
      setError(err?.response?.data?.message || err?.message || "Failed to load dashboard.")
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchData() }, [])

  if (loading) {
    return (
      <div className="min-h-full flex items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 border-4 border-sev-ok border-t-transparent rounded-full animate-spin" />
          <p className="text-text-muted text-sm">Loading dashboard…</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="min-h-full flex items-center justify-center">
        <div className="rounded border border-surface-border bg-surface p-8 text-center max-w-md">
          <AlertTriangle className="w-12 h-12 text-sev-critical mx-auto mb-4" />
          <p className="text-sev-critical mb-4">{error}</p>
          <button onClick={fetchData}
            className="inline-flex items-center gap-2 px-4 py-2 bg-sev-ok hover:bg-sev-ok/80 text-white rounded transition-colors text-sm">
            <RefreshCw className="w-4 h-4" /> Retry
          </button>
        </div>
      </div>
    )
  }

  if (!data) return null

  const { overview, modules, trends, heatmap } = data

  return (
    <div className="space-y-2">
      <Strip overview={overview} />
      <QuickStats overview={overview} />
      <div className="grid grid-cols-5 gap-2">
        <Gauge overview={overview} modules={modules} />
        <ComplianceCoverage data={compliance} />
        <MaturityCard data={maturity} overview={overview} />
      </div>
      <div className="grid grid-cols-5 gap-2">
        <TopRisks modules={modules} />
        <AttackSurfacePreview modules={modules} />
        <TrendWidget trends={trends} />
      </div>
      <div className="grid grid-cols-5 gap-2">
        <RecommendationsSection data={recommendations} />
        <ScannerHealth modules={modules} />
      </div>
      <Heatmap data={heatmap} />
    </div>
  )
}