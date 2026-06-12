import { useState, useEffect, useMemo } from "react"
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend
} from "recharts"
import { dashboardApi, trendsApi } from "@/lib/api"

const RANGES = [
  { key: "7D", n: 7 },
  { key: "30D", n: 30 },
  { key: "90D", n: 90 },
  { key: "1Y", n: 365 },
] as const

export default function TrendsPage() {
  const [range, setRange] = useState<"7D" | "30D" | "90D" | "1Y">("90D")
  const [showAssets, setShowAssets] = useState(true)
  const [trendData, setTrendData] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([
      dashboardApi.trends(365),
      trendsApi.global(365),
    ]).then(([dashRes, trendsRes]) => {
      const data = dashRes.data?.trends || trendsRes.data || []
      // Transform for recharts
      const transformed = data.map((d: any) => ({
        day: d.date?.slice(5, 10) || d.day || d.date,
        score: d.score ?? 0,
        assets: d.critical_count + d.high_count || 0,
      }))
      setTrendData(transformed)
    }).catch(() => {}).finally(() => setLoading(false))
  }, [])

  const data = useMemo(() => {
    const r = RANGES.find(r => r.key === range)
    return trendData.slice(-(r?.n || 90))
  }, [range, trendData])

  const min = data.length > 0 ? Math.min(...data.map(d => d.score)) - 2 : 60
  const lastScore = data.length > 0 ? data[data.length - 1].score : 0
  const firstScore = data.length > 0 ? data[0].score : 0
  const delta = lastScore - firstScore

  if (loading) {
    return <div className="flex items-center justify-center h-64"><div className="w-8 h-8 border-4 border-sev-ok border-t-transparent rounded-full animate-spin" /></div>
  }

  return (
    <div className="space-y-3">
      <div className="rounded border border-surface-border bg-surface">
        <div className="flex items-center justify-between border-b border-surface-border px-4 h-10">
          <div className="flex items-center gap-2">
            <span className="h-1 w-1 rounded-full bg-sev-ok" />
            <span className="text-[12.5px] font-medium text-white tracking-tight">Security Posture — Historical View</span>
          </div>
          <div className="flex items-center gap-1">
            {RANGES.map(r => (
              <button key={r.key} onClick={() => setRange(r.key)}
                className={`font-mono text-[10.5px] px-2 py-1 rounded border ${
                  range === r.key ? "bg-canvas text-white border-surface-border" : "text-text-muted border-transparent hover:text-white"
                }`}>{r.key}</button>
            ))}
            <div className="mx-2 h-4 w-px bg-surface-border" />
            <button onClick={() => setShowAssets(v => !v)}
              className={`font-mono text-[10.5px] px-2 py-1 rounded border ${
                showAssets ? "bg-canvas text-white border-surface-border" : "text-text-muted border-transparent"
              }`}>Asset growth</button>
          </div>
        </div>
        <div className="p-4">
          <div className="flex items-baseline gap-3 mb-1">
            <span className="font-mono text-[28px] text-white font-semibold">{lastScore.toFixed(1)}</span>
            <span className={`font-mono text-[12px] ${delta >= 0 ? "text-sev-ok" : "text-sev-critical"}`}>
              {delta >= 0 ? "▲" : "▼"} {Math.abs(delta).toFixed(1)} vs start
            </span>
            <span className="font-mono text-[11px] text-text-dim">· window {range}</span>
          </div>
          <div className="text-[11.5px] text-text-muted mb-4">
            Continuous weighted score across Web · SSL · Email · DNS · Cloud modules
          </div>

          {data.length === 0 ? (
            <div className="flex items-center justify-center h-[360px] text-text-muted text-[13px]">Not enough data yet</div>
          ) : (
            <div className="h-[360px]">
              <ResponsiveContainer>
                <AreaChart data={data} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                  <defs>
                    <linearGradient id="colorScore" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#10B981" stopOpacity={0.35} />
                      <stop offset="60%" stopColor="#10B981" stopOpacity={0.05} />
                      <stop offset="100%" stopColor="#10B981" stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="colorAssets" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#3B82F6" stopOpacity={0.25} />
                      <stop offset="100%" stopColor="#3B82F6" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid stroke="#1F2937" vertical={false} strokeDasharray="2 3" />
                  <XAxis dataKey="day" tick={{ fill: "#6B7280", fontSize: 10, fontFamily: "ui-monospace" }} stroke="#1F2937" />
                  <YAxis domain={[Math.max(Math.floor(min / 10) * 10, 0), 100]}
                    tick={{ fill: "#6B7280", fontSize: 10, fontFamily: "ui-monospace" }} stroke="#1F2937" />
                  <Tooltip contentStyle={{ background: "#111827", border: "1px solid #1F2937", borderRadius: 4, fontFamily: "ui-monospace, monospace", fontSize: 11 }}
                    labelStyle={{ color: "#9CA3AF" }} />
                  <Legend wrapperStyle={{ fontFamily: "ui-monospace, monospace", fontSize: 11 }} iconType="plainline" />
                  <Area type="monotone" dataKey="score" name="Security score" stroke="#10B981" strokeWidth={2} fill="url(#colorScore)" />
                  {showAssets && (
                    <Area type="monotone" dataKey="assets" name="Findings" stroke="#3B82F6" strokeWidth={1.4} fill="url(#colorAssets)" />
                  )}
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <MiniTrend title="Score change" value={delta >= 0 ? `+${delta.toFixed(1)}` : delta.toFixed(1)} delta={`vs ${range} ago`} good={delta >= 0} />
        <MiniTrend title="Data points" value={`${data.length}`} delta={`in ${range} window`} good />
        <MiniTrend title="Range" value={range} delta="rolling window" good />
      </div>
    </div>
  )
}

function MiniTrend({ title, value, delta, good }: { title: string; value: string; delta: string; good: boolean }) {
  return (
    <div className="rounded border border-surface-border bg-surface p-4">
      <div className="text-[10.5px] font-mono uppercase tracking-wider text-text-dim">{title}</div>
      <div className={`mt-1 font-mono text-[22px] font-semibold ${good ? "text-white" : "text-sev-critical"}`}>{value}</div>
      <div className={`mt-0.5 font-mono text-[11px] ${good ? "text-sev-ok" : "text-sev-critical"}`}>{delta}</div>
    </div>
  )
}