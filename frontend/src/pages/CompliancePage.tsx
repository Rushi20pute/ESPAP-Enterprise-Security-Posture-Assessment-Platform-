import { useState, useEffect } from "react"
import { CheckCircle2, XCircle, AlertTriangle, RefreshCw, Shield, Minus, ArrowUpRight, AlertCircle } from "lucide-react"
import { scansApi, executiveApi } from "@/lib/api"

const FW_DISPLAY: Record<string, { short: string; color: string; icon: string }> = {
  "NIST CSF": { short: "NIST CSF", color: "#3B82F6", icon: "N" },
  "CIS Controls": { short: "CIS v8", color: "#10B981", icon: "C" },
  "OWASP Top 10": { short: "OWASP", color: "#F97316", icon: "O" },
  "ISO/IEC 27001": { short: "ISO 27001", color: "#FACC15", icon: "I" },
}

function cn(...classes: (string | false | null | undefined)[]) {
  return classes.filter(Boolean).join(" ")
}

function statusColor(status: string): string {
  const map: Record<string, string> = {
    compliant: "#10B981",
    at_risk: "#F97316",
    non_compliant: "#EF4444",
    not_assessed: "#6B7280",
  }
  return map[status] || "#6B7280"
}

function severityColor(s: string): string {
  const map: Record<string, string> = { critical: "#EF4444", high: "#F97316", medium: "#FACC15", low: "#3B82F6", info: "#6B7280" }
  return map[s.toLowerCase()] || "#6B7280"
}

function formatPct(v: number | null | undefined): string {
  if (v === null || v === undefined) return "N/A"
  return `${Math.round(v)}`
}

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

function StatusBadge({ status }: { status: string }) {
  const color = statusColor(status)
  const label = status.replace(/_/g, " ")
  return (
    <span className="inline-flex items-center gap-1 font-mono text-[10px] rounded px-1.5 py-0.5 capitalize"
      style={{ color, border: `1px solid ${color}50`, background: `${color}15` }}>
      <span className="h-1.5 w-1.5 rounded-full" style={{ background: color }} />
      {label}
    </span>
  )
}

export default function CompliancePage() {
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const [frameworks, setFrameworks] = useState<Record<string, { name: string; status: string; passed: number; failed: number; total: number; coverage_pct: number }>>({})
  const [coverage, setCoverage] = useState<{ coverage_pct: number; controls_mapped: number; controls_passed: number } | null>(null)
  const [controlsMapped, setControlsMapped] = useState(0)
  const [controlsPassed, setControlsPassed] = useState(0)
  const [controlsMissing, setControlsMissing] = useState(0)
  const [findings, setFindings] = useState<any[]>([])
  const [summary, setSummary] = useState("")

  const fetchData = async () => {
    setLoading(true)
    setError("")
    try {
      const scansRes = await scansApi.list(0, 1)
      const scans = scansRes.data?.scans || []
      if (scans.length === 0) {
        setLoading(false)
        return
      }
      const scanId = scans[0].id
      const compRes = await executiveApi.compliance(scanId)
      const data = compRes.data
      setFrameworks(data.frameworks || {})
      setCoverage(data.coverage || null)
      setControlsMapped(data.controls_mapped ?? 0)
      setControlsPassed(data.controls_passed ?? 0)
      setControlsMissing(data.controls_missing ?? 0)
      setFindings(data.findings_mapped || [])
      setSummary(data.summary || "")
    } catch (err: any) {
      setError(err?.response?.data?.message || err?.message || "Failed to load compliance data.")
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
          <p className="text-text-muted text-sm">Loading compliance data…</p>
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

  const fwEntries = Object.entries(frameworks)
  const hasNoData = fwEntries.length === 0

  if (hasNoData) {
    return (
      <div className="min-h-full flex items-center justify-center">
        <div className="rounded border border-surface-border bg-surface p-8 text-center max-w-md">
          <Shield className="w-12 h-12 text-text-dim mx-auto mb-4" />
          <p className="text-text-muted mb-2">No compliance data available.</p>
          <p className="text-text-dim text-sm">Run a scan to see framework compliance mappings.</p>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-2">

      {/* Overall Compliance Summary */}
      <div className="grid grid-cols-5 gap-2">
        <Card title="Overall Compliance" className="col-span-2" action={
          <span className="font-mono text-[11px] rounded px-1.5 py-0.5"
            style={{
              color: statusColor(coverage?.coverage_pct != null && coverage.coverage_pct >= 80 ? "compliant" : coverage?.coverage_pct != null && coverage.coverage_pct >= 50 ? "at_risk" : "non_compliant"),
              border: `1px solid ${statusColor(coverage?.coverage_pct != null && coverage.coverage_pct >= 80 ? "compliant" : coverage?.coverage_pct != null && coverage.coverage_pct >= 50 ? "at_risk" : "non_compliant")}50`,
              background: `${statusColor(coverage?.coverage_pct != null && coverage.coverage_pct >= 80 ? "compliant" : coverage?.coverage_pct != null && coverage.coverage_pct >= 50 ? "at_risk" : "non_compliant")}15`,
            }}>
            {coverage?.coverage_pct != null ? `${formatPct(coverage.coverage_pct)}%` : "N/A"}
          </span>
        }>
          <div className="flex items-center gap-4">
            <div className="flex-1">
              <div className="text-[11px] text-text-muted mb-2">
                {summary || "Compliance posture across all mapped security frameworks."}
              </div>
              <div className="grid grid-cols-3 gap-2 text-center">
                <div className="rounded border border-surface-border bg-canvas px-2 py-1.5">
                  <div className="text-[9.5px] uppercase tracking-wider font-mono text-text-dim">Mapped</div>
                  <div className="font-mono text-[18px] font-semibold text-white">{controlsMapped}</div>
                </div>
                <div className="rounded border border-surface-border bg-canvas px-2 py-1.5">
                  <div className="text-[9.5px] uppercase tracking-wider font-mono text-text-dim">Passed</div>
                  <div className="font-mono text-[18px] font-semibold text-sev-ok">{controlsPassed}</div>
                </div>
                <div className="rounded border border-surface-border bg-canvas px-2 py-1.5">
                  <div className="text-[9.5px] uppercase tracking-wider font-mono text-text-dim">Missing</div>
                  <div className="font-mono text-[18px] font-semibold text-sev-critical">{controlsMissing}</div>
                </div>
              </div>
            </div>
          </div>
          <div className="mt-3 h-2 rounded-full bg-surface-border overflow-hidden">
            <div className="h-full rounded-full transition-all"
              style={{
                width: `${coverage?.coverage_pct || 0}%`,
                background: (coverage?.coverage_pct ?? 0) >= 80 ? "#10B981" : (coverage?.coverage_pct ?? 0) >= 50 ? "#F97316" : "#EF4444",
              }} />
          </div>
          <div className="mt-1 flex justify-between text-[10px] font-mono text-text-dim">
            <span>0%</span>
            <span>{coverage?.coverage_pct != null ? `${formatPct(coverage.coverage_pct)}% mapped` : "N/A"}</span>
            <span>100%</span>
          </div>
        </Card>

        {fwEntries.slice(0, 4).map(([key, fw]) => {
          const display = FW_DISPLAY[key] || { short: key, color: "#6B7280", icon: "?" }
          const pct = fw.coverage_pct || 0
          return (
            <div key={key} className="rounded border border-surface-border bg-surface p-4">
              <div className="flex items-center justify-between">
                <span className="text-[12px] font-semibold text-white">{display.short}</span>
                <StatusBadge status={fw.status || "not_assessed"} />
              </div>
              <div className="mt-3 flex items-center gap-3">
                <div className="relative flex h-14 w-14 items-center justify-center shrink-0">
                  <svg width={56} height={56} viewBox="0 0 56 56">
                    <circle cx="28" cy="28" r="23" stroke="#1F2937" strokeWidth="4" fill="none" />
                    <circle cx="28" cy="28" r="23" stroke={display.color} strokeWidth="4" fill="none"
                      strokeDasharray={`${(pct / 100) * 2 * Math.PI * 23} ${2 * Math.PI * 23 * (1 - pct / 100)}`}
                      strokeLinecap="round" transform="rotate(-90 28 28)" />
                    <text x="28" y="32" textAnchor="middle" fill="#F9FAFB" fontSize="11" fontFamily="ui-monospace,monospace" fontWeight="600">{formatPct(pct)}</text>
                  </svg>
                </div>
                <div className="flex-1 min-w-0">
                  <div className="text-[10.5px] font-mono uppercase tracking-wider text-text-dim">Coverage</div>
                  <div className="mt-1 h-1.5 rounded-full bg-surface-border overflow-hidden">
                    <div className="h-full rounded-full" style={{ width: `${pct}%`, background: display.color }} />
                  </div>
                  <div className="mt-1 grid grid-cols-3 gap-1 text-[10px] font-mono">
                    <span className="text-sev-ok">{fw.passed}<span className="text-text-dim"> pass</span></span>
                    <span className="text-sev-critical">{fw.failed}<span className="text-text-dim"> fail</span></span>
                    <span className="text-text-dim">{fw.total}<span className="text-text-dim"> tot</span></span>
                  </div>
                </div>
              </div>
            </div>
          )
        })}
      </div>

      {/* Detailed Findings Table */}
      <Card title="Compliance Findings" action={
        <span className="text-[10.5px] font-mono text-text-dim">{findings.length} finding{findings.length !== 1 ? "s" : ""}</span>
      }>
        {findings.length === 0 ? (
          <div className="flex items-center justify-center h-16 text-[13px] text-text-muted">
            <CheckCircle2 size={14} className="mr-2 text-sev-ok" /> All findings have compliance mappings
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-[12px] font-mono">
              <thead>
                <tr className="text-[10.5px] uppercase tracking-wider text-text-dim border-b border-surface-border">
                  <th className="text-left font-normal py-2 px-2">Finding</th>
                  <th className="text-left font-normal py-2 px-2">Severity</th>
                  <th className="text-left font-normal py-2 px-2">Module</th>
                  <th className="text-left font-normal py-2 px-2">Status</th>
                  <th className="text-left font-normal py-2 px-2">Compliance Mappings</th>
                </tr>
              </thead>
              <tbody>
                {findings.map(f => (
                  <tr key={f.finding_id} className="border-t border-surface-border row-hover">
                    <td className="py-2.5 px-2 text-white max-w-[200px] truncate" title={f.title}>
                      {f.title}
                    </td>
                    <td className="py-2.5 px-2">
                      <span className="font-mono text-[10px] uppercase px-1.5 py-0.5 rounded"
                        style={{
                          color: severityColor(f.severity),
                          border: `1px solid ${severityColor(f.severity)}50`,
                          background: `${severityColor(f.severity)}15`,
                        }}>
                        {f.severity}
                      </span>
                    </td>
                    <td className="py-2.5 px-2 text-text-muted">{f.module}</td>
                    <td className="py-2.5 px-2">
                      {f.is_passed ? (
                        <span className="flex items-center gap-1 text-sev-ok">
                          <CheckCircle2 size={11} /> Passed
                        </span>
                      ) : (
                        <span className="flex items-center gap-1 text-sev-critical">
                          <XCircle size={11} /> Failed
                        </span>
                      )}
                    </td>
                    <td className="py-2.5 px-2">
                      {f.mappings && Object.keys(f.mappings).length > 0 ? (
                        <div className="flex flex-wrap gap-1">
                          {Object.entries(f.mappings).map(([fwName, ctrls]: [string, any]) => (
                            <span key={fwName}
                              className="inline-flex items-center gap-1 text-[9.5px] font-mono px-1.5 py-0.5 rounded border border-surface-border bg-canvas text-text-muted">
                              {FW_DISPLAY[fwName]?.short || fwName}
                              <span className="text-text-dim">({(Array.isArray(ctrls) ? ctrls : []).length})</span>
                            </span>
                          ))}
                        </div>
                      ) : (
                        <span className="text-text-dim">—</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  )
}
