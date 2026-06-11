import { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  FileText, Download, Trash2, Plus, AlertTriangle,
  CheckCircle, XCircle, RefreshCw, Loader2, Search,
  ChevronRight, Eye
} from 'lucide-react'
import { scansApi, reportsApi } from '@/lib/api'
import { cn } from '@/lib/utils'
import type { Scan, Report } from '@/types'

type ReportType = 'executive' | 'technical' | 'compliance'
type ReportFormat = 'pdf' | 'html' | 'json'

const REPORT_TYPES: { value: ReportType; label: string }[] = [
  { value: 'executive', label: 'Executive' },
  { value: 'technical', label: 'Technical' },
  { value: 'compliance', label: 'Compliance' },
]

const REPORT_FORMATS: { value: ReportFormat; label: string; suffix: string }[] = [
  { value: 'pdf', label: 'PDF', suffix: '.pdf' },
  { value: 'html', label: 'HTML', suffix: '.html' },
  { value: 'json', label: 'JSON', suffix: '.json' },
]

const typeBadge: Record<string, string> = {
  executive: 'bg-purple-900/40 text-purple-300 border-purple-700/50',
  technical: 'bg-blue-900/40 text-blue-300 border-blue-700/50',
  compliance: 'bg-amber-900/40 text-amber-300 border-amber-700/50',
}

const formatBadge: Record<string, string> = {
  pdf: 'bg-red-900/40 text-red-300 border-red-700/50',
  html: 'bg-orange-900/40 text-orange-300 border-orange-700/50',
  json: 'bg-emerald-900/40 text-emerald-300 border-emerald-700/50',
}

export default function ReportsPage() {
  const navigate = useNavigate()
  const [scans, setScans] = useState<Scan[]>([])
  const [reports, setReports] = useState<Report[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [generating, setGenerating] = useState(false)

  const [selectedScanId, setSelectedScanId] = useState('')
  const [selectedType, setSelectedType] = useState<ReportType>('executive')
  const [selectedFormat, setSelectedFormat] = useState<ReportFormat>('pdf')

  const fetchData = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [scansRes, reportsRes] = await Promise.all([
        scansApi.list(0, 50),
        reportsApi.list(),
      ])
      setScans(scansRes.data?.scans || [])
      const reportsData = reportsRes.data?.reports || reportsRes.data || []
      setReports(Array.isArray(reportsData) ? reportsData : [])
    } catch (err: any) {
      setError(err?.response?.data?.message || err?.message || 'Failed to load data')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  const handleGenerate = async () => {
    if (!selectedScanId) return
    setGenerating(true)
    try {
      await reportsApi.generate(selectedScanId, selectedType, selectedFormat)
      setSelectedScanId('')
      await fetchData()
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.response?.data?.message || err?.message || 'Failed to generate report')
    } finally {
      setGenerating(false)
    }
  }

  const handleDownload = async (report: Report) => {
    try {
      const res = await reportsApi.download(report.id)
      const contentType = String(res.headers['content-type'] || 'application/octet-stream')
      const blob = new Blob([res.data], { type: contentType })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url

      let filename = report.filename
        ? `${report.filename}.${report.format}`
        : `${report.type}-report.${report.format}`
      const disposition = res.headers['content-disposition']
      if (disposition) {
        const match = disposition.match(/filename\*?=(?:UTF-8'')?["']?(.+?)["']?(?:;|$)/i)
        if (match) filename = match[1]
      }

      a.download = filename
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      URL.revokeObjectURL(url)
    } catch (err: any) {
      setError(err?.response?.data?.message || err?.message || 'Failed to download report')
    }
  }

  const handleDelete = async (id: string) => {
    try {
      await reportsApi.delete(id)
      setReports(prev => prev.filter(r => r.id !== id))
    } catch (err: any) {
      setError(err?.response?.data?.message || err?.message || 'Failed to delete report')
    }
  }

  function formatDate(dateStr: string) {
    const d = new Date(dateStr)
    return d.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-900 p-6 lg:p-8">
        <div className="max-w-7xl mx-auto space-y-6">
          <div className="animate-pulse space-y-6">
            <div className="h-8 w-48 bg-slate-700/50 rounded-lg" />
            <div className="h-4 w-80 bg-slate-700/50 rounded-lg" />
            <div className="h-40 bg-slate-800/60 border border-slate-700/50 rounded-2xl p-6">
              <div className="space-y-4">
                <div className="h-5 w-32 bg-slate-700/50 rounded" />
                <div className="h-10 w-full bg-slate-700/50 rounded-lg" />
                <div className="flex gap-3">
                  <div className="h-10 w-40 bg-slate-700/50 rounded-lg" />
                  <div className="h-10 w-28 bg-slate-700/50 rounded-lg" />
                  <div className="h-10 w-36 bg-slate-700/50 rounded-lg" />
                </div>
              </div>
            </div>
            <div className="h-64 bg-slate-800/60 border border-slate-700/50 rounded-2xl p-6">
              <div className="space-y-3">
                {[1, 2, 3].map(i => (
                  <div key={i} className="h-14 bg-slate-700/30 rounded-lg" />
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    )
  }

  if (error && reports.length === 0 && scans.length === 0) {
    return (
      <div className="min-h-screen bg-slate-900 p-6 lg:p-8">
        <div className="max-w-7xl mx-auto">
          <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-12 text-center">
            <AlertTriangle className="w-16 h-16 text-red-400 mx-auto mb-4" />
            <h2 className="text-2xl font-bold text-white mb-2">Failed to Load</h2>
            <p className="text-slate-400 mb-6">{error}</p>
            <button
              onClick={fetchData}
              className="inline-flex items-center gap-2 px-6 py-3 bg-cyan-600 hover:bg-cyan-500 text-white rounded-xl font-medium transition-all shadow-lg shadow-cyan-500/20"
            >
              <RefreshCw className="w-4 h-4" />
              Retry
            </button>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-slate-900 p-6 lg:p-8">
      <div className="max-w-7xl mx-auto space-y-6">

        {/* Header */}
        <div className="flex items-start justify-between">
          <div>
            <div className="flex items-center gap-3 mb-1">
              <FileText className="w-8 h-8 text-cyan-400" />
              <h1 className="text-2xl font-bold text-white">Security Reports</h1>
            </div>
            <p className="text-slate-400 text-sm ml-11">
              Generate, view, and manage security assessment reports
            </p>
          </div>
        </div>

        {/* Error toast */}
        {error && (
          <div className="bg-red-900/30 border border-red-700/50 rounded-xl px-4 py-3 flex items-center gap-3">
            <XCircle className="w-5 h-5 text-red-400 shrink-0" />
            <p className="text-red-300 text-sm flex-1">{error}</p>
            <button onClick={() => setError('')} className="text-red-400 hover:text-red-300 text-sm font-medium">Dismiss</button>
          </div>
        )}

        {/* Report Generation */}
        <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-6">
          <div className="flex items-center gap-2 mb-5">
            <Plus className="w-5 h-5 text-cyan-400" />
            <h2 className="text-lg font-semibold text-white">Generate New Report</h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
            {/* Scan selector */}
            <div className="md:col-span-1">
              <label className="block text-xs font-medium text-slate-400 uppercase tracking-wider mb-1.5">Scan</label>
              <select
                value={selectedScanId}
                onChange={e => setSelectedScanId(e.target.value)}
                className="w-full bg-slate-900/60 border border-slate-600/50 rounded-xl px-3 py-2.5 text-white text-sm focus:outline-none focus:ring-2 focus:ring-cyan-500/50 focus:border-cyan-500/50 appearance-none"
              >
                <option value="">Select a scan...</option>
                {scans.map(s => (
                  <option key={s.id} value={s.id}>
                    {s.target_value} ({s.scan_type}) - {new Date(s.created_at).toLocaleDateString()}
                  </option>
                ))}
              </select>
            </div>

            {/* Report type */}
            <div>
              <label className="block text-xs font-medium text-slate-400 uppercase tracking-wider mb-1.5">Type</label>
              <div className="flex gap-2">
                {REPORT_TYPES.map(t => (
                  <button
                    key={t.value}
                    onClick={() => setSelectedType(t.value)}
                    className={cn(
                      'flex-1 px-4 py-2.5 rounded-xl text-sm font-medium border transition-all',
                      selectedType === t.value
                        ? 'bg-cyan-900/40 text-cyan-300 border-cyan-700/50'
                        : 'bg-slate-900/60 text-slate-400 border-slate-600/50 hover:border-slate-500/50 hover:text-slate-300'
                    )}
                  >
                    {t.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Format */}
            <div>
              <label className="block text-xs font-medium text-slate-400 uppercase tracking-wider mb-1.5">Format</label>
              <div className="flex gap-2">
                {REPORT_FORMATS.map(f => (
                  <button
                    key={f.value}
                    onClick={() => setSelectedFormat(f.value)}
                    className={cn(
                      'flex-1 px-4 py-2.5 rounded-xl text-sm font-medium border transition-all',
                      selectedFormat === f.value
                        ? 'bg-cyan-900/40 text-cyan-300 border-cyan-700/50'
                        : 'bg-slate-900/60 text-slate-400 border-slate-600/50 hover:border-slate-500/50 hover:text-slate-300'
                    )}
                  >
                    {f.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Generate button */}
            <div>
              <button
                onClick={handleGenerate}
                disabled={!selectedScanId || generating}
                className={cn(
                  'w-full flex items-center justify-center gap-2 px-6 py-2.5 rounded-xl font-medium transition-all shadow-lg',
                  selectedScanId && !generating
                    ? 'bg-cyan-600 hover:bg-cyan-500 text-white shadow-cyan-500/20 hover:shadow-cyan-500/30 active:scale-[0.98]'
                    : 'bg-slate-700/50 text-slate-500 cursor-not-allowed'
                )}
              >
                {generating ? (
                  <><Loader2 className="w-4 h-4 animate-spin" /> Generating...</>
                ) : (
                  <><Plus className="w-4 h-4" /> Generate Report</>
                )}
              </button>
            </div>
          </div>
        </div>

        {/* Reports List */}
        <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-6">
          <div className="flex items-center gap-2 mb-5">
            <FileText className="w-5 h-5 text-cyan-400" />
            <h2 className="text-lg font-semibold text-white">Generated Reports</h2>
            {reports.length > 0 && (
              <span className="ml-auto text-xs text-slate-500 bg-slate-700/50 px-2.5 py-1 rounded-full border border-slate-600/50">
                {reports.length} report{reports.length !== 1 ? 's' : ''}
              </span>
            )}
          </div>

          {reports.length === 0 ? (
            <div className="text-center py-12">
              <FileText className="w-12 h-12 text-slate-600 mx-auto mb-3" />
              <h3 className="text-white font-medium mb-1">No reports yet</h3>
              <p className="text-slate-500 text-sm">Select a scan and generate your first report above.</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-slate-400 border-b border-slate-700">
                    <th className="text-left py-3 px-4 font-medium">Report</th>
                    <th className="text-left py-3 px-4 font-medium">Type</th>
                    <th className="text-left py-3 px-4 font-medium">Format</th>
                    <th className="text-left py-3 px-4 font-medium">Date Generated</th>
                    <th className="text-right py-3 px-4 font-medium">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {reports.map(report => (
                    <tr key={report.id} className="border-b border-slate-800 hover:bg-slate-800/40 transition-colors">
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-2">
                          <FileText className="w-4 h-4 text-slate-500 shrink-0" />
                          <div>
                            <p className="text-white font-medium text-xs leading-tight">
                              {report.filename
                                ? `${report.filename}.${report.format}`
                                : `${report.type} report`}
                            </p>
                            <p className="text-slate-500 text-[10px] font-mono mt-0.5">{report.id.slice(0, 8)}...</p>
                          </div>
                        </div>
                      </td>
                      <td className="py-3 px-4">
                        <span className={cn('inline-block text-[10px] font-semibold uppercase tracking-wider px-2.5 py-1 rounded-full border', typeBadge[report.type] || 'bg-slate-700/50 text-slate-400 border-slate-600/50')}>
                          {report.type}
                        </span>
                      </td>
                      <td className="py-3 px-4">
                        <span className={cn('inline-block text-[10px] font-semibold uppercase tracking-wider px-2.5 py-1 rounded-full border', formatBadge[report.format] || 'bg-slate-700/50 text-slate-400 border-slate-600/50')}>
                          {report.format}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-slate-400 text-xs">
                        {formatDate(report.generated_at)}
                      </td>
                      <td className="py-3 px-4 text-right">
                        <div className="flex items-center justify-end gap-1">
                          <button
                            onClick={() => handleDownload(report)}
                            className="p-2 rounded-lg text-slate-400 hover:text-cyan-300 hover:bg-cyan-900/30 transition-colors"
                            title="Download"
                          >
                            <Download className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => navigate(`/scans/${report.scan_id}`)}
                            className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-slate-700/50 transition-colors"
                            title="View Scan"
                          >
                            <Eye className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => handleDelete(report.id)}
                            className="p-2 rounded-lg text-slate-400 hover:text-red-300 hover:bg-red-900/30 transition-colors"
                            title="Delete"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

      </div>
    </div>
  )
}
