import { useState, useEffect, useCallback } from 'react'
import {
  Shield, Users, Settings, Activity, Database, Server,
  AlertCircle, CheckCircle, XCircle, RefreshCw, Loader2
} from 'lucide-react'
import { adminApi } from '@/lib/api'
import { cn } from '@/lib/utils'
import { formatDate } from '@/lib/utils'
import type { User } from '@/types'

type Tab = 'users' | 'system'

interface SystemStats {
  total_users: number
  total_scans: number
  total_reports: number
  active_organizations: number
  api_status: string
  database_status: string
  redis_status: string
  last_backup: string
  app_version: string
  api_version: string
  last_updated: string
}

const ROLES: { value: string; label: string }[] = [
  { value: 'admin', label: 'Admin' },
  { value: 'analyst', label: 'Analyst' },
  { value: 'viewer', label: 'Viewer' },
]

export default function AdminPage() {
  const [activeTab, setActiveTab] = useState<Tab>('users')

  return (
    <div className="min-h-screen bg-slate-900 p-6 lg:p-8">
      <div className="max-w-7xl mx-auto space-y-6">

        {/* Header */}
        <div>
          <div className="flex items-center gap-3 mb-1">
            <Shield className="w-8 h-8 text-cyan-400" />
            <h1 className="text-2xl font-bold text-white">Administration</h1>
          </div>
          <p className="text-slate-400 text-sm ml-11">
            Manage users, monitor system health, and view platform statistics
          </p>
        </div>

        {/* Tabs */}
        <div className="flex gap-1 bg-slate-800/60 border border-slate-700/50 rounded-xl p-1 w-fit">
          <button
            onClick={() => setActiveTab('users')}
            className={cn(
              'flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all',
              activeTab === 'users'
                ? 'bg-cyan-600 text-white shadow-lg shadow-cyan-500/20'
                : 'text-slate-400 hover:text-white hover:bg-slate-700/50'
            )}
          >
            <Users className="w-4 h-4" />
            Users
          </button>
          <button
            onClick={() => setActiveTab('system')}
            className={cn(
              'flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all',
              activeTab === 'system'
                ? 'bg-cyan-600 text-white shadow-lg shadow-cyan-500/20'
                : 'text-slate-400 hover:text-white hover:bg-slate-700/50'
            )}
          >
            <Settings className="w-4 h-4" />
            System
          </button>
        </div>

        {/* Tab content */}
        {activeTab === 'users' ? <UsersTab /> : <SystemTab />}

      </div>
    </div>
  )
}

/* ─────────────────────── Users Tab ─────────────────────── */

function UsersTab() {
  const [users, setUsers] = useState<User[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [successMsg, setSuccessMsg] = useState('')
  const [updatingId, setUpdatingId] = useState<string | null>(null)

  const fetchUsers = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const res = await adminApi.users()
      const data = res.data?.users || res.data || []
      setUsers(Array.isArray(data) ? data : [])
    } catch (err: any) {
      setError(err?.response?.data?.message || err?.message || 'Failed to load users')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchUsers()
  }, [fetchUsers])

  const handleRoleChange = async (userId: string, role: string) => {
    setUpdatingId(userId)
    try {
      await adminApi.updateRole(userId, role)
      setUsers(prev => prev.map(u => u.id === userId ? { ...u, role: role as User['role'] } : u))
      setSuccessMsg('Role updated successfully')
      setTimeout(() => setSuccessMsg(''), 3000)
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.response?.data?.message || err?.message || 'Failed to update role')
    } finally {
      setUpdatingId(null)
    }
  }

  const handleDeactivate = async (userId: string) => {
    setUpdatingId(userId)
    try {
      await adminApi.deactivateUser(userId)
      setUsers(prev => prev.map(u => u.id === userId ? { ...u, is_active: false } : u))
      setSuccessMsg('User deactivated successfully')
      setTimeout(() => setSuccessMsg(''), 3000)
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.response?.data?.message || err?.message || 'Failed to deactivate user')
    } finally {
      setUpdatingId(null)
    }
  }

  if (loading) {
    return (
      <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-6">
        <div className="animate-pulse space-y-4">
          <div className="h-5 w-32 bg-slate-700/50 rounded" />
          <div className="h-10 w-48 bg-slate-700/50 rounded-lg" />
          <div className="space-y-3">
            {[1, 2, 3, 4].map(i => (
              <div key={i} className="h-14 bg-slate-700/30 rounded-lg" />
            ))}
          </div>
        </div>
      </div>
    )
  }

  if (error && users.length === 0) {
    return (
      <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-12 text-center">
        <AlertCircle className="w-16 h-16 text-red-400 mx-auto mb-4" />
        <h2 className="text-2xl font-bold text-white mb-2">Failed to Load Users</h2>
        <p className="text-slate-400 mb-6">{error}</p>
        <button
          onClick={fetchUsers}
          className="inline-flex items-center gap-2 px-6 py-3 bg-cyan-600 hover:bg-cyan-500 text-white rounded-xl font-medium transition-all shadow-lg shadow-cyan-500/20"
        >
          <RefreshCw className="w-4 h-4" />
          Retry
        </button>
      </div>
    )
  }

  return (
    <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-6">
      <div className="flex items-center gap-2 mb-5">
        <Users className="w-5 h-5 text-cyan-400" />
        <h2 className="text-lg font-semibold text-white">User Management</h2>
        {users.length > 0 && (
          <span className="ml-auto text-xs text-slate-500 bg-slate-700/50 px-2.5 py-1 rounded-full border border-slate-600/50">
            {users.length} user{users.length !== 1 ? 's' : ''}
          </span>
        )}
      </div>

      {/* Toast messages */}
      {successMsg && (
        <div className="mb-4 bg-emerald-900/30 border border-emerald-700/50 rounded-xl px-4 py-3 flex items-center gap-3">
          <CheckCircle className="w-5 h-5 text-emerald-400 shrink-0" />
          <p className="text-emerald-300 text-sm flex-1">{successMsg}</p>
        </div>
      )}
      {error && (
        <div className="mb-4 bg-red-900/30 border border-red-700/50 rounded-xl px-4 py-3 flex items-center gap-3">
          <XCircle className="w-5 h-5 text-red-400 shrink-0" />
          <p className="text-red-300 text-sm flex-1">{error}</p>
          <button onClick={() => setError('')} className="text-red-400 hover:text-red-300 text-sm font-medium">Dismiss</button>
        </div>
      )}

      {users.length === 0 ? (
        <div className="text-center py-12">
          <Users className="w-12 h-12 text-slate-600 mx-auto mb-3" />
          <h3 className="text-white font-medium mb-1">No users found</h3>
          <p className="text-slate-500 text-sm">There are no registered users yet.</p>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-slate-400 border-b border-slate-700">
                <th className="text-left py-3 px-4 font-medium">Username</th>
                <th className="text-left py-3 px-4 font-medium">Email</th>
                <th className="text-left py-3 px-4 font-medium">Full Name</th>
                <th className="text-left py-3 px-4 font-medium">Role</th>
                <th className="text-left py-3 px-4 font-medium">Status</th>
                <th className="text-left py-3 px-4 font-medium">Last Login</th>
                <th className="text-right py-3 px-4 font-medium">Actions</th>
              </tr>
            </thead>
            <tbody>
              {users.map(user => (
                <tr key={user.id} className="border-b border-slate-800 hover:bg-slate-800/40 transition-colors">
                  <td className="py-3 px-4">
                    <span className="text-white font-medium text-xs">{user.username}</span>
                  </td>
                  <td className="py-3 px-4 text-slate-400 text-xs">{user.email}</td>
                  <td className="py-3 px-4 text-slate-400 text-xs">{user.full_name || '—'}</td>
                  <td className="py-3 px-4">
                    <select
                      value={user.role}
                      onChange={e => handleRoleChange(user.id, e.target.value)}
                      disabled={updatingId === user.id}
                      className="bg-slate-900/60 border border-slate-600/50 rounded-lg px-2 py-1 text-xs text-white focus:outline-none focus:ring-2 focus:ring-cyan-500/50 disabled:opacity-50"
                    >
                      {ROLES.map(r => (
                        <option key={r.value} value={r.value}>{r.label}</option>
                      ))}
                    </select>
                    {updatingId === user.id && (
                      <Loader2 className="w-3 h-3 animate-spin text-cyan-400 inline ml-1" />
                    )}
                  </td>
                  <td className="py-3 px-4">
                    <span className={cn(
                      'inline-flex items-center gap-1 text-[10px] font-semibold uppercase tracking-wider px-2.5 py-1 rounded-full border',
                      user.is_active
                        ? 'bg-emerald-900/40 text-emerald-300 border-emerald-700/50'
                        : 'bg-red-900/40 text-red-300 border-red-700/50'
                    )}>
                      {user.is_active ? (
                        <><CheckCircle className="w-3 h-3" /> Active</>
                      ) : (
                        <><XCircle className="w-3 h-3" /> Inactive</>
                      )}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-slate-500 text-xs">
                    {user.last_login ? formatDate(user.last_login) : 'Never'}
                  </td>
                  <td className="py-3 px-4 text-right">
                    {user.is_active && (
                      <button
                        onClick={() => handleDeactivate(user.id)}
                        disabled={updatingId === user.id}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-medium text-red-300 bg-red-900/30 border border-red-700/50 hover:bg-red-900/50 transition-colors disabled:opacity-50"
                      >
                        {updatingId === user.id ? (
                          <Loader2 className="w-3 h-3 animate-spin" />
                        ) : (
                          <XCircle className="w-3 h-3" />
                        )}
                        Deactivate
                      </button>
                    )}
                    {!user.is_active && (
                      <span className="text-xs text-slate-500">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

/* ─────────────────────── System Tab ─────────────────────── */

function SystemTab() {
  const [stats, setStats] = useState<SystemStats | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const fetchStats = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const res = await adminApi.stats()
      setStats(res.data)
    } catch (err: any) {
      setError(err?.response?.data?.message || err?.message || 'Failed to load system stats')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchStats()
  }, [fetchStats])

  if (loading) {
    return (
      <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-6">
        <div className="animate-pulse space-y-6">
          <div className="h-5 w-40 bg-slate-700/50 rounded" />
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            {[1, 2, 3, 4].map(i => (
              <div key={i} className="h-24 bg-slate-700/30 rounded-xl" />
            ))}
          </div>
          <div className="h-5 w-40 bg-slate-700/50 rounded" />
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {[1, 2, 3].map(i => (
              <div key={i} className="h-20 bg-slate-700/30 rounded-xl" />
            ))}
          </div>
          <div className="h-5 w-40 bg-slate-700/50 rounded" />
          <div className="h-20 bg-slate-700/30 rounded-xl" />
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-12 text-center">
        <AlertCircle className="w-16 h-16 text-red-400 mx-auto mb-4" />
        <h2 className="text-2xl font-bold text-white mb-2">Failed to Load System Stats</h2>
        <p className="text-slate-400 mb-6">{error}</p>
        <button
          onClick={fetchStats}
          className="inline-flex items-center gap-2 px-6 py-3 bg-cyan-600 hover:bg-cyan-500 text-white rounded-xl font-medium transition-all shadow-lg shadow-cyan-500/20"
        >
          <RefreshCw className="w-4 h-4" />
          Retry
        </button>
      </div>
    )
  }

  if (!stats) return null

  const healthItems = [
    { label: 'API Status', value: stats.api_status, ok: stats.api_status === 'online' },
    { label: 'Database Status', value: stats.database_status, ok: stats.database_status === 'connected' },
    { label: 'Redis Status', value: stats.redis_status, ok: stats.redis_status === 'connected' },
  ]

  return (
    <div className="space-y-6">
      {/* Statistics Cards */}
      <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-6">
        <div className="flex items-center gap-2 mb-5">
          <Activity className="w-5 h-5 text-cyan-400" />
          <h2 className="text-lg font-semibold text-white">Platform Statistics</h2>
        </div>
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard icon={Users} label="Total Users" value={stats.total_users} color="text-blue-400" />
          <StatCard icon={Activity} label="Total Scans" value={stats.total_scans} color="text-purple-400" />
          <StatCard icon={Shield} label="Reports Generated" value={stats.total_reports} color="text-amber-400" />
          <StatCard icon={Server} label="Active Organizations" value={stats.active_organizations} color="text-emerald-400" />
        </div>
      </div>

      {/* System Health */}
      <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-6">
        <div className="flex items-center gap-2 mb-5">
          <Database className="w-5 h-5 text-cyan-400" />
          <h2 className="text-lg font-semibold text-white">System Health</h2>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {healthItems.map(item => (
            <div key={item.label} className="bg-slate-900/60 border border-slate-700/50 rounded-xl p-4 flex items-center justify-between">
              <div className="flex items-center gap-3">
                {item.ok
                  ? <CheckCircle className="w-5 h-5 text-emerald-400" />
                  : <XCircle className="w-5 h-5 text-red-400" />
                }
                <div>
                  <p className="text-white text-sm font-medium">{item.label}</p>
                  <p className={cn('text-xs capitalize', item.ok ? 'text-emerald-400' : 'text-red-400')}>
                    {item.value}
                  </p>
                </div>
              </div>
              <span className={cn(
                'w-2 h-2 rounded-full',
                item.ok ? 'bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.5)]' : 'bg-red-400 shadow-[0_0_8px_rgba(248,113,113,0.5)]'
              )} />
            </div>
          ))}
        </div>
        <div className="mt-4 bg-slate-900/60 border border-slate-700/50 rounded-xl p-4 flex items-center gap-3">
          <Server className="w-5 h-5 text-slate-400" />
          <div>
            <p className="text-white text-sm font-medium">Last Backup</p>
            <p className="text-slate-400 text-xs">
              {stats.last_backup ? new Date(stats.last_backup).toLocaleString() : 'Never'}
            </p>
          </div>
        </div>
      </div>

      {/* Version Info */}
      <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-6">
        <div className="flex items-center gap-2 mb-5">
          <Settings className="w-5 h-5 text-cyan-400" />
          <h2 className="text-lg font-semibold text-white">Version Information</h2>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-slate-900/60 border border-slate-700/50 rounded-xl p-4">
            <p className="text-slate-400 text-xs font-medium uppercase tracking-wider mb-1">App Version</p>
            <p className="text-white text-lg font-bold">{stats.app_version || '1.0.0'}</p>
          </div>
          <div className="bg-slate-900/60 border border-slate-700/50 rounded-xl p-4">
            <p className="text-slate-400 text-xs font-medium uppercase tracking-wider mb-1">API Version</p>
            <p className="text-white text-lg font-bold">{stats.api_version || 'v1'}</p>
          </div>
          <div className="bg-slate-900/60 border border-slate-700/50 rounded-xl p-4">
            <p className="text-slate-400 text-xs font-medium uppercase tracking-wider mb-1">Last Updated</p>
            <p className="text-white text-lg font-bold">
              {stats.last_updated ? new Date(stats.last_updated).toLocaleDateString() : '—'}
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}

/* ─────────────────────── Shared components ─────────────────────── */

function StatCard({ icon: Icon, label, value, color }: {
  icon: React.ElementType
  label: string
  value: number
  color: string
}) {
  return (
    <div className="bg-slate-900/60 border border-slate-700/50 rounded-xl p-4">
      <div className="flex items-center gap-2 mb-2">
        <Icon className={`w-4 h-4 ${color}`} />
        <span className="text-slate-400 text-xs font-medium uppercase tracking-wider">{label}</span>
      </div>
      <p className={`text-2xl font-bold ${color}`}>{value}</p>
    </div>
  )
}
