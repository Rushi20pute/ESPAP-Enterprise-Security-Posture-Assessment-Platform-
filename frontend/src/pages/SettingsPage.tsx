import { useState } from "react"
import { useAuth } from "@/hooks/useAuth"
import { Shield, User, Bell, Key, Settings as SettingsIcon, Server } from "lucide-react"

const TABS = [
  { key: "profile", label: "Profile", icon: User },
  { key: "notifications", label: "Notifications", icon: Bell },
  { key: "api-keys", label: "API Keys", icon: Key },
  { key: "organization", label: "Organization", icon: Server },
  { key: "preferences", label: "Preferences", icon: SettingsIcon },
]

export default function SettingsPage() {
  const { user } = useAuth()
  const [tab, setTab] = useState(TABS[0].key)

  return (
    <div className="grid grid-cols-1 lg:grid-cols-5 gap-3">
      <div className="lg:col-span-1 rounded border border-surface-border bg-surface p-2">
        {TABS.map(t => {
          const Icon = t.icon
          return (
            <button key={t.key} onClick={() => setTab(t.key)}
              className={`w-full flex items-center gap-2 px-3 py-2 rounded text-[12.5px] ${
                tab === t.key ? "bg-canvas text-white border border-surface-border" : "text-text-muted hover:text-white border border-transparent"
              }`}>
              <Icon size={14} className="shrink-0" />
              {t.label}
            </button>
          )
        })}
      </div>

      <div className="lg:col-span-4 rounded border border-surface-border bg-surface">
        <div className="flex items-center justify-between border-b border-surface-border px-4 h-10">
          <div className="flex items-center gap-2">
            <span className="h-1 w-1 rounded-full bg-sev-ok" />
            <span className="text-[12.5px] font-medium text-white tracking-tight">
              {TABS.find(t => t.key === tab)?.label || "Settings"}
            </span>
          </div>
        </div>
        <div className="p-4 space-y-4 text-[12.5px]">
          {tab === "profile" && (
            <div className="space-y-4">
              <div className="flex items-center gap-4">
                <div className="flex h-16 w-16 items-center justify-center rounded-full border border-surface-border bg-canvas">
                  <User size={28} className="text-text-muted" />
                </div>
                <div>
                  <h3 className="text-[18px] font-semibold text-white">{user?.full_name || user?.username || "User"}</h3>
                  <p className="text-text-muted text-[13px]">{user?.email || "—"}</p>
                  <p className="text-text-dim text-[11px] font-mono mt-1">Role: {user?.role || "—"} · ID: {user?.id?.slice(0, 8) || "—"}</p>
                </div>
              </div>
              <Row label="Full Name" value={user?.full_name || "Not set"} />
              <Row label="Email" value={user?.email || "—"} />
              <Row label="Username" value={user?.username || "—"} />
              <Row label="Company" value={user?.company || "Not set"} />
              <Row label="Member Since" value={user?.created_at ? new Date(user.created_at).toLocaleDateString() : "—"} />
            </div>
          )}

          {tab === "notifications" && (
            <div className="space-y-2">
              {[
                { name: "Critical Findings", desc: "Immediate alert for CRITICAL severity", on: true },
                { name: "High Findings", desc: "Batched every 15 minutes", on: true },
                { name: "Medium Findings", desc: "Daily digest", on: false },
                { name: "Scan Complete", desc: "When a scan finishes", on: true },
                { name: "Weekly Report", desc: "Monday 09:00 UTC", on: true },
                { name: "System Updates", desc: "Platform and agent version updates", on: false },
              ].map(n => <Toggle key={n.name} name={n.name} desc={n.desc} on={n.on} />)}
            </div>
          )}

          {tab === "api-keys" && (
            <div>
              <div className="mb-3 text-[12px] text-text-muted">Manage API tokens for programmatic access.</div>
              <table className="w-full font-mono text-[12px]">
                <thead className="text-[10.5px] uppercase tracking-wider text-text-dim">
                  <tr>
                    <th className="text-left font-normal py-2">Name</th>
                    <th className="text-left font-normal py-2 hidden sm:table-cell">Scope</th>
                    <th className="text-left font-normal py-2">Last used</th>
                  </tr>
                </thead>
                <tbody>
                  {[
                    ["ci-scanner", "read:findings, write:assets", "2m ago"],
                    ["telemetry-svc", "read:score", "14m ago"],
                    ["audit-exporter", "read:compliance", "1h ago"],
                  ].map(([n, s, l]) => (
                    <tr key={n} className="border-t border-surface-border">
                      <td className="py-2 text-white">{n}</td>
                      <td className="py-2 text-text-muted hidden sm:table-cell">{s}</td>
                      <td className="py-2 text-text-muted">{l}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <button className="mt-3 rounded border border-surface-border bg-canvas px-3 py-1.5 text-[11.5px] text-white hover:bg-[#0a1020]">
                + Generate new token
              </button>
            </div>
          )}

          {tab === "organization" && (
            <div className="space-y-3">
              <Row label="Organization Name" value={user?.company || "Not set"} />
              <Row label="Plan" value="Enterprise — Security Posture Assessment" />
              <Row label="Max Scans / day" value="Unlimited" />
              <Row label="Data Retention" value="90 days" />
              <Row label="Scan Regions" value="us-east-1, eu-west-1" />
            </div>
          )}

          {tab === "preferences" && (
            <div className="space-y-2">
              {[
                { name: "Dark Mode", desc: "Always use dark theme", on: true },
                { name: "Compact Layout", desc: "Reduce spacing in tables", on: false },
                { name: "Auto-refresh Dashboard", desc: "Refresh every 30 seconds", on: true },
                { name: "Email Notifications", desc: "Receive email updates", on: true },
              ].map(n => <Toggle key={n.name} name={n.name} desc={n.desc} on={n.on} />)}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

function Toggle({ name, desc, on }: { name: string; desc: string; on: boolean }) {
  const [v, setV] = useState(on)
  return (
    <div className="flex items-center justify-between rounded border border-surface-border bg-canvas px-3 py-2">
      <div className="min-w-0">
        <div className="text-[13px] text-white">{name}</div>
        <div className="text-[11px] text-text-muted">{desc}</div>
      </div>
      <button onClick={() => setV(x => !x)}
        className={`h-5 w-9 rounded-full border border-surface-border relative transition-colors shrink-0 ${v ? "bg-sev-ok/30" : "bg-surface-border"}`}>
        <span className="absolute top-0.5 h-3.5 w-3.5 rounded-full bg-white transition-all"
          style={{ left: v ? 18 : 2 }} />
      </button>
    </div>
  )
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between border-b border-surface-border py-2">
      <span className="text-text-dim font-mono text-[11px] uppercase tracking-wider">{label}</span>
      <span className="text-white font-mono text-[12px]">{value}</span>
    </div>
  )
}