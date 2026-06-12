import React, { useState, useEffect, useMemo } from "react"
import {
  Globe, Server, Cloud, ShieldAlert, Mail, Network, ExternalLink,
  Search, AlertTriangle, RefreshCw, Boxes, Monitor, Wifi
} from "lucide-react"
import { assetsApi, scansApi } from "@/lib/api"
import { cn } from "@/lib/utils"

type Health = "critical" | "warning" | "healthy" | "neutral"

interface AssetNode {
  id: string
  label: string
  kind: "root" | "domain" | "subdomain" | "cloud" | "ip"
  health: Health
  x: number
  y: number
  risk: number
  Icon: React.ElementType
}

type AssetGroup = "domains" | "subdomains" | "ips" | "cloud"

const GROUP_LABELS: Record<AssetGroup, string> = {
  domains: "Domains",
  subdomains: "Subdomains",
  ips: "IP Addresses",
  cloud: "Cloud Assets",
}

const GROUP_ICONS: Record<AssetGroup, React.ElementType> = {
  domains: Globe,
  subdomains: Monitor,
  ips: Wifi,
  cloud: Cloud,
}

const GROUP_COLORS: Record<AssetGroup, string> = {
  domains: "#3B82F6",
  subdomains: "#8B5CF6",
  ips: "#F97316",
  cloud: "#10B981",
}

const HEALTH_STYLES: Record<Health, { color: string; label: string }> = {
  critical: { color: "#EF4444", label: "Critical" },
  warning: { color: "#FACC15", label: "Warning" },
  healthy: { color: "#10B981", label: "Healthy" },
  neutral: { color: "#6B7280", label: "Neutral" },
}

function healthFromRisk(risk: number): Health {
  if (risk >= 75) return "critical"
  if (risk >= 50) return "warning"
  if (risk >= 25) return "healthy"
  return "neutral"
}

function riskColor(r: number) {
  if (r >= 75) return "#EF4444"
  if (r >= 50) return "#F97316"
  if (r >= 30) return "#FACC15"
  return "#10B981"
}

function severityColor(s: string): string {
  const map: Record<string, string> = { critical: "#EF4444", high: "#F97316", medium: "#FACC15", low: "#3B82F6", info: "#6B7280" }
  return map[s.toLowerCase()] || "#6B7280"
}

function assetGroup(a: any): AssetGroup {
  const t = (a.asset_type || a.type || "").toLowerCase()
  if (t.includes("dns") || t.includes("domain")) return "domains"
  if (t.includes("web") || t.includes("server") || t.includes("subdomain") || t.includes("app")) return "subdomains"
  if (t.includes("ip") || t.includes("network")) return "ips"
  return "cloud"
}

function TYPE_ICON(t: string): React.ElementType {
  const m: Record<string, React.ElementType> = {
    "Cloud Compute": Cloud, "DNS Zone": Globe, "Web App": Server,
    "SaaS": ShieldAlert, "Kubernetes": Boxes, "Network": Network,
  }
  return m[t] || Server
}

export default function AttackSurfacePage() {
  const [assets, setAssets] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const [selectedAsset, setSelectedAsset] = useState<any | null>(null)
  const [q, setQ] = useState("")
  const [tableFilter, setTableFilter] = useState<AssetGroup | "all">("all")
  const [hasScans, setHasScans] = useState(false)
  const [latestScan, setLatestScan] = useState<any>(null)
  const [scanModules, setScanModules] = useState<string[]>([])
  const [scanFindingsCount, setScanFindingsCount] = useState(0)

  const fetchData = async () => {
    setLoading(true)
    setError("")
    try {
      const [assetsRes, scansRes] = await Promise.all([
        assetsApi.list(),
        scansApi.list(0, 10),
      ])
      setAssets(assetsRes.data || [])

      const scanList = scansRes.data?.scans || []
      const completedScans = scanList.filter((s: any) => s.status === "completed")
      setHasScans(completedScans.length > 0)

      if (completedScans.length > 0) {
        const latest = completedScans.reduce((a: any, b: any) =>
          new Date(b.completed_at || b.created_at).getTime() >
          new Date(a.completed_at || a.created_at).getTime() ? b : a
        )
        setLatestScan(latest)
        const res = await scansApi.getResults(latest.id)
        const modules = (res.data || []).map((r: any) => r.module)
        setScanModules(modules)
        setScanFindingsCount((res.data || []).reduce((s: number, r: any) => s + (r.findings_count || 0), 0))
      }
    } catch (err: any) {
      setError(err?.response?.data?.message || err?.message || "Failed to load attack surface data.")
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchData() }, [])

  const grouped = useMemo(() => {
    const groups: Record<AssetGroup, any[]> = { domains: [], subdomains: [], ips: [], cloud: [] }
    for (const a of assets) {
      const g = assetGroup(a)
      groups[g].push(a)
    }
    return groups
  }, [assets])

  const exposureScore = useMemo(() => {
    const risks = assets.map(a => a.risk_score ?? a.risk ?? 0)
    if (risks.length === 0) return 0
    const avg = risks.reduce((s, r) => s + r, 0) / risks.length
    const max = Math.max(...risks)
    return Math.min(Math.round(avg * 0.6 + max * 0.4), 100)
  }, [assets])

  const groupStats = useMemo(() => {
    const entries = (Object.entries(grouped) as [AssetGroup, any[]][]).map(([key, list]) => {
      const risks = list.map(a => a.risk_score ?? a.risk ?? 0)
      const avgRisk = risks.length > 0 ? Math.round(risks.reduce((s, r) => s + r, 0) / risks.length) : 0
      const critical = list.filter(a => (a.risk_score ?? a.risk ?? 0) >= 75).length
      return { group: key, count: list.length, avgRisk, critical }
    })
    return entries
  }, [grouped])

  const topologyNodes: AssetNode[] = useMemo(() => {
    const centerX = 350
    const groupSlots: Record<AssetGroup, { x: number; y: number }[]> = {
      domains: [{ x: 350, y: 140 }],
      subdomains: [{ x: 180, y: 280 }, { x: 350, y: 300 }, { x: 520, y: 280 }],
      ips: [{ x: 100, y: 410 }, { x: 300, y: 430 }],
      cloud: [{ x: 420, y: 420 }, { x: 580, y: 400 }],
    }
    const nodes: AssetNode[] = [
      { id: "root", label: "Attack Surface", kind: "root", health: "healthy", x: centerX, y: 50, risk: 0, Icon: ShieldAlert },
    ]
    const slots: AssetGroup[] = ["domains", "subdomains", "ips", "cloud"]
    for (const g of slots) {
      const list = grouped[g]
      const positions = groupSlots[g]
      list.forEach((a, i) => {
        const pos = positions[Math.min(i, positions.length - 1)]
        const risk = a.risk_score ?? a.risk ?? 0
        nodes.push({
          id: a.id || `asset-${g}-${i}`,
          label: a.value || a.name || a.hostname || `${g.slice(0, -1)}-${i + 1}`,
          kind: g === "domains" ? "domain" : g === "subdomains" ? "subdomain" : g === "ips" ? "ip" : "cloud",
          health: healthFromRisk(risk),
          x: pos.x + (i % 2 === 0 ? -20 : 20) * Math.floor(i / 2),
          y: pos.y + (i % 3) * 20,
          risk,
          Icon: TYPE_ICON(a.asset_type || a.type || ""),
        })
      })
    }
    return nodes
  }, [grouped])

  const topologyEdges: [string, string][] = useMemo(() => {
    const edges: [string, string][] = []
    for (const n of topologyNodes) {
      if (n.kind === "root") continue
      if (n.kind === "domain") edges.push(["root", n.id])
      else if (n.kind === "subdomain") {
        const parent = topologyNodes.find(p => p.kind === "domain")
        if (parent) edges.push([parent.id, n.id])
      } else {
        const parent = topologyNodes.find(p => p.kind === "subdomain" || p.kind === "domain")
        if (parent) edges.push([parent.id, n.id])
      }
    }
    return edges
  }, [topologyNodes])

  const nodeMap = Object.fromEntries(topologyNodes.map(n => [n.id, n]))

  const filteredTable = useMemo(() => {
    let list = assets
    if (tableFilter !== "all") {
      list = list.filter(a => assetGroup(a) === tableFilter)
    }
    if (q) {
      const lq = q.toLowerCase()
      list = list.filter(a => (a.value || a.name || "").toLowerCase().includes(lq))
    }
    return list
  }, [assets, tableFilter, q])

  const tableGroupCounts = useMemo(() => ({
    all: assets.length,
    domains: grouped.domains.length,
    subdomains: grouped.subdomains.length,
    ips: grouped.ips.length,
    cloud: grouped.cloud.length,
  }), [assets, grouped])

  if (loading) {
    return (
      <div className="min-h-full flex items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 border-4 border-sev-ok border-t-transparent rounded-full animate-spin" />
          <p className="text-text-muted text-sm">Loading attack surface…</p>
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

  if (assets.length === 0) {
    if (!hasScans) {
      return (
        <div className="min-h-full flex items-center justify-center">
          <div className="rounded border border-surface-border bg-surface p-8 text-center max-w-md">
            <Globe className="w-12 h-12 text-text-dim mx-auto mb-4" />
            <p className="text-white text-[15px] font-medium mb-1">No assets discovered yet</p>
            <p className="text-text-muted text-[13px] mb-4">Run a scan to discover your attack surface.</p>
            <button className="inline-flex items-center gap-2 px-4 py-2 bg-sev-ok hover:bg-sev-ok/80 text-white rounded transition-colors text-sm">
              Run Scan
            </button>
          </div>
        </div>
      )
    }
    return (
      <div className="min-h-full flex items-center justify-center">
        <div className="rounded border border-surface-border bg-surface p-8 text-center max-w-md">
          <Network className="w-12 h-12 text-sev-ok mx-auto mb-4" />
          <p className="text-white text-[15px] font-medium mb-1">Scan data available</p>
          <p className="text-text-muted text-[13px] mb-4">
            {scanModules.length > 0 && `${scanModules.length} module${scanModules.length !== 1 ? "s" : ""} scanned`}
            {scanModules.length > 0 && scanFindingsCount > 0 && " · "}
            {scanFindingsCount > 0 && `${scanFindingsCount} finding${scanFindingsCount !== 1 ? "s" : ""}`}
            {latestScan?.completed_at && ` · ${new Date(latestScan.completed_at).toLocaleDateString()}`}
          </p>
          <div className="flex flex-wrap gap-2 justify-center">
            {scanModules.map(m => (
              <span key={m} className="font-mono text-[10.5px] px-2 py-1 rounded border border-surface-border bg-canvas text-text-muted">
                {m}
              </span>
            ))}
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-3">
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-2">
        <div className="rounded border border-surface-border bg-surface px-4 py-3 lg:col-span-1">
          <div className="text-[10.5px] font-mono uppercase tracking-wider text-text-dim">Exposure Score</div>
          <div className="mt-1 flex items-baseline gap-2">
            <span className="font-mono text-2xl font-semibold text-white">{exposureScore}</span>
            <span className="text-[11px] text-text-muted">/ 100</span>
          </div>
          <div className="mt-1.5 h-1.5 rounded-full bg-surface-border overflow-hidden">
            <div className="h-full rounded-full" style={{
              width: `${exposureScore}%`,
              background: exposureScore >= 75 ? "#EF4444" : exposureScore >= 50 ? "#F97316" : exposureScore >= 25 ? "#FACC15" : "#10B981",
            }} />
          </div>
        </div>
        {(Object.entries(grouped) as [AssetGroup, any[]][]).map(([g, list]) => {
          const risks = list.map(a => a.risk_score ?? a.risk ?? 0)
          const avg = risks.length > 0 ? Math.round(risks.reduce((s, r) => s + r, 0) / risks.length) : 0
          const Icon = GROUP_ICONS[g]
          const color = GROUP_COLORS[g]
          return (
            <div key={g} className="rounded border border-surface-border bg-surface px-4 py-3">
              <div className="flex items-center justify-between">
                <div className="text-[10.5px] font-mono uppercase tracking-wider text-text-dim">{GROUP_LABELS[g]}</div>
                <Icon size={14} style={{ color }} />
              </div>
              <div className="mt-1 flex items-baseline gap-2">
                <span className="font-mono text-xl font-semibold text-white">{list.length}</span>
              </div>
              <div className="mt-0.5 flex items-center gap-2 text-[10.5px] font-mono">
                <span style={{ color: riskColor(avg) }}>Risk {avg}</span>
                <span className="text-text-dim">·</span>
                <span className="text-sev-critical">{list.filter(a => (a.risk_score ?? a.risk ?? 0) >= 75).length} critical</span>
              </div>
            </div>
          )
        })}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-3">
        <div className="lg:col-span-3 rounded border border-surface-border bg-surface">
          <div className="flex items-center justify-between border-b border-surface-border px-4 h-10">
            <div className="flex items-center gap-2">
              <span className="h-1 w-1 rounded-full bg-sev-ok" />
              <span className="text-[12.5px] font-medium text-white tracking-tight">Attack Surface Topology</span>
            </div>
            <div className="flex items-center gap-3 text-[10.5px] font-mono">
              <span className="inline-flex items-center gap-1.5 text-text-muted"><span className="h-1.5 w-1.5 rounded-full" style={{ background: "#EF4444" }} /> Critical</span>
              <span className="inline-flex items-center gap-1.5 text-text-muted"><span className="h-1.5 w-1.5 rounded-full" style={{ background: "#FACC15" }} /> Warning</span>
              <span className="inline-flex items-center gap-1.5 text-text-muted"><span className="h-1.5 w-1.5 rounded-full" style={{ background: "#10B981" }} /> Healthy</span>
            </div>
          </div>
          <div className="p-4">
            <div className="relative h-[420px] lg:h-[500px] rounded bg-canvas border border-surface-border overflow-hidden">
              <svg className="absolute inset-0" width="100%" height="100%" viewBox="0 0 700 500" preserveAspectRatio="xMidYMid meet">
                <defs>
                  <pattern id="asgrid" width="24" height="24" patternUnits="userSpaceOnUse">
                    <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#1F2937" strokeWidth="0.5" opacity="0.6" />
                  </pattern>
                </defs>
                <rect width="700" height="500" fill="url(#asgrid)" />
                {topologyEdges.map(([a, b], i) => {
                  const A = nodeMap[a], B = nodeMap[b]
                  if (!A || !B) return null
                  const color = A.health === "critical" || B.health === "critical" ? "#EF444466" :
                    A.health === "warning" || B.health === "warning" ? "#FACC1566" : "#10B98166"
                  return <line key={i} x1={A.x} y1={A.y} x2={B.x} y2={B.y} stroke={color} strokeWidth="1.2" strokeDasharray="3 3" />
                })}
              </svg>

              {topologyNodes.map(n => {
                if (n.kind === "root") {
                  return (
                    <button key={n.id}
                      className="absolute flex flex-col items-center -translate-x-1/2 -translate-y-1/2 z-10"
                      style={{ left: `${(n.x / 700) * 100}%`, top: `${(n.y / 500) * 100}%` }}>
                      <div className="flex h-10 w-10 lg:h-11 lg:w-11 items-center justify-center rounded-full border bg-surface border-sev-ok/60"
                        style={{ color: "#10B981" }}>
                        <n.Icon size={16} />
                      </div>
                      <div className="mt-1 text-[10px] lg:text-[10.5px] font-mono text-white bg-canvas/90 px-1.5 rounded whitespace-nowrap">
                        {n.label}
                      </div>
                    </button>
                  )
                }
                const s = HEALTH_STYLES[n.health]
                const isSel = selectedAsset?.id === n.id || selectedAsset?.value === n.label
                return (
                  <button key={n.id} onClick={() => {
                    const asset = assets.find(a => (a.id === n.id) || (a.value === n.label) || (a.name === n.label))
                    setSelectedAsset(asset || n)
                  }}
                    className="absolute flex flex-col items-center -translate-x-1/2 -translate-y-1/2"
                    style={{ left: `${(n.x / 700) * 100}%`, top: `${(n.y / 500) * 100}%` }}>
                    <div className={cn(
                      "flex h-8 w-8 lg:h-9 lg:w-9 items-center justify-center rounded-full border bg-surface transition-all",
                      isSel ? "ring-2 ring-white/40 scale-110" : "hover:scale-105"
                    )} style={{ borderColor: s.color, color: s.color }}>
                      <n.Icon size={13} />
                    </div>
                    <div className="mt-0.5 text-[9px] lg:text-[10px] font-mono text-text-muted bg-canvas/80 px-1 rounded whitespace-nowrap max-w-[100px] truncate">
                      {n.label}
                    </div>
                  </button>
                )
              })}

              <div className="absolute left-3 bottom-3 text-[10px] lg:text-[10.5px] font-mono text-text-dim">
                <div>assets: {topologyNodes.length - 1} · groups: {Object.values(grouped).filter(l => l.length > 0).length}</div>
              </div>
            </div>
          </div>
        </div>

        <div className="lg:col-span-2 rounded border border-surface-border bg-surface">
          <div className="flex items-center justify-between border-b border-surface-border px-4 h-10">
            <div className="flex items-center gap-2">
              <span className="h-1 w-1 rounded-full bg-sev-ok" />
              <span className="text-[12.5px] font-medium text-white tracking-tight">
                {selectedAsset ? "Asset Detail" : "Summary"}
              </span>
            </div>
          </div>
          <div className="p-4 space-y-4">
            {selectedAsset ? (() => {
              const risk = selectedAsset.risk_score ?? selectedAsset.risk ?? 0
              const h = healthFromRisk(risk)
              const s = HEALTH_STYLES[h]
              const name = selectedAsset.value || selectedAsset.name || selectedAsset.label || "Unknown"
              const type = selectedAsset.asset_type || selectedAsset.type || "—"
              const env = selectedAsset.environment || selectedAsset.env || "—"
              return (
                <>
                  <div>
                    <div className="text-[11px] font-mono text-text-dim">SELECTED ASSET</div>
                    <div className="mt-1 text-[18px] font-semibold text-white truncate">{name}</div>
                    <span className="inline-flex items-center gap-1.5 font-mono text-[10.5px] uppercase tracking-wider mt-1 rounded px-1.5 py-0.5 border"
                      style={{ color: s.color, borderColor: `${s.color}55`, background: `${s.color}15` }}>
                      <span className="h-1.5 w-1.5 rounded-full" style={{ background: s.color }} />
                      {s.label}
                    </span>
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <div className="rounded border border-surface-border bg-canvas p-2">
                      <div className="text-[10px] font-mono uppercase tracking-wider text-text-dim">Type</div>
                      <div className="mt-0.5 font-mono text-[13px] text-white">{type}</div>
                    </div>
                    <div className="rounded border border-surface-border bg-canvas p-2">
                      <div className="text-[10px] font-mono uppercase tracking-wider text-text-dim">Environment</div>
                      <div className="mt-0.5 font-mono text-[13px] text-white">{env}</div>
                    </div>
                    <div className="rounded border surface-border bg-canvas p-2">
                      <div className="text-[10px] font-mono uppercase tracking-wider text-text-dim">Risk Score</div>
                      <div className="mt-0.5 font-mono text-[15px] font-semibold" style={{ color: riskColor(risk) }}>{risk}</div>
                    </div>
                    <div className="rounded border border-surface-border bg-canvas p-2">
                      <div className="text-[10px] font-mono uppercase tracking-wider text-text-dim">Owner</div>
                      <div className="mt-0.5 font-mono text-[13px] text-white">{selectedAsset.owner || "—"}</div>
                    </div>
                  </div>
                  <div className="mt-1">
                    <div className="text-[11px] font-mono text-text-dim mb-2">RISK DISTRIBUTION</div>
                    <div className="space-y-1.5">
                      {groupStats.map(({ group, avgRisk, critical }) => (
                        <div key={group} className="flex items-center justify-between text-[11px] font-mono">
                          <div className="flex items-center gap-1.5">
                            {React.createElement(GROUP_ICONS[group as AssetGroup], { size: 11, style: { color: GROUP_COLORS[group as AssetGroup] } })}
                            <span className="text-text-muted">{GROUP_LABELS[group as AssetGroup]}</span>
                          </div>
                          <div className="flex items-center gap-3">
                            <span style={{ color: riskColor(avgRisk) }}>{avgRisk}</span>
                            <span className="text-text-dim">/</span>
                            <span className="text-sev-critical">{critical} crit</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                  <div className="mt-1">
                    <div className="text-[11px] font-mono text-text-dim mb-2">TAGS</div>
                    <div className="flex flex-wrap gap-1.5">
                      {(selectedAsset.tags || ["no tags"]).slice(0, 6).map((t: string, i: number) => (
                        <span key={i} className="font-mono text-[10.5px] px-2 py-0.5 rounded border border-surface-border bg-canvas text-text-muted">
                          {t}
                        </span>
                      ))}
                    </div>
                  </div>
                </>
              )
            })() : (
              <>
                <div>
                  <div className="text-[11px] font-mono text-text-dim">TOTAL ASSETS</div>
                  <div className="mt-1 text-[30px] font-semibold text-white">{assets.length}</div>
                  <div className="text-[11.5px] font-mono text-text-muted">
                    across {Object.values(grouped).filter(l => l.length > 0).length} categories
                  </div>
                </div>
                <div className="space-y-2">
                  {groupStats.map(({ group, count, avgRisk, critical }) => {
                    const Icon = GROUP_ICONS[group]
                    const color = GROUP_COLORS[group]
                    return (
                      <div key={group} className="rounded border border-surface-border bg-canvas p-2.5">
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-2">
                            <div className="flex h-7 w-7 items-center justify-center rounded border" style={{ borderColor: `${color}55`, background: `${color}15` }}>
                              <Icon size={12} style={{ color }} />
                            </div>
                            <div>
                              <div className="text-[12px] text-white font-medium">{GROUP_LABELS[group]}</div>
                              <div className="text-[10px] font-mono text-text-dim">{count} asset{count !== 1 ? "s" : ""}</div>
                            </div>
                          </div>
                          <div className="text-right">
                            <div className="font-mono text-[14px] font-semibold" style={{ color: riskColor(avgRisk) }}>{avgRisk}</div>
                            <div className="text-[10px] font-mono text-text-muted">avg risk</div>
                          </div>
                        </div>
                        <div className="mt-1.5 h-1 rounded-full bg-surface-border overflow-hidden">
                          <div className="h-full rounded-full" style={{ width: `${avgRisk}%`, background: riskColor(avgRisk) }} />
                        </div>
                        {critical > 0 && (
                          <div className="mt-1 text-[10px] font-mono text-sev-critical">{critical} critical</div>
                        )}
                      </div>
                    )
                  })}
                </div>
              </>
            )}
          </div>
        </div>
      </div>

      <div className="rounded border border-surface-border bg-surface">
        <div className="flex items-center justify-between border-b border-surface-border px-4 h-10">
          <div className="flex items-center gap-2">
            <span className="h-1 w-1 rounded-full bg-sev-ok" />
            <span className="text-[12.5px] font-medium text-white tracking-tight">Asset Inventory · {filteredTable.length} items</span>
          </div>
          <div className="flex h-7 items-center gap-1.5 rounded border border-surface-border bg-canvas px-2">
            <Search size={12} className="text-text-dim shrink-0" />
            <input value={q} onChange={e => setQ(e.target.value)}
              placeholder="Search assets…"
              className="h-full bg-transparent text-[11.5px] text-white placeholder:text-text-dim focus:outline-none w-[140px] lg:w-[200px]" />
          </div>
        </div>

        <div className="p-4">
          <div className="flex items-center gap-1.5 border-b border-surface-border pb-3 overflow-x-auto">
            {(["all", "domains", "subdomains", "ips", "cloud"] as const).map(f => (
              <button key={f} onClick={() => setTableFilter(f)}
                className={cn(
                  "whitespace-nowrap rounded px-2.5 py-1 text-[11.5px] font-mono transition-colors",
                  tableFilter === f
                    ? "bg-canvas text-white border border-surface-border"
                    : "text-text-muted hover:text-white border border-transparent"
                )}>
                {f === "all" ? "All" : GROUP_LABELS[f]}
                <span className="ml-1.5 text-[10px] text-text-dim">({tableGroupCounts[f]})</span>
              </button>
            ))}
          </div>

          <div className="overflow-x-auto mt-3">
            <table className="w-full text-[12px] font-mono">
              <thead>
                <tr className="text-[10.5px] uppercase tracking-wider text-text-dim">
                  <th className="text-left font-normal py-2.5 px-2">Asset</th>
                  <th className="text-left font-normal py-2.5 px-2 hidden sm:table-cell">Type</th>
                  <th className="text-left font-normal py-2.5 px-2 hidden md:table-cell">Category</th>
                  <th className="text-left font-normal py-2.5 px-2 hidden lg:table-cell">Environment</th>
                  <th className="text-left font-normal py-2.5 px-2">Risk Score</th>
                  <th className="text-left font-normal py-2.5 px-2 hidden sm:table-cell">Severity</th>
                  <th className="text-right font-normal py-2.5 px-2">Action</th>
                </tr>
              </thead>
              <tbody>
                {filteredTable.length === 0 ? (
                  <tr><td colSpan={7} className="text-center py-8 text-text-muted text-[13px]">No matching assets found</td></tr>
                ) : filteredTable.map((a: any) => {
                  const name = a.value || a.name || "—"
                  const type = a.asset_type || a.type || "Unknown"
                  const cat = assetGroup(a)
                  const env = a.environment || a.env || "—"
                  const risk = a.risk_score ?? a.risk ?? 0
                  const sev = risk >= 75 ? "critical" : risk >= 50 ? "high" : risk >= 25 ? "medium" : "low"
                  const sevColor = severityColor(sev)
                  const Icon = TYPE_ICON(a.asset_type || a.type || "")
                  const isSelected = selectedAsset?.id === a.id || selectedAsset?.value === a.value
                  return (
                    <tr key={a.id || name}
                      onClick={() => setSelectedAsset(a)}
                      className={cn(
                        "border-t border-surface-border cursor-pointer transition-colors",
                        isSelected ? "bg-canvas" : "hover:bg-canvas/50"
                      )}>
                      <td className="py-2.5 px-2">
                        <div className="flex items-center gap-2">
                          <div className="flex h-6 w-6 items-center justify-center rounded border border-surface-border bg-canvas shrink-0">
                            <Icon size={12} className="text-text-muted" />
                          </div>
                          <div className="min-w-0">
                            <div className="text-white text-[12.5px] truncate max-w-[200px]">{name}</div>
                            {a.ip && <div className="text-[10.5px] text-text-dim truncate">{a.ip}</div>}
                          </div>
                        </div>
                      </td>
                      <td className="py-2.5 px-2 text-text-muted hidden sm:table-cell">{type}</td>
                      <td className="py-2.5 px-2 hidden md:table-cell">
                        <span className="font-mono text-[10.5px] rounded px-1.5 py-0.5 border" style={{
                          color: GROUP_COLORS[cat],
                          borderColor: `${GROUP_COLORS[cat]}55`,
                          background: `${GROUP_COLORS[cat]}15`,
                        }}>
                          {GROUP_LABELS[cat]}
                        </span>
                      </td>
                      <td className="py-2.5 px-2 hidden lg:table-cell">
                        <span className={cn(
                          "font-mono text-[10.5px] uppercase tracking-wider rounded px-1.5 py-0.5 border",
                          env === "prod" || env === "production"
                            ? "text-sev-ok border-sev-ok/60 bg-sev-ok/10"
                            : env === "staging"
                            ? "text-[#FACC15] border-[#FACC15]/60 bg-[#FACC15]/10"
                            : "text-blue-400 border-blue-900/60 bg-blue-950/40"
                        )}>{env}</span>
                      </td>
                      <td className="py-2.5 px-2">
                        <div className="flex items-center gap-2">
                          <div className="h-1.5 w-16 sm:w-20 rounded-full bg-surface-border overflow-hidden">
                            <div className="h-full" style={{ width: `${risk}%`, background: riskColor(risk) }} />
                          </div>
                          <span className="font-mono text-[12px] font-semibold" style={{ color: riskColor(risk) }}>{risk}</span>
                        </div>
                      </td>
                      <td className="py-2.5 px-2 hidden sm:table-cell">
                        <span className="font-mono text-[10px] uppercase tracking-wider rounded px-1.5 py-0.5 border"
                          style={{ color: sevColor, borderColor: `${sevColor}55`, background: `${sevColor}15` }}>
                          {sev}
                        </span>
                      </td>
                      <td className="py-2.5 px-2 text-right">
                        <button className="text-text-muted hover:text-white" onClick={(e) => { e.stopPropagation(); setSelectedAsset(a) }}>
                          <ExternalLink size={11} />
                        </button>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  )
}
