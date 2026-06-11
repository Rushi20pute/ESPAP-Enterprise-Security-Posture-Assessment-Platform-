import { useState, useEffect } from 'react';
import {
  Shield, ShieldAlert, Activity, TrendingUp, AlertTriangle,
  CheckCircle, XCircle, BarChart3, Server, Globe, Mail, Cloud, Lock, RefreshCw
} from 'lucide-react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from 'recharts';
import { dashboardApi } from '@/lib/api';

interface Overview {
  overall_score: number;
  overall_grade: string;
  risk_level: string;
  total_scans: number;
  critical_findings: number;
  high_findings: number;
  medium_findings: number;
  low_findings: number;
}

interface ModuleScore {
  name: string;
  score: number;
  grade: string;
  risk_level: string;
}

interface TrendPoint {
  date: string;
  score: number;
}

interface HeatmapItem {
  category: string;
  critical: number;
  high: number;
  medium: number;
  low: number;
}

interface RecentScan {
  id: string;
  target: string;
  type: string;
  status: 'completed' | 'running' | 'failed' | 'pending';
  score: number;
  date: string;
}

interface DashboardData {
  overview: Overview;
  modules: ModuleScore[];
  trends: TrendPoint[];
  heatmap: HeatmapItem[];
  recent_scans: RecentScan[];
}

const moduleIcons: Record<string, React.ElementType> = {
  Web: Globe,
  SSL: Lock,
  Email: Mail,
  DNS: Server,
  Cloud: Cloud,
};

const statusIcon: Record<string, React.ElementType> = {
  completed: CheckCircle,
  running: Activity,
  failed: XCircle,
  pending: AlertTriangle,
};

const statusColor: Record<string, string> = {
  completed: 'text-emerald-400 bg-emerald-900/30 border-emerald-700/50',
  running: 'text-blue-400 bg-blue-900/30 border-blue-700/50',
  failed: 'text-red-400 bg-red-900/30 border-red-700/50',
  pending: 'text-yellow-400 bg-yellow-900/30 border-yellow-700/50',
};

const riskColor: Record<string, string> = {
  low: 'text-emerald-400',
  medium: 'text-yellow-400',
  high: 'text-orange-400',
  critical: 'text-red-400',
};

export default function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchData = async () => {
    setLoading(true);
    setError('');
    try {
      const [overviewRes, modulesRes, trendsRes, heatmapRes] = await Promise.all([
        dashboardApi.overview(),
        dashboardApi.modules(),
        dashboardApi.trends(),
        dashboardApi.heatmap(),
      ]);
      setData({
        overview: overviewRes.data,
        modules: modulesRes.data.modules || [],
        trends: trendsRes.data.trends || [],
        heatmap: heatmapRes.data.heatmap || [],
        recent_scans: [],
      });
    } catch (err: any) {
      setError(err?.response?.data?.message || err?.message || 'Failed to load dashboard.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 border-4 border-cyan-500 border-t-transparent rounded-full animate-spin" />
          <p className="text-slate-400 text-sm">Loading dashboard…</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center">
        <div className="bg-slate-800 border border-slate-700 rounded-2xl p-8 text-center max-w-md">
          <AlertTriangle className="w-12 h-12 text-red-400 mx-auto mb-4" />
          <p className="text-red-300 mb-4">{error}</p>
          <button
            onClick={fetchData}
            className="inline-flex items-center gap-2 px-4 py-2 bg-cyan-600 hover:bg-cyan-500 text-white rounded-lg transition-colors"
          >
            <RefreshCw className="w-4 h-4" />
            Retry
          </button>
        </div>
      </div>
    );
  }

  if (!data) return null;

  const { overview, modules, trends, heatmap, recent_scans } = data;

  const scoreColor = overview.overall_score >= 80
    ? 'text-emerald-400'
    : overview.overall_score >= 60
      ? 'text-yellow-400'
      : overview.overall_score >= 40
        ? 'text-orange-400'
        : 'text-red-400';

  const scoreRingColor = overview.overall_score >= 80
    ? 'from-emerald-500 to-emerald-400'
    : overview.overall_score >= 60
      ? 'from-yellow-500 to-yellow-400'
      : overview.overall_score >= 40
        ? 'from-orange-500 to-orange-400'
        : 'from-red-500 to-red-400';

  const gradeColor = overview.overall_grade === 'A'
    ? 'text-emerald-400'
    : overview.overall_grade === 'B'
      ? 'text-blue-400'
      : overview.overall_grade === 'C'
        ? 'text-yellow-400'
        : overview.overall_grade === 'D'
          ? 'text-orange-400'
          : 'text-red-400';

  return (
    <div className="min-h-screen bg-slate-900 p-6 lg:p-8">
      <div className="max-w-7xl mx-auto space-y-6">

        {/* Header */}
        <div className="flex items-center gap-3 mb-2">
          <Shield className="w-8 h-8 text-cyan-400" />
          <h1 className="text-2xl font-bold text-white">Dashboard</h1>
        </div>

        {/* Top Section: Score + Stats */}
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          {/* Score Card */}
          <div className="lg:col-span-1 bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-6 flex flex-col items-center justify-center">
            <div className="relative w-32 h-32 mb-4">
              <div className={`absolute inset-0 rounded-full bg-gradient-to-br ${scoreRingColor} opacity-20`} />
              <div className="absolute inset-2 rounded-full bg-slate-800 flex items-center justify-center">
                <div className="text-center">
                  <p className={`text-4xl font-bold ${scoreColor}`}>{overview.overall_score}</p>
                  <p className="text-slate-400 text-xs uppercase tracking-wider">Score</p>
                </div>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <span className={`text-3xl font-bold ${gradeColor}`}>{overview.overall_grade}</span>
              <span className={`capitalize text-sm font-medium ${riskColor[overview.risk_level] || 'text-slate-400'}`}>
                <ShieldAlert className="w-4 h-4 inline mr-1" />
                {overview.risk_level}
              </span>
            </div>
          </div>

          {/* Stats Cards */}
          <div className="lg:col-span-3 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
            <StatCard icon={BarChart3} label="Total Scans" value={overview.total_scans} color="text-blue-400" />
            <StatCard icon={XCircle} label="Critical" value={overview.critical_findings} color="text-red-400" />
            <StatCard icon={AlertTriangle} label="High" value={overview.high_findings} color="text-orange-400" />
            <StatCard icon={AlertTriangle} label="Medium" value={overview.medium_findings} color="text-yellow-400" />
            <StatCard icon={CheckCircle} label="Low" value={overview.low_findings} color="text-emerald-400" />
          </div>
        </div>

        {/* Module Scores */}
        <SectionCard icon={Shield} title="Module Scores">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
            {modules.map((mod) => {
              const Icon = moduleIcons[mod.name] || Shield;
              return (
                <div key={mod.name} className="bg-slate-900/60 border border-slate-700/50 rounded-xl p-4">
                  <div className="flex items-center gap-2 mb-3">
                    <Icon className="w-5 h-5 text-cyan-400" />
                    <span className="text-white font-medium text-sm">{mod.name}</span>
                  </div>
                  <p className={`text-2xl font-bold ${riskColor[mod.risk_level] || 'text-white'}`}>{mod.score}</p>
                  <div className="flex items-center gap-2 mt-1">
                    <span className="text-slate-400 text-sm">{mod.grade}</span>
                    <span className={`text-xs capitalize ${riskColor[mod.risk_level] || 'text-slate-400'}`}>
                      {mod.risk_level}
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        </SectionCard>

        {/* Trend Chart */}
        <SectionCard icon={TrendingUp} title="Score Trend (Last 30 Days)">
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="date" stroke="#64748b" tick={{ fontSize: 12 }} />
                <YAxis domain={[0, 100]} stroke="#64748b" tick={{ fontSize: 12 }} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px' }}
                  labelStyle={{ color: '#94a3b8' }}
                />
                <Line
                  type="monotone"
                  dataKey="score"
                  stroke="#06b6d4"
                  strokeWidth={2}
                  dot={{ fill: '#06b6d4', strokeWidth: 2, r: 4 }}
                  activeDot={{ r: 6, fill: '#06b6d4' }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>

        {/* Heatmap */}
        <SectionCard icon={BarChart3} title="Risk Heatmap">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-slate-400 border-b border-slate-700">
                  <th className="text-left py-3 px-4 font-medium">Category</th>
                  <th className="text-center py-3 px-4 font-medium text-red-400">Critical</th>
                  <th className="text-center py-3 px-4 font-medium text-orange-400">High</th>
                  <th className="text-center py-3 px-4 font-medium text-yellow-400">Medium</th>
                  <th className="text-center py-3 px-4 font-medium text-emerald-400">Low</th>
                </tr>
              </thead>
              <tbody>
                {heatmap.map((item) => (
                  <tr key={item.category} className="border-b border-slate-800 hover:bg-slate-800/40 transition-colors">
                    <td className="py-3 px-4 text-white font-medium">{item.category}</td>
                    <td className="py-3 px-4 text-center">
                      <span className="inline-block min-w-[2rem] px-2 py-0.5 rounded bg-red-900/40 text-red-300 text-xs font-medium">
                        {item.critical}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-center">
                      <span className="inline-block min-w-[2rem] px-2 py-0.5 rounded bg-orange-900/40 text-orange-300 text-xs font-medium">
                        {item.high}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-center">
                      <span className="inline-block min-w-[2rem] px-2 py-0.5 rounded bg-yellow-900/40 text-yellow-300 text-xs font-medium">
                        {item.medium}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-center">
                      <span className="inline-block min-w-[2rem] px-2 py-0.5 rounded bg-emerald-900/40 text-emerald-300 text-xs font-medium">
                        {item.low}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </SectionCard>

        {/* Recent Scans */}
        <SectionCard icon={Activity} title="Recent Scans">
          <div className="space-y-3">
            {recent_scans.map((scan) => {
              const StatusIcon = statusIcon[scan.status] || Activity;
              return (
                <div key={scan.id} className="flex items-center justify-between bg-slate-900/60 border border-slate-700/50 rounded-lg px-4 py-3">
                  <div className="flex items-center gap-3">
                    <StatusIcon className={`w-5 h-5 ${statusColor[scan.status]?.split(' ')[0] || 'text-slate-400'}`} />
                    <div>
                      <p className="text-white text-sm font-medium">{scan.target}</p>
                      <p className="text-slate-500 text-xs">{scan.type} · {scan.date}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-white font-semibold text-sm">{scan.score}</span>
                    <span className={`text-xs px-2.5 py-1 rounded-full border font-medium ${statusColor[scan.status] || 'text-slate-400 border-slate-600'}`}>
                      {scan.status}
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        </SectionCard>

      </div>
    </div>
  );
}

// ── Sub-components ──────────────────────────────────────────────

function StatCard({ icon: Icon, label, value, color }: {
  icon: React.ElementType;
  label: string;
  value: number;
  color: string;
}) {
  return (
    <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-xl p-4">
      <div className="flex items-center gap-2 mb-2">
        <Icon className={`w-4 h-4 ${color}`} />
        <span className="text-slate-400 text-xs font-medium uppercase tracking-wider">{label}</span>
      </div>
      <p className={`text-2xl font-bold ${color}`}>{value}</p>
    </div>
  );
}

function SectionCard({ icon: Icon, title, children }: {
  icon: React.ElementType;
  title: string;
  children: React.ReactNode;
}) {
  return (
    <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-6">
      <div className="flex items-center gap-2 mb-5">
        <Icon className="w-5 h-5 text-cyan-400" />
        <h2 className="text-lg font-semibold text-white">{title}</h2>
      </div>
      {children}
    </div>
  );
}
