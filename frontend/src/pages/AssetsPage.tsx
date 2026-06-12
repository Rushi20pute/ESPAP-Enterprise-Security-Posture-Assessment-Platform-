import { useState, useEffect, useMemo } from "react"
import {
  Search, Filter, Trash2, Server, Globe, Network, Cloud,
  Shield, Boxes, ExternalLink, RefreshCw, AlertTriangle,
  X, SlidersHorizontal
} from "lucide-react"
import { assetsApi } from "@/lib/api"

const ASSET_TYPE_ICON: Record<string, React.ElementType> = {
  domain: Globe,
  ip: Network,
  subdomain: Server,
  cloud_account: Cloud,
  cloud: Cloud,
}

const ASSET_TYPE_OPTIONS = ["All", "None", "Domain", "IP", "Subdomain", "Cloud Account"] as const

const ENVIRONMENT_OPTIONS = ["All", "Production", "Development", "Staging"] as const

function severityColor(s: number | null | undefined): string {
  if (s === null || s === undefined) return "#6B7280"
  if (s >= 75) return "#EF4444"
  if (s >= 50) return "#F97316"
  if (s >= 30) return "#FACC15"
  return "#10B981"
}

function formatDate(d: string | null | undefined): string {
  if (!d) return "—"
  try {
    return new Intl.DateTimeFormat("en-US", {
      month: "short", day: "numeric", year: "numeric",
      hour: "2-digit", minute: "2-digit",
    }).format(new Date(d))
  } catch {
    return d
  }
}

function cn(...classes: (string | false | null | undefined)[]) {
  return classes.filter(Boolean).join(" ")
}

function Card({ title, action, children }: {
  title?: string; action?: React.ReactNode; children: React.ReactNode
}) {
  return (
    <div className="rounded border border-surface-border bg-surface">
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

function MiniStat({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div className="rounded border border-surface-border bg-surface px-4 py-3">
      <div className="text-[10.5px] font-mono uppercase tracking-wider text-text-dim">{label}</div>
      <div className="mt-1 flex items-baseline gap-2">
        <span className="font-mono text-xl font-semibold text-white">{value}</span>
        <span className="h-1.5 w-1.5 rounded-full" style={{ background: color }} />
      </div>
    </div>
  )
}

function CriticalityIndicator({ score }: { score: number | null | undefined }) {
  const s = score ?? 0
  if (s >= 75) {
    return <span className="font-mono text-[9.5px] uppercase tracking-wider px-1.5 py-0.5 rounded border border-sev-critical/60 bg-sev-critical/15 text-sev-critical">Critical</span>
  }
  if (s >= 50) {
    return <span className="font-mono text-[9.5px] uppercase tracking-wider px-1.5 py-0.5 rounded border border-orange-500/60 bg-orange-500/15 text-orange-400">High</span>
  }
  if (s >= 30) {
    return <span className="font-mono text-[9.5px] uppercase tracking-wider px-1.5 py-0.5 rounded border border-[#FACC15]/60 bg-[#FACC15]/15 text-[#FACC15]">Medium</span>
  }
  return <span className="font-mono text-[9.5px] uppercase tracking-wider px-1.5 py-0.5 rounded border border-sev-ok/60 bg-sev-ok/15 text-sev-ok">Low</span>
}

function StatusBadge({ status }: { status: string | null | undefined }) {
  const s = status || "unknown"
  const cfg: Record<string, { color: string; bg: string; border: string }> = {
    active: { color: "text-sev-ok", bg: "bg-sev-ok/10", border: "border-sev-ok/60" },
    inactive: { color: "text-text-dim", bg: "bg-surface-border/30", border: "border-surface-border" },
    unknown: { color: "text-text-muted", bg: "bg-surface-border/20", border: "border-surface-border" },
  }
  const c = cfg[s.toLowerCase()] || cfg.unknown
  return (
    <span className={`font-mono text-[10.5px] uppercase tracking-wider rounded px-1.5 py-0.5 border ${c.color} ${c.bg} ${c.border}`}>
      {s}
    </span>
  )
}

function EnvironmentBadge({ env }: { env: string | null | undefined }) {
  const e = env || "—"
  const cfg: Record<string, { color: string; bg: string; border: string }> = {
    production: { color: "text-sev-ok", bg: "bg-sev-ok/10", border: "border-sev-ok/60" },
    prod: { color: "text-sev-ok", bg: "bg-sev-ok/10", border: "border-sev-ok/60" },
    staging: { color: "text-[#FACC15]", bg: "bg-[#FACC15]/10", border: "border-[#FACC15]/60" },
    development: { color: "text-blue-400", bg: "bg-blue-950/40", border: "border-blue-900/60" },
    dev: { color: "text-blue-400", bg: "bg-blue-950/40", border: "border-blue-900/60" },
  }
  const c = cfg[e.toLowerCase()] || { color: "text-text-muted", bg: "bg-surface-border/20", border: "border-surface-border" }
  return (
    <span className={`font-mono text-[10.5px] uppercase tracking-wider rounded px-1.5 py-0.5 border ${c.color} ${c.bg} ${c.border}`}>
      {e}
    </span>
  )
}

export default function AssetsPage() {
  const [assets, setAssets] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const [search, setSearch] = useState("")
  const [typeFilter, setTypeFilter] = useState("All")
  const [envFilter, setEnvFilter] = useState("All")
  const [showFilters, setShowFilters] = useState(false)
  const [deleting, setDeleting] = useState<string | null>(null)

  const fetchAssets = async () => {
    setLoading(true)
    setError("")
    try {
      const res = await assetsApi.list()
      setAssets(res.data || [])
    } catch (err: any) {
      setError(err?.response?.data?.message || err?.message || "Failed to load assets.")
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchAssets() }, [])

  const counts = useMemo(() => ({
    total: assets.length,
    production: assets.filter(a => {
      const e = (a.environment || "").toLowerCase()
      return e === "production" || e === "prod"
    }).length,
    nonprod: assets.filter(a => {
      const e = (a.environment || "").toLowerCase()
      return e !== "production" && e !== "prod" && e !== ""
    }).length,
    critical: assets.filter(a => (a.risk_score ?? 0) >= 75).length,
  }), [assets])

  const filtered = useMemo(() => {
    let list = assets

    if (search) {
      const q = search.toLowerCase()
      list = list.filter(a => (a.value || "").toLowerCase().includes(q))
    }

    if (typeFilter !== "All") {
      const map: Record<string, string> = {
        "Domain": "domain",
        "IP": "ip",
        "Subdomain": "subdomain",
        "Cloud Account": "cloud_account",
        "None": "",
      }
      const target = map[typeFilter]
      list = list.filter(a => (a.asset_type || "").toLowerCase() === target)
    }

    if (envFilter !== "All") {
      const map: Record<string, string[]> = {
        "Production": ["production", "prod"],
        "Development": ["development", "dev"],
        "Staging": ["staging"],
      }
      const vals = map[envFilter]
      list = list.filter(a => vals.includes((a.environment || "").toLowerCase()))
    }

    return list
  }, [assets, search, typeFilter, envFilter])

  const handleDelete = async (id: string) => {
    setDeleting(id)
    try {
      await assetsApi.delete(id)
      setAssets(prev => prev.filter(a => a.id !== id))
    } catch (err: any) {
      console.error("Failed to delete asset:", err)
    } finally {
      setDeleting(null)
    }
  }

  if (loading) {
    return (
      <div className="min-h-full flex items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 border-4 border-sev-ok border-t-transparent rounded-full animate-spin" />
          <p className="text-text-muted text-sm">Loading assets…</p>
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
          <button onClick={fetchAssets}
            className="inline-flex items-center gap-2 px-4 py-2 bg-sev-ok hover:bg-sev-ok/80 text-white rounded transition-colors text-sm">
            <RefreshCw className="w-4 h-4" /> Retry
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-3">
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <MiniStat label="Total Assets" value={counts.total} color="#3B82F6" />
        <MiniStat label="Production" value={counts.production} color="#10B981" />
        <MiniStat label="Non-Prod" value={counts.nonprod} color="#FACC15" />
        <MiniStat label="Critical" value={counts.critical} color="#EF4444" />
      </div>

      <Card title="Asset Inventory" action={
        <div className="flex items-center gap-2">
          <div className="flex h-7 items-center gap-1.5 rounded border border-surface-border bg-canvas px-2">
            <Search size={12} className="text-text-dim" />
            <input value={search} onChange={e => setSearch(e.target.value)}
              placeholder="Search assets…"
              className="h-full bg-transparent text-[11.5px] text-white placeholder:text-text-dim focus:outline-none w-[140px] lg:w-[180px]" />
            {search && (
              <button onClick={() => setSearch("")} className="text-text-dim hover:text-white">
                <X size={11} />
              </button>
            )}
          </div>
          <button onClick={() => setShowFilters(!showFilters)}
            className={`flex h-7 items-center gap-1 rounded border px-2 text-[11px] font-mono transition-colors ${
              showFilters ? "border-sev-ok/60 bg-sev-ok/10 text-sev-ok" : "border-surface-border bg-canvas text-text-muted hover:text-white"
            }`}>
            <SlidersHorizontal size={11} /> Filters
          </button>
          <span className="font-mono text-[10.5px] text-text-dim whitespace-nowrap">{filtered.length} items</span>
        </div>
      }>
        {showFilters && (
          <div className="flex items-center gap-3 pb-3 border-b border-surface-border mb-3">
            <div className="flex items-center gap-1.5">
              <Filter size={11} className="text-text-dim" />
              <span className="text-[10.5px] font-mono text-text-dim uppercase tracking-wider">Type</span>
            </div>
            <div className="flex items-center gap-1">
              {ASSET_TYPE_OPTIONS.map(opt => (
                <button key={opt} onClick={() => setTypeFilter(opt)}
                  className={`whitespace-nowrap rounded px-2.5 py-1 text-[11px] font-mono transition-colors ${
                    typeFilter === opt
                      ? "bg-canvas text-white border border-surface-border"
                      : "text-text-muted hover:text-white border border-transparent"
                  }`}>
                  {opt}
                </button>
              ))}
            </div>
            <span className="h-4 w-px bg-surface-border" />
            <div className="flex items-center gap-1.5">
              <Filter size={11} className="text-text-dim" />
              <span className="text-[10.5px] font-mono text-text-dim uppercase tracking-wider">Env</span>
            </div>
            <div className="flex items-center gap-1">
              {ENVIRONMENT_OPTIONS.map(opt => (
                <button key={opt} onClick={() => setEnvFilter(opt)}
                  className={`whitespace-nowrap rounded px-2.5 py-1 text-[11px] font-mono transition-colors ${
                    envFilter === opt
                      ? "bg-canvas text-white border border-surface-border"
                      : "text-text-muted hover:text-white border border-transparent"
                  }`}>
                  {opt}
                </button>
              ))}
            </div>
          </div>
        )}

        {filtered.length === 0 ? (
          <div className="flex items-center justify-center py-12">
            <div className="text-center">
              <Boxes size={32} className="text-surface-border mx-auto mb-3" />
              <p className="text-text-muted text-[13px]">No assets found</p>
              <p className="text-text-dim text-[11px] mt-1">
                {search || typeFilter !== "All" || envFilter !== "All"
                  ? "Try adjusting your search or filters"
                  : "Run a scan to discover assets"}
              </p>
            </div>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-[12px] font-mono">
              <thead>
                <tr className="text-[10.5px] uppercase tracking-wider text-text-dim">
                  <th className="text-left font-normal py-2.5 px-2">Asset</th>
                  <th className="text-left font-normal py-2.5 px-2 hidden sm:table-cell">Type</th>
                  <th className="text-left font-normal py-2.5 px-2 hidden md:table-cell">Owner</th>
                  <th className="text-left font-normal py-2.5 px-2 hidden lg:table-cell">Environment</th>
                  <th className="text-left font-normal py-2.5 px-2">Risk Score</th>
                  <th className="text-left font-normal py-2.5 px-2 hidden xl:table-cell">Criticality</th>
                  <th className="text-left font-normal py-2.5 px-2 hidden xl:table-cell">Last Scan</th>
                  <th className="text-left font-normal py-2.5 px-2 hidden sm:table-cell">Status</th>
                  <th className="text-right font-normal py-2.5 px-2">Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((a: any) => {
                  const name = a.value || "—"
                  const type = a.asset_type || "Unknown"
                  const owner = a.owner || "—"
                  const env = a.environment || null
                  const risk = a.risk_score ?? null
                  const status = a.status || "Active"
                  const lastSeen = a.last_seen || null
                  const Icon = ASSET_TYPE_ICON[type.toLowerCase()] || Server
                  return (
                    <tr key={a.id} className="border-t border-surface-border row-hover">
                      <td className="py-2.5 px-2">
                        <div className="flex items-center gap-2">
                          <div className="flex h-6 w-6 items-center justify-center rounded border border-surface-border bg-canvas shrink-0">
                            <Icon size={12} className="text-text-muted" />
                          </div>
                          <div className="min-w-0">
                            <div className="text-white text-[12.5px] truncate max-w-[200px]">{name}</div>
                          </div>
                        </div>
                      </td>
                      <td className="py-2.5 px-2 text-text-muted hidden sm:table-cell">
                        <span className="capitalize">{type.replace(/_/g, " ")}</span>
                      </td>
                      <td className="py-2.5 px-2 text-text-muted hidden md:table-cell">{owner}</td>
                      <td className="py-2.5 px-2 hidden lg:table-cell">
                        <EnvironmentBadge env={env} />
                      </td>
                      <td className="py-2.5 px-2">
                        <div className="flex items-center gap-2">
                          <div className="h-1.5 w-16 sm:w-20 rounded-full bg-surface-border overflow-hidden">
                            <div className="h-full" style={{
                              width: `${risk ?? 0}%`,
                              background: severityColor(risk),
                            }} />
                          </div>
                          <span className="font-mono text-[12px] font-semibold" style={{ color: severityColor(risk) }}>
                            {risk ?? "N/A"}
                          </span>
                        </div>
                      </td>
                      <td className="py-2.5 px-2 hidden xl:table-cell">
                        <CriticalityIndicator score={risk} />
                      </td>
                      <td className="py-2.5 px-2 text-text-muted text-[11px] hidden xl:table-cell">
                        {formatDate(lastSeen)}
                      </td>
                      <td className="py-2.5 px-2 hidden sm:table-cell">
                        <StatusBadge status={status} />
                      </td>
                      <td className="py-2.5 px-2 text-right">
                        <div className="flex items-center justify-end gap-1">
                          <button
                            onClick={() => handleDelete(a.id)}
                            disabled={deleting === a.id}
                            className="flex h-7 w-7 items-center justify-center rounded border border-surface-border bg-canvas text-text-muted hover:text-sev-critical hover:border-sev-critical/60 transition-colors disabled:opacity-40"
                            title="Delete asset">
                            <Trash2 size={11} className={deleting === a.id ? "animate-spin" : ""} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  )
}
