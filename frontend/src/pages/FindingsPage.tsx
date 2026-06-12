import { useState, useEffect, useMemo, useCallback } from "react"
import {
  ShieldAlert, Search, AlertTriangle, RefreshCw,
  X, FileCode2, Target, GitPullRequest, Calendar,
} from "lucide-react"
import { findingsApi } from "@/lib/api"
import type { ScanFinding } from "@/types"
import { motion, AnimatePresence } from "framer-motion"

function sevColor(s: string) {
  const map: Record<string, string> = { critical: "#EF4444", high: "#F97316", medium: "#FACC15", low: "#3B82F6", info: "#6B7280" }
  return map[s.toLowerCase()] || "#6B7280"
}

function sevBg(s: string) {
  const map: Record<string, string> = {
    critical: "rgba(239,68,68,0.12)", high: "rgba(249,115,22,0.12)",
    medium: "rgba(250,204,21,0.10)", low: "rgba(59,130,246,0.10)", info: "rgba(107,114,128,0.10)",
  }
  return map[s.toLowerCase()] || "rgba(107,114,128,0.10)"
}

function SeverityBadge({ sev }: { sev: string }) {
  const color = sevColor(sev)
  return (
    <span className="inline-flex items-center gap-1.5 rounded px-2 py-0.5 text-[11px] font-mono uppercase tracking-wider"
      style={{ background: sevBg(sev), color, border: `1px solid ${color}40` }}>
      <span className="h-1.5 w-1.5 rounded-full" style={{ background: color }} />{sev}
    </span>
  )
}

function StatusBadge({ passed, isPassed }: { passed: boolean | null | undefined; isPassed?: boolean }) {
  const ok = passed ?? isPassed ?? false
  return (
    <span className={`inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] font-mono uppercase tracking-wider border ${
      ok ? "text-sev-ok border-sev-ok/60 bg-sev-ok/10" : "text-sev-critical border-sev-critical/60 bg-sev-critical/10"
    }`}>
      <span className={`h-1 w-1 rounded-full ${ok ? "bg-sev-ok" : "bg-sev-critical"}`} />
      {ok ? "Pass" : "Fail"}
    </span>
  )
}

const SEVERITIES = ["all", "critical", "high", "medium", "low", "info"]

export default function FindingsPage() {
  const [sev, setSev] = useState("all")
  const [cat, setCat] = useState("all")
  const [q, setQ] = useState("")
  const [finding, setFinding] = useState<ScanFinding | null>(null)
  const [findings, setFindings] = useState<ScanFinding[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const [counts, setCounts] = useState<Record<string, number>>({ all: 0, critical: 0, high: 0, medium: 0, low: 0, info: 0 })

  const fetchFindings = useCallback(async (searchTerm?: string) => {
    setLoading(true)
    setError("")
    try {
      const params: any = {}
      if (sev !== "all") params.severity = sev
      if (cat !== "all") params.category = cat
      if (searchTerm) params.search = searchTerm
      const res = await findingsApi.all(params)
      const data = res.data || {}
      setFindings(data.findings || [])
      setCounts({
        all: data.total ?? 0,
        critical: data.critical ?? 0,
        high: data.high ?? 0,
        medium: data.medium ?? 0,
        low: data.low ?? 0,
        info: data.info ?? 0,
      })
    } catch (err: any) {
      setError(err?.response?.data?.message || err?.message || "Failed to load findings.")
    } finally {
      setLoading(false)
    }
  }, [sev, cat])

  useEffect(() => { fetchFindings(q) }, [fetchFindings])

  const categories = useMemo(() => {
    const set = new Set<string>()
    findings.forEach(f => { if (f.category) set.add(f.category) })
    return ["all", ...Array.from(set).sort()]
  }, [findings])

  const rows = useMemo(() => {
    let f = findings
    if (sev !== "all") f = f.filter(x => x.severity?.toLowerCase() === sev)
    if (cat !== "all") f = f.filter(x => x.category?.toLowerCase() === cat.toLowerCase())
    if (q) f = f.filter(x => x.title?.toLowerCase().includes(q.toLowerCase())
      || (x.scan_target || "").toLowerCase().includes(q.toLowerCase())
      || (x.module || "").toLowerCase().includes(q.toLowerCase()))
    return f
  }, [sev, cat, q, findings])

  const handleSearch = useCallback(() => {
    fetchFindings(q)
  }, [q, fetchFindings])

  if (loading && findings.length === 0) {
    return (
      <div className="min-h-full flex items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 border-4 border-sev-ok border-t-transparent rounded-full animate-spin" />
          <p className="text-text-muted text-sm">Loading findings…</p>
        </div>
      </div>
    )
  }

  if (error && findings.length === 0) {
    return (
      <div className="min-h-full flex items-center justify-center">
        <div className="rounded border border-surface-border bg-surface p-8 text-center max-w-md">
          <AlertTriangle className="w-12 h-12 text-sev-critical mx-auto mb-4" />
          <p className="text-sev-critical mb-4">{error}</p>
          <button onClick={() => fetchFindings()}
            className="inline-flex items-center gap-2 px-4 py-2 bg-sev-ok hover:bg-sev-ok/80 text-white rounded transition-colors text-sm">
            <RefreshCw className="w-4 h-4" /> Retry
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-3">
      <div className="grid grid-cols-3 sm:grid-cols-6 gap-3">
        {SEVERITIES.map(s => (
          <button key={s} onClick={() => setSev(s)}
            className={`rounded border px-3 py-2 text-left transition-colors ${
              sev === s ? "border-white/40 bg-surface" : "border-surface-border bg-surface hover:border-[#2d3a52]"
            }`}>
            <div className="text-[10.5px] font-mono uppercase tracking-wider text-text-dim">
              {s === "all" ? "All" : s}
            </div>
            <div className="mt-0.5 font-mono text-[18px] font-semibold" style={{
              color: s === "all" ? "#F9FAFB" : sevColor(s)
            }}>{counts[s] ?? 0}</div>
          </button>
        ))}
      </div>

      <div className="rounded border border-surface-border bg-surface">
        <div className="flex items-center justify-between border-b border-surface-border px-4 h-10">
          <div className="flex items-center gap-2">
            <span className="h-1 w-1 rounded-full bg-sev-ok" />
            <span className="text-[12.5px] font-medium text-white tracking-tight">Findings · {rows.length} items</span>
          </div>
          <div className="flex items-center gap-2">
            <select value={cat} onChange={e => setCat(e.target.value)}
              className="h-7 rounded border border-surface-border bg-canvas px-2 text-[11.5px] text-white focus:outline-none">
              {categories.map(c => (
                <option key={c} value={c}>{c === "all" ? "All Categories" : c}</option>
              ))}
            </select>
            <div className="flex h-7 items-center gap-1.5 rounded border border-surface-border bg-canvas px-2">
              <Search size={12} className="text-text-dim" />
              <input value={q} onChange={e => setQ(e.target.value)} onKeyDown={e => { if (e.key === "Enter") handleSearch() }}
                placeholder="Search title, target, module…"
                className="h-full bg-transparent text-[11.5px] text-white placeholder:text-text-dim focus:outline-none w-[140px] lg:w-[200px]" />
            </div>
          </div>
        </div>

        <div className="p-4 overflow-x-auto">
          {loading ? (
            <div className="flex items-center justify-center h-20 gap-2 text-[13px] text-text-muted">
              <div className="w-4 h-4 border-2 border-sev-ok border-t-transparent rounded-full animate-spin" />
              Loading…
            </div>
          ) : rows.length === 0 ? (
            <div className="flex items-center justify-center h-20 text-[13px] text-text-muted">
              <ShieldAlert size={16} className="mr-2 text-sev-ok" />
              {q || cat !== "all" || sev !== "all" ? "No findings match your criteria" : "No findings yet. Run a scan to get started."}
            </div>
          ) : (
            <table className="w-full text-[12px]">
              <thead>
                <tr className="text-[10.5px] uppercase tracking-wider text-text-dim">
                  <th className="text-left font-normal py-2.5 px-2 w-[90px]">Severity</th>
                  <th className="text-left font-normal py-2.5 px-2 min-w-[180px]">Title</th>
                  <th className="text-left font-normal py-2.5 px-2 hidden sm:table-cell w-[100px]">Module</th>
                  <th className="text-left font-normal py-2.5 px-2 hidden md:table-cell w-[120px]">Target</th>
                  <th className="text-left font-normal py-2.5 px-2 hidden lg:table-cell w-[80px]">Status</th>
                  <th className="text-left font-normal py-2.5 px-2 hidden xl:table-cell w-[100px]">Created</th>
                  <th className="text-left font-normal py-2.5 px-2 hidden 2xl:table-cell min-w-[150px]">Remediation</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((f, i) => (
                  <tr key={f.id || i} onClick={() => setFinding(f)}
                    className="border-t border-surface-border row-hover cursor-pointer">
                    <td className="py-2.5 px-2"><SeverityBadge sev={f.severity} /></td>
                    <td className="py-2.5 px-2">
                      <span className="text-white text-[12.5px]">{f.title}</span>
                      {f.cve_id && <span className="ml-2 font-mono text-[10.5px] text-sev-critical">{f.cve_id}</span>}
                    </td>
                    <td className="py-2.5 px-2 text-text-muted hidden sm:table-cell font-mono text-[11px]">{f.module || "—"}</td>
                    <td className="py-2.5 px-2 text-text-muted hidden md:table-cell font-mono text-[11px] truncate max-w-[120px]">{f.scan_target || "—"}</td>
                    <td className="py-2.5 px-2 hidden lg:table-cell"><StatusBadge passed={f.is_passed} /></td>
                    <td className="py-2.5 px-2 text-text-muted hidden xl:table-cell font-mono text-[11px]">
                      {f.created_at ? new Date(f.created_at).toLocaleDateString() : "—"}
                    </td>
                    <td className="py-2.5 px-2 text-text-muted hidden 2xl:table-cell truncate max-w-[150px]">{f.remediation || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      <AnimatePresence>
        {finding && (
          <>
            <motion.div key="backdrop" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
              className="fixed inset-0 z-40 bg-black/40" onClick={() => setFinding(null)} />
            <motion.aside key="drawer" initial={{ x: "100%" }} animate={{ x: 0 }} exit={{ x: "100%" }}
              transition={{ type: "tween", duration: 0.22, ease: "easeOut" }}
              className="fixed right-0 top-0 bottom-0 z-50 w-full max-w-[560px] border-l border-surface-border bg-canvas flex flex-col">
              <div className="border-b border-surface-border px-5 py-4">
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-2">
                    <SeverityBadge sev={finding.severity} />
                    <span className="font-mono text-[11px] text-text-dim">{finding.category || "Finding"}</span>
                  </div>
                  <button onClick={() => setFinding(null)} className="text-text-muted hover:text-white p-1">
                    <X size={16} />
                  </button>
                </div>
                <h2 className="mt-3 text-[17px] font-semibold text-white leading-tight">{finding.title}</h2>
                <div className="mt-4 grid grid-cols-3 gap-2">
                  <HeaderStat label="CVSS" value={finding.cvss_score?.toFixed(1) ?? "N/A"} suffix="/10"
                    color={sevColor(finding.severity)} big />
                  <HeaderStat label="Module" value={finding.module || "—"} color="#3B82F6" mono />
                  <HeaderStat label="Target" value={finding.scan_target || "—"} color="#9CA3AF" mono />
                </div>
              </div>
              <div className="flex-1 overflow-y-auto p-5 space-y-4">
                <DetailBlock title="Description" icon={<ShieldAlert size={13} className="text-sev-critical" />}>
                  <div className="text-[11.5px] leading-relaxed text-[#D1D5DB]">{finding.description || "No description available."}</div>
                </DetailBlock>
                <DetailBlock title="Remediation" icon={<GitPullRequest size={13} className="text-sev-ok" />}>
                  <div className="text-[11.5px] leading-relaxed text-[#D1D5DB]">{finding.remediation || "No remediation available."}</div>
                </DetailBlock>
                {finding.compliance_mappings && Object.keys(finding.compliance_mappings).length > 0 && (
                  <div className="rounded border border-surface-border bg-surface">
                    <div className="flex items-center gap-2 border-b border-surface-border px-3 h-9">
                      <FileCode2 size={13} className="text-text-muted" />
                      <span className="text-[12px] font-medium text-white">Compliance Mappings</span>
                    </div>
                    <div className="p-3 space-y-1.5">
                      {Object.entries(finding.compliance_mappings).map(([fw, ids]) => (
                        <div key={fw} className="flex items-center justify-between rounded border border-surface-border bg-canvas px-2.5 py-1.5 text-[11.5px] font-mono">
                          <div className="flex items-center gap-2">
                            <Target size={11} className="text-sev-ok" />
                            <span className="text-text-muted">{fw}</span>
                            <span className="text-white">{(ids as string[]).join(", ")}</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
              <div className="border-t border-surface-border p-3 flex gap-2">
                <button className="flex-1 rounded border border-surface-border bg-surface text-[12px] text-white py-2 hover:bg-[#152033]">
                  Assign to engineer
                </button>
                <button className="flex-1 rounded border border-sev-ok/60 bg-sev-ok/10 text-[12px] text-sev-ok py-2 hover:bg-sev-ok/20">
                  Create ticket
                </button>
              </div>
            </motion.aside>
          </>
        )}
      </AnimatePresence>
    </div>
  )
}

function HeaderStat({ label, value, suffix, color, mono, big }: {
  label: string; value: string; suffix?: string; color: string; mono?: boolean; big?: boolean
}) {
  return (
    <div className="rounded border border-surface-border bg-surface p-2">
      <div className="text-[10px] font-mono uppercase tracking-wider text-text-dim">{label}</div>
      <div className={`mt-0.5 ${big ? "text-[22px]" : "text-[13px]"} ${mono ? "font-mono" : ""} font-semibold`} style={{ color }}>
        {value}{suffix && <span className="text-[11px] text-text-dim ml-0.5">{suffix}</span>}
      </div>
    </div>
  )
}

function DetailBlock({ title, icon, children }: {
  title: string; icon: React.ReactNode; children: React.ReactNode
}) {
  return (
    <div className="rounded border border-surface-border bg-surface">
      <div className="flex items-center gap-2 border-b border-surface-border px-3 h-9">
        {icon}
        <span className="text-[12px] font-medium text-white">{title}</span>
      </div>
      <div className="p-3 bg-[#050913]">{children}</div>
    </div>
  )
}
