import { useState, useEffect, useMemo, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Shield, Globe, MapPin, Link as LinkIcon, Cloud,
  AlertTriangle, CheckCircle, XCircle, ChevronDown, ChevronRight,
  FileText, Download, Filter, Search, ArrowLeft,
  Server, Mail, Lock, Loader2, RefreshCw, Clock, Activity,
  Info, ChevronUp
} from 'lucide-react'
import { scansApi, reportsApi } from '@/lib/api'
import { cn } from '@/lib/utils'
import type { Scan, ScanResult, ScanFinding } from '@/types'

const MODULE_ICONS: Record<string, React.ElementType> = {
  web: Globe, ssl: Lock, email: Mail, dns: Server, cloud: Cloud,
  Web: Globe, SSL: Lock, Email: Mail, DNS: Server, Cloud: Cloud,
}

const SEVERITY_LEVELS = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO']

const SEVERITY_CONFIG: Record<string, { color: string; bg: string; border: string; icon: React.ElementType }> = {
  CRITICAL: { color: 'text-red-400', bg: 'bg-red-900/30', border: 'border-red-700/50', icon: XCircle },
  HIGH: { color: 'text-orange-400', bg: 'bg-orange-900/30', border: 'border-orange-700/50', icon: AlertTriangle },
  MEDIUM: { color: 'text-yellow-400', bg: 'bg-yellow-900/30', border: 'border-yellow-700/50', icon: AlertTriangle },
  LOW: { color: 'text-emerald-400', bg: 'bg-emerald-900/30', border: 'border-emerald-700/50', icon: CheckCircle },
  INFO: { color: 'text-blue-400', bg: 'bg-blue-900/30', border: 'border-blue-700/50', icon: Info },
}

const RISK_COLORS: Record<string, string> = {
  critical: 'text-red-400', high: 'text-orange-400', medium: 'text-yellow-400', low: 'text-emerald-400',
}

const STATUS_STYLES: Record<string, string> = {
  completed: 'text-emerald-400 bg-emerald-900/30 border-emerald-700/50',
  running: 'text-blue-400 bg-blue-900/30 border-blue-700/50',
  failed: 'text-red-400 bg-red-900/30 border-red-700/50',
  pending: 'text-yellow-400 bg-yellow-900/30 border-yellow-700/50',
}

const SEVERITY_WEIGHT: Record<string, number> = {
  CRITICAL: 5, HIGH: 4, MEDIUM: 3, LOW: 2, INFO: 1,
}

function getGradeColor(grade: string): string {
  const colors: Record<string, string> = { A: 'text-emerald-400', B: 'text-blue-400', C: 'text-yellow-400', D: 'text-orange-400', F: 'text-red-400' }
  return colors[grade] || 'text-slate-400'
}

function getScoreColor(score: number): string {
  if (score >= 80) return 'text-emerald-400'
  if (score >= 60) return 'text-yellow-400'
  if (score >= 40) return 'text-orange-400'
  return 'text-red-400'
}

function getScoreRingGradient(score: number): string {
  if (score >= 80) return 'from-emerald-500 to-emerald-400'
  if (score >= 60) return 'from-yellow-500 to-yellow-400'
  if (score >= 40) return 'from-orange-500 to-orange-400'
  return 'from-red-500 to-red-400'
}

function formatDate(date: string): string {
  return new Date(date).toLocaleDateString('en-US', {
    year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit',
  })
}

export default function ScanDetailPage() {
  const { scanId } = useParams<{ scanId: string }>()
  const navigate = useNavigate()

  const [scanData, setScanData] = useState<Scan | null>(null)
  const [moduleResults, setModuleResults] = useState<ScanResult[]>([])
  const [findings, setFindings] = useState<ScanFinding[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notFound, setNotFound] = useState(false)
  const [reportGenerated, setReportGenerated] = useState(false)

  const [severityFilter, setSeverityFilter] = useState<string[]>(['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO'])
  const [categoryFilter, setCategoryFilter] = useState('all')
  const [sortBy, setSortBy] = useState<'severity' | 'category' | 'title'>('severity')
  const [searchQuery, setSearchQuery] = useState('')
  const [expandedFindings, setExpandedFindings] = useState<Set<string>>(new Set())

  const intervalRef = useRef<number | null>(null)

  const overallScore = useMemo(() => {
    if (moduleResults.length === 0) return 0
    return Math.round(moduleResults.reduce((s, r) => s + (r.score ?? 0), 0) / moduleResults.length)
  }, [moduleResults])

  const overallGrade = useMemo(() => {
    const s = overallScore
    if (s >= 90) return 'A'
    if (s >= 75) return 'B'
    if (s >= 60) return 'C'
    if (s >= 40) return 'D'
    return 'F'
  }, [overallScore])

  const categories = useMemo(() => {
    const cats = new Set(findings.map(f => f.category))
    return ['all', ...Array.from(cats).sort()]
  }, [findings])

  const filteredFindings = useMemo(() => {
    return findings.filter(f => {
      if (!severityFilter.includes(f.severity)) return false
      if (categoryFilter !== 'all' && f.category !== categoryFilter) return false
      if (searchQuery) {
        const q = searchQuery.toLowerCase()
        if (!f.title.toLowerCase().includes(q) && !f.description.toLowerCase().includes(q)) return false
      }
      return true
    })
  }, [findings, severityFilter, categoryFilter, searchQuery])

  const sortedFindings = useMemo(() => {
    return [...filteredFindings].sort((a, b) => {
      if (sortBy === 'severity') return (SEVERITY_WEIGHT[b.severity] || 0) - (SEVERITY_WEIGHT[a.severity] || 0)
      if (sortBy === 'category') return a.category.localeCompare(b.category)
      return a.title.localeCompare(b.title)
    })
  }, [filteredFindings, sortBy])

  const severityCounts = useMemo(() => ({
    CRITICAL: findings.filter(f => f.severity === 'CRITICAL').length,
    HIGH: findings.filter(f => f.severity === 'HIGH').length,
    MEDIUM: findings.filter(f => f.severity === 'MEDIUM').length,
    LOW: findings.filter(f => f.severity === 'LOW').length,
    INFO: findings.filter(f => f.severity === 'INFO').length,
  }), [findings])

  const toggleSeverity = (sev: string) => {
    setSeverityFilter(prev =>
      prev.includes(sev) ? prev.filter(s => s !== sev) : [...prev, sev]
    )
  }

  const toggleExpanded = (findingId: string) => {
    setExpandedFindings(prev => {
      const next = new Set(prev)
      if (next.has(findingId)) next.delete(findingId)
      else next.add(findingId)
      return next
    })
  }

  useEffect(() => {
    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current)
    }
  }, [])

  useEffect(() => {
    if (!scanId) return

    const fetchData = async () => {
      try {
        setLoading(true)
        setError('')
        setNotFound(false)

        const scanRes = await scansApi.get(scanId)
        const scan: Scan = scanRes.data
        setScanData(scan)

        if (scan.status === 'completed') {
          const [resultsRes, findingsRes] = await Promise.all([
            scansApi.getResults(scanId),
            scansApi.getFindings(scanId),
          ])
          setModuleResults(resultsRes.data || [])
          setFindings(findingsRes.data || [])
          setLoading(false)
        } else if (scan.status === 'failed') {
          setError(scan.error_message || 'Scan failed')
          setLoading(false)
        } else {
          setLoading(false)
          startPolling(scanId)
        }
      } catch (err: any) {
        if (err?.response?.status === 404) {
          setNotFound(true)
        } else {
          setError(err?.response?.data?.detail || err?.response?.data?.message || err?.message || 'Failed to load scan details')
        }
        setLoading(false)
      }
    }

    const startPolling = (id: string) => {
      if (intervalRef.current) clearInterval(intervalRef.current)
      intervalRef.current = window.setInterval(async () => {
        try {
          const res = await scansApi.get(id)
          const scan: Scan = res.data
          setScanData(scan)

          if (scan.status === 'completed') {
            if (intervalRef.current) clearInterval(intervalRef.current)
            intervalRef.current = null
            const [resultsRes, findingsRes] = await Promise.all([
              scansApi.getResults(id),
              scansApi.getFindings(id),
            ])
            setModuleResults(resultsRes.data || [])
            setFindings(findingsRes.data || [])
          } else if (scan.status === 'failed') {
            if (intervalRef.current) clearInterval(intervalRef.current)
            intervalRef.current = null
            setError(scan.error_message || 'Scan failed')
          }
        } catch {
          if (intervalRef.current) clearInterval(intervalRef.current)
          intervalRef.current = null
          setError('Failed to poll scan status')
        }
      }, 3000)
    }

    fetchData()
  }, [scanId])

  const handleGenerateReport = async () => {
    if (!scanId) return
    try {
      await reportsApi.generate(scanId, 'technical', 'pdf')
      setReportGenerated(true)
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.response?.data?.message || err?.message || 'Failed to generate report')
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 border-4 border-cyan-500 border-t-transparent rounded-full animate-spin" />
          <p className="text-slate-400 text-sm">Loading scan details...</p>
        </div>
      </div>
    )
  }

  if (notFound) {
    return (
      <div className="min-h-screen bg-slate-900 p-6 lg:p-8">
        <div className="max-w-3xl mx-auto">
          <button onClick={() => navigate('/scanner')} className="flex items-center gap-2 text-slate-400 hover:text-white transition-colors mb-6">
            <ArrowLeft className="w-4 h-4" /> Back to Scanner
          </button>
          <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-12 text-center">
            <XCircle className="w-16 h-16 text-red-400 mx-auto mb-4" />
            <h2 className="text-2xl font-bold text-white mb-2">Scan Not Found</h2>
            <p className="text-slate-400 mb-6">The scan you are looking for does not exist or has been deleted.</p>
            <button onClick={() => navigate('/scanner')} className="px-6 py-3 bg-cyan-600 hover:bg-cyan-500 text-white rounded-xl font-medium transition-all">
              Go to Scanner
            </button>
          </div>
        </div>
      </div>
    )
  }

  if (error && !scanData) {
    return (
      <div className="min-h-screen bg-slate-900 p-6 lg:p-8">
        <div className="max-w-3xl mx-auto">
          <button onClick={() => navigate('/scanner')} className="flex items-center gap-2 text-slate-400 hover:text-white transition-colors mb-6">
            <ArrowLeft className="w-4 h-4" /> Back to Scanner
          </button>
          <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-12 text-center">
            <AlertTriangle className="w-16 h-16 text-red-400 mx-auto mb-4" />
            <h2 className="text-2xl font-bold text-white mb-2">Error Loading Scan</h2>
            <p className="text-slate-400 mb-6">{error}</p>
            <button
              onClick={() => window.location.reload()}
              className="inline-flex items-center gap-2 px-6 py-3 bg-cyan-600 hover:bg-cyan-500 text-white rounded-xl font-medium transition-all"
            >
              <RefreshCw className="w-4 h-4" /> Retry
            </button>
          </div>
        </div>
      </div>
    )
  }

  if (!scanData) return null

  const isRunning = scanData.status === 'running' || scanData.status === 'pending'
  const isCompleted = scanData.status === 'completed'
  const isFailed = scanData.status === 'failed'

  return (
    <div className="min-h-screen bg-slate-900 p-6 lg:p-8">
      <div className="max-w-5xl mx-auto space-y-6">

        <button onClick={() => navigate('/scanner')} className="flex items-center gap-2 text-slate-400 hover:text-white transition-colors">
          <ArrowLeft className="w-4 h-4" /> Back to Scanner
        </button>

        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-cyan-500 to-cyan-600 flex items-center justify-center">
              <Shield className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-white">Scan Detail</h1>
              <p className="text-slate-400 text-sm">{scanData.target_value}</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <span className={cn(
              'text-xs px-3 py-1.5 rounded-full border font-medium capitalize',
              STATUS_STYLES[scanData.status] || 'text-slate-400 border-slate-700'
            )}>
              {scanData.status}
            </span>
            {scanData.completed_at && (
              <span className="text-slate-500 text-xs">{formatDate(scanData.completed_at)}</span>
            )}
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          <span className="text-xs px-3 py-1 rounded-full bg-slate-800/60 border border-slate-700/50 text-slate-300 capitalize">
            {scanData.target_type.replace('_', ' ')}
          </span>
          <span className="text-xs px-3 py-1 rounded-full bg-slate-800/60 border border-slate-700/50 text-slate-300">
            {scanData.scan_type.replace('_', ' ').toUpperCase()}
          </span>
          {scanData.started_at && (
            <span className="text-xs px-3 py-1 rounded-full bg-slate-800/60 border border-slate-700/50 text-slate-400">
              Started {formatDate(scanData.started_at)}
            </span>
          )}
        </div>

        {isRunning && (
          <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-8 text-center">
            <div className="relative flex items-center justify-center w-16 h-16 mx-auto mb-4">
              <div className="absolute inset-0 rounded-full border-2 border-cyan-500/30 animate-ping" />
              <div className="absolute inset-2 rounded-full border-2 border-cyan-500/40" />
              <Loader2 className="w-6 h-6 text-cyan-400 animate-spin" />
            </div>
            <h2 className="text-xl font-bold text-white mb-2">Scan in Progress</h2>
            <p className="text-slate-400 text-sm">
              {scanData.status === 'pending' ? 'Waiting for scan to start...' : 'Scan is currently running. Results will appear automatically.'}
            </p>
          </div>
        )}

        {isFailed && (
          <div className="bg-red-900/20 border border-red-700/50 rounded-2xl p-6">
            <div className="flex items-start gap-4">
              <XCircle className="w-8 h-8 text-red-400 shrink-0" />
              <div>
                <h2 className="text-lg font-semibold text-red-300">Scan Failed</h2>
                <p className="text-red-400/80 text-sm mt-1">{error || scanData.error_message || 'The scan did not complete successfully.'}</p>
              </div>
            </div>
          </div>
        )}

        {isCompleted && (
          <>
            <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-6 lg:p-8">
              <div className="flex flex-col lg:flex-row items-center gap-8">
                <div className="relative w-44 h-44 shrink-0">
                  <div className={cn(
                    'absolute inset-0 rounded-full bg-gradient-to-br opacity-20',
                    getScoreRingGradient(overallScore)
                  )} />
                  <div className="absolute inset-3 rounded-full bg-slate-800 flex items-center justify-center border border-slate-700/50">
                    <div className="text-center">
                      <p className={cn('text-5xl font-bold', getScoreColor(overallScore))}>{overallScore}</p>
                      <p className="text-slate-400 text-xs uppercase tracking-wider mt-1">Overall</p>
                    </div>
                  </div>
                </div>
                <div className="text-center lg:text-left flex-1">
                  <div className="flex items-center gap-3 justify-center lg:justify-start">
                    <span className={cn('text-4xl font-bold', getGradeColor(overallGrade))}>{overallGrade}</span>
                    <span className="text-slate-500 text-2xl">·</span>
                    <span className={cn('text-xl capitalize font-medium',
                      overallScore >= 80 ? 'text-emerald-400' :
                      overallScore >= 60 ? 'text-yellow-400' :
                      overallScore >= 40 ? 'text-orange-400' : 'text-red-400'
                    )}>
                      {overallScore >= 80 ? 'Low Risk' : overallScore >= 60 ? 'Medium Risk' : overallScore >= 40 ? 'High Risk' : 'Critical Risk'}
                    </span>
                  </div>
                  <div className="flex flex-wrap gap-2 justify-center lg:justify-start mt-4">
                    {SEVERITY_LEVELS.map(sev => (
                      <div key={sev} className={cn(
                        'flex items-center gap-1.5 px-3 py-1.5 rounded-lg border text-sm',
                        SEVERITY_CONFIG[sev]?.bg, SEVERITY_CONFIG[sev]?.border
                      )}>
                        <span className={cn('font-bold', SEVERITY_CONFIG[sev]?.color)}>{severityCounts[sev as keyof typeof severityCounts]}</span>
                        <span className="text-slate-400 text-xs">{sev}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>

            <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-6">
              <div className="flex items-center gap-2 mb-5">
                <Shield className="w-5 h-5 text-cyan-400" />
                <h2 className="text-lg font-semibold text-white">Module Results</h2>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
                {moduleResults.map(result => {
                  const Icon = MODULE_ICONS[result.module] || MODULE_ICONS[result.module.toLowerCase()] || Shield
                  return (
                    <div key={result.id} className="bg-slate-900/60 border border-slate-700/50 rounded-xl p-4 hover:border-slate-600/50 transition-colors">
                      <div className="flex items-center gap-2 mb-3">
                        <Icon className="w-5 h-5 text-cyan-400" />
                        <span className="text-white font-medium text-sm capitalize">{result.module}</span>
                      </div>
                      <p className={cn('text-2xl font-bold', getScoreColor(result.score ?? 0))}>{result.score ?? "N/A"}</p>
                      <div className="flex items-center gap-2 mt-1">
                        <span className="text-slate-400 text-sm font-medium">{result.grade}</span>
                        <span className={cn('text-xs capitalize font-medium', RISK_COLORS[result.risk_level || ""] || 'text-slate-400')}>
                          {result.risk_level}
                        </span>
                      </div>
                      <p className="text-slate-500 text-xs mt-2">
                        {result.findings_count} finding{result.findings_count !== 1 ? 's' : ''}
                      </p>
                    </div>
                  )
                })}
              </div>
            </div>

            <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-6">
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
                <div className="flex items-center gap-2">
                  <AlertTriangle className="w-5 h-5 text-cyan-400" />
                  <h2 className="text-lg font-semibold text-white">Findings</h2>
                  <span className="text-slate-500 text-sm">({findings.length})</span>
                </div>
                {reportGenerated ? (
                  <div className="flex items-center gap-2 text-emerald-400 text-sm">
                    <CheckCircle className="w-4 h-4" /> Report generated
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={handleGenerateReport}
                    className="flex items-center gap-2 px-4 py-2 bg-slate-700/50 hover:bg-slate-600/50 border border-slate-600/50 text-white rounded-xl text-sm font-medium transition-all"
                  >
                    <FileText className="w-4 h-4" /> Generate Report
                  </button>
                )}
              </div>

              <div className="flex flex-col lg:flex-row gap-4 mb-6">
                <div className="flex flex-wrap gap-2">
                  {SEVERITY_LEVELS.map(sev => {
                    const cfg = SEVERITY_CONFIG[sev]
                    return (
                      <button
                        key={sev}
                        type="button"
                        onClick={() => toggleSeverity(sev)}
                        className={cn(
                          'flex items-center gap-1.5 px-3 py-1.5 rounded-lg border text-xs font-medium transition-all',
                          severityFilter.includes(sev)
                            ? `${cfg?.bg} ${cfg?.border} ${cfg?.color}`
                            : 'bg-slate-900/40 border-slate-700/40 text-slate-600'
                        )}
                      >
                        {severityFilter.includes(sev) ? (
                          <CheckCircle className="w-3 h-3" />
                        ) : (
                          <XCircle className="w-3 h-3" />
                        )}
                        {sev}
                      </button>
                    )
                  })}
                </div>

                <div className="flex flex-wrap gap-3">
                  <div className="relative flex-1 min-w-[160px]">
                    <Search className="w-4 h-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
                    <input
                      type="text"
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      placeholder="Search findings..."
                      className="w-full pl-9 pr-3 py-2 bg-slate-900/70 border border-slate-700/50 rounded-lg text-white text-sm placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/30"
                    />
                  </div>

                  <div className="relative">
                    <Filter className="w-4 h-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                    <select
                      value={categoryFilter}
                      onChange={(e) => setCategoryFilter(e.target.value)}
                      className="pl-9 pr-8 py-2 bg-slate-900/70 border border-slate-700/50 rounded-lg text-white text-sm appearance-none focus:outline-none focus:ring-2 focus:ring-cyan-500/30 cursor-pointer"
                    >
                      {categories.map(cat => (
                        <option key={cat} value={cat} className="bg-slate-900">
                          {cat === 'all' ? 'All Categories' : cat}
                        </option>
                      ))}
                    </select>
                    <ChevronDown className="w-3 h-3 text-slate-500 absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                  </div>

                  <div className="relative">
                    <select
                      value={sortBy}
                      onChange={(e) => setSortBy(e.target.value as typeof sortBy)}
                      className="pl-3 pr-8 py-2 bg-slate-900/70 border border-slate-700/50 rounded-lg text-white text-sm appearance-none focus:outline-none focus:ring-2 focus:ring-cyan-500/30 cursor-pointer"
                    >
                      <option value="severity" className="bg-slate-900">Sort: Severity</option>
                      <option value="category" className="bg-slate-900">Sort: Category</option>
                      <option value="title" className="bg-slate-900">Sort: Title</option>
                    </select>
                    <ChevronDown className="w-3 h-3 text-slate-500 absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                  </div>
                </div>
              </div>

              {sortedFindings.length === 0 ? (
                <div className="text-center py-10">
                  <Search className="w-10 h-10 text-slate-600 mx-auto mb-3" />
                  <p className="text-slate-400 text-sm">No findings match your filters</p>
                  <button
                    type="button"
                    onClick={() => { setSeverityFilter(['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO']); setCategoryFilter('all'); setSearchQuery('') }}
                    className="text-cyan-400 text-xs hover:text-cyan-300 mt-2 transition-colors"
                  >
                    Reset filters
                  </button>
                </div>
              ) : (
                <div className="space-y-3">
                  {sortedFindings.map(finding => {
                    const cfg = SEVERITY_CONFIG[finding.severity] || SEVERITY_CONFIG.INFO
                    const SeverityIcon = cfg.icon
                    const isExpanded = expandedFindings.has(finding.finding_id)
                    const complianceEntries = finding.compliance_mappings
                      ? Object.entries(finding.compliance_mappings)
                      : []

                    return (
                      <div
                        key={finding.finding_id}
                        className={cn(
                          'bg-slate-900/60 border rounded-xl transition-all',
                          finding.is_passed ? 'border-emerald-700/30' : 'border-slate-700/50'
                        )}
                      >
                        <button
                          type="button"
                          onClick={() => toggleExpanded(finding.finding_id)}
                          className="w-full flex items-start gap-3 p-4 text-left"
                        >
                          <div className={cn(
                            'flex items-center justify-center w-8 h-8 rounded-lg shrink-0',
                            finding.is_passed ? 'bg-emerald-900/30' : `${cfg?.bg}/40`
                          )}>
                            {finding.is_passed ? (
                              <CheckCircle className="w-4 h-4 text-emerald-400" />
                            ) : (
                              <SeverityIcon className={cn('w-4 h-4', cfg?.color)} />
                            )}
                          </div>
                          <div className="flex-1 min-w-0">
                            <div className="flex items-start justify-between gap-3">
                              <div className="min-w-0">
                                <p className="text-white font-medium text-sm truncate">{finding.title}</p>
                                <p className="text-slate-400 text-xs mt-0.5 line-clamp-2">{finding.description}</p>
                              </div>
                              <div className="flex items-center gap-2 shrink-0">
                                <span className={cn(
                                  'text-xs px-2 py-0.5 rounded-full border font-medium',
                                  finding.is_passed
                                    ? 'text-emerald-400 bg-emerald-900/30 border-emerald-700/50'
                                    : `${cfg?.color} ${cfg?.bg} ${cfg?.border}`
                                )}>
                                  {finding.is_passed ? 'PASS' : finding.severity}
                                </span>
                                {finding.cvss_score != null && (
                                  <span className="text-xs px-2 py-0.5 rounded-full bg-slate-800 border border-slate-700 text-slate-300 font-mono">
                                    CVSS {finding.cvss_score.toFixed(1)}
                                  </span>
                                )}
                              </div>
                            </div>
                            <div className="flex flex-wrap items-center gap-2 mt-2">
                              <span className="text-xs px-2 py-0.5 rounded-full bg-slate-800 border border-slate-700 text-slate-400">
                                {finding.category}
                              </span>
                              {finding.cve_id && (
                                <span className="text-xs px-2 py-0.5 rounded-full bg-red-900/20 border border-red-700/40 text-red-300 font-mono">
                                  {finding.cve_id}
                                </span>
                              )}
                              {finding.owasp_id && (
                                <span className="text-xs px-2 py-0.5 rounded-full bg-amber-900/20 border border-amber-700/40 text-amber-300 font-mono">
                                  {finding.owasp_id}
                                </span>
                              )}
                              {isExpanded ? <ChevronUp className="w-4 h-4 text-slate-500" /> : <ChevronDown className="w-4 h-4 text-slate-500" />}
                            </div>
                          </div>
                        </button>

                        {isExpanded && (
                          <div className="px-4 pb-4 pt-0 border-t border-slate-700/30 mx-4 mt-0">
                            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 pt-3">
                              {finding.remediation && (
                                <div>
                                  <h4 className="text-cyan-400 text-xs font-semibold uppercase tracking-wider mb-2">Remediation</h4>
                                  <p className="text-slate-300 text-sm">{finding.remediation}</p>
                                </div>
                              )}
                              {complianceEntries.length > 0 && (
                                <div>
                                  <h4 className="text-cyan-400 text-xs font-semibold uppercase tracking-wider mb-2">Compliance</h4>
                                  <div className="space-y-1.5">
                                    {complianceEntries.map(([framework, controls]) => (
                                      <div key={framework} className="flex items-start gap-2">
                                        <span className="text-xs px-2 py-0.5 rounded bg-purple-900/30 border border-purple-700/40 text-purple-300 font-medium whitespace-nowrap">
                                          {framework}
                                        </span>
                                        <span className="text-slate-400 text-xs">{controls.join(', ')}</span>
                                      </div>
                                    ))}
                                  </div>
                                </div>
                              )}
                            </div>
                          </div>
                        )}
                      </div>
                    )
                  })}
                </div>
              )}
            </div>

            {error && (
              <div className="bg-red-900/20 border border-red-700/50 rounded-xl p-4 flex items-start gap-3">
                <XCircle className="w-5 h-5 text-red-400 mt-0.5 shrink-0" />
                <p className="text-red-300 text-sm">{error}</p>
              </div>
            )}

            <div className="flex flex-wrap gap-4">
              <button
                type="button"
                onClick={() => navigate('/scanner')}
                className="flex items-center gap-2 px-6 py-3 bg-slate-700/50 hover:bg-slate-600/50 border border-slate-600/50 text-white rounded-xl font-medium transition-all"
              >
                <ArrowLeft className="w-5 h-5" /> New Scan
              </button>
              <button
                type="button"
                onClick={handleGenerateReport}
                disabled={reportGenerated}
                className={cn(
                  'flex items-center gap-2 px-6 py-3 rounded-xl font-medium transition-all',
                  reportGenerated
                    ? 'bg-emerald-900/30 text-emerald-300 border border-emerald-700/50 cursor-default'
                    : 'bg-cyan-600 hover:bg-cyan-500 text-white shadow-lg shadow-cyan-500/20 hover:shadow-cyan-500/30'
                )}
              >
                {reportGenerated ? (
                  <><CheckCircle className="w-5 h-5" />Report Generated</>
                ) : (
                  <><FileText className="w-5 h-5" />Generate Detailed Report</>
                )}
              </button>
            </div>
          </>
        )}

      </div>
    </div>
  )
}
