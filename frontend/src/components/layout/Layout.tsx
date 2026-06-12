import { useState } from "react"
import { Outlet, NavLink, useLocation } from "react-router-dom"
import {
  Shield, LayoutDashboard, ScanSearch, Radar, Server, ListChecks,
  FileBarChart2, FileCheck2, TrendingUp, Settings as SettingsIcon,
  ChevronLeft, ChevronRight, Search, Bell, HelpCircle, User2, LogOut,
  Menu, X, ShieldAlert
} from "lucide-react"
import { useAuth } from "@/hooks/useAuth"
import { cn } from "@/lib/utils"

const navItems = [
  { to: "/dashboard", icon: LayoutDashboard, label: "Dashboard" },
  { to: "/scanner", icon: ScanSearch, label: "Scanner" },
  { to: "/attack-surface", icon: Radar, label: "Attack Surface" },
  { to: "/assets", icon: Server, label: "Assets" },
  { to: "/findings", icon: ListChecks, label: "Findings" },
  { to: "/compliance", icon: FileCheck2, label: "Compliance" },
  { to: "/trends", icon: TrendingUp, label: "Trends" },
  { to: "/reports", icon: FileBarChart2, label: "Reports" },
  { to: "/admin", icon: ShieldAlert, label: "Admin", adminOnly: true },
  { to: "/settings", icon: SettingsIcon, label: "Settings" },
]

function stripFirstSegment(pathname: string): string {
  const segments = pathname.split("/").filter(Boolean)
  return segments.length > 0 ? `/${segments[0]}` : "/"
}

export default function Layout() {
  const { user, logout } = useAuth()
  const location = useLocation()
  const [collapsed, setCollapsed] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)

  const rootPath = stripFirstSegment(location.pathname)
  const activeItem = navItems.find(item => item.to === rootPath)
  const pageTitle = activeItem?.label || "Dashboard"
  const pageSubtitle = `espap · ${pageTitle.toLowerCase()}`

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-canvas text-white">
      {mobileOpen && (
        <div className="fixed inset-0 z-40 bg-black/50 lg:hidden" onClick={() => setMobileOpen(false)} />
      )}

      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-50 flex h-full flex-col border-r border-surface-border bg-canvas transition-all duration-200 lg:relative",
          collapsed ? "w-16" : "w-58",
          mobileOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        )}
      >
        <div className="flex h-14 items-center gap-2 px-4 border-b border-surface-border shrink-0">
          <div className="flex h-8 w-8 items-center justify-center rounded bg-surface border border-surface-border">
            <Shield size={16} className="text-sev-ok" />
          </div>
          {!collapsed && (
            <div className="flex items-center gap-1">
              <span className="text-[15px] font-semibold tracking-tight text-white">ESPAP</span>
            </div>
          )}
        </div>

        <nav className="flex-1 overflow-y-auto py-3">
          <ul className="space-y-0.5 px-2">
            {navItems.map((item) => {
              if (item.adminOnly && user?.role !== "admin") return null
              const isActive = item.to === rootPath
              return (
                <li key={item.to}>
                  <NavLink
                    to={item.to}
                    onClick={() => setMobileOpen(false)}
                    title={collapsed ? item.label : undefined}
                    className={cn(
                      "group flex w-full items-center gap-3 rounded px-2.5 py-2 text-[13px] transition-colors",
                      isActive
                        ? "bg-surface text-white border border-surface-border"
                        : "text-text-muted hover:bg-surface hover:text-white border border-transparent"
                    )}
                  >
                    <item.icon size={16} className={cn(isActive ? "text-sev-ok" : "shrink-0")} />
                    {!collapsed && (
                      <span className="flex-1 text-left truncate">{item.label}</span>
                    )}
                  </NavLink>
                </li>
              )
            })}
          </ul>

          {!collapsed && (
            <div className="mx-3 mt-4 rounded border border-surface-border bg-surface p-3">
              <div className="flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-sev-ok animate-pulse" />
                <span className="text-[11px] font-mono uppercase tracking-wider text-text-muted">Monitoring</span>
              </div>
              <div className="mt-2 text-[12px] text-white">Continuous assessment active</div>
            </div>
          )}
        </nav>

        <button
          onClick={() => setCollapsed(!collapsed)}
          className="hidden lg:flex h-9 items-center justify-center gap-2 border-t border-surface-border text-[12px] text-text-muted hover:text-white shrink-0"
        >
          {collapsed ? <ChevronRight size={14} /> : <ChevronLeft size={14} />}
          {!collapsed && <span>Collapse</span>}
        </button>

        <div className="border-t border-surface-border p-3 shrink-0">
          <div className="flex items-center gap-2.5 px-2">
            <div className="flex h-7 w-7 items-center justify-center rounded border border-surface-border bg-surface shrink-0">
              <User2 size={14} className="text-text-muted" />
            </div>
            {!collapsed && (
              <>
                <div className="flex-1 min-w-0">
                  <p className="text-[12px] text-white truncate">{user?.full_name || user?.username}</p>
                  <p className="text-[10px] font-mono text-text-dim uppercase truncate">{user?.role}</p>
                </div>
                <button onClick={logout} className="p-1.5 rounded text-text-muted hover:text-sev-critical hover:bg-surface shrink-0">
                  <LogOut size={13} />
                </button>
              </>
            )}
          </div>
        </div>
      </aside>

      <div className="flex flex-1 flex-col overflow-hidden min-w-0">
        <header className="flex h-14 items-center justify-between border-b border-surface-border bg-canvas px-4 lg:px-6 shrink-0">
          <div className="flex items-center gap-4 min-w-0">
            <button
              onClick={() => setMobileOpen(!mobileOpen)}
              className="lg:hidden p-2 -ml-2 text-text-muted hover:text-white shrink-0"
            >
              {mobileOpen ? <X size={18} /> : <Menu size={18} />}
            </button>
            <div className="min-w-0">
              <h1 className="text-[15px] font-semibold text-white tracking-tight truncate">{pageTitle}</h1>
              <div className="text-[11.5px] text-text-muted font-mono truncate">{pageSubtitle}</div>
            </div>
          </div>

          <div className="flex items-center gap-3 shrink-0">
            <div className="hidden md:flex h-8 items-center gap-2 rounded border border-surface-border bg-surface px-2 w-[200px] xl:w-[280px]">
              <Search size={13} className="text-text-dim shrink-0" />
              <input
                placeholder="Search scans, findings..."
                className="flex-1 bg-transparent text-[12.5px] text-white placeholder:text-text-dim focus:outline-none min-w-0"
              />
              <kbd className="font-mono text-[10px] text-text-dim border border-surface-border px-1 rounded hidden xl:inline shrink-0">⌘K</kbd>
            </div>
            <button className="flex h-8 w-8 items-center justify-center rounded border border-surface-border bg-surface text-text-muted hover:text-white shrink-0">
              <Bell size={14} />
            </button>
            <button className="flex h-8 w-8 items-center justify-center rounded border border-surface-border bg-surface text-text-muted hover:text-white shrink-0">
              <HelpCircle size={14} />
            </button>
            <div className="hidden sm:flex h-8 items-center gap-2 rounded border border-surface-border bg-surface px-2 shrink-0">
              <User2 size={14} className="text-text-muted shrink-0" />
              <span className="text-[12.5px] text-white truncate max-w-[80px]">{user?.username || "user"}</span>
              {user?.role === "admin" && (
                <span className="font-mono text-[10px] text-sev-ok border border-sev-ok/70 bg-sev-ok/10 rounded px-1.5 py-0.5 shrink-0">ADMIN</span>
              )}
            </div>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-4 lg:p-6">
          <div className="max-w-full">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  )
}