import { useState, useRef, useCallback, useEffect, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Shield, Globe, MapPin, Link as LinkIcon, Cloud,
  Activity, CheckCircle, XCircle, Clock, AlertTriangle,
  FileText, Info, Loader2, Play, Server, Mail, Lock,
  ChevronRight, Zap, Eye, Download
} from 'lucide-react'
import { scansApi, reportsApi } from '@/lib/api'
import { cn } from '@/lib/utils'
import type { Scan, ScanResult, ScanFinding } from '@/types'

type TargetType = 'domain' | 'ip' | 'url' | 'cloud' | 'auto'
type CloudProvider = 'aws' | 'azure' | 'gcp'
type ScanTypeMode = 'quick' | 'full' | 'custom'
type ScanStatus = 'idle' | 'creating' | 'pending' | 'running' | 'completed' | 'failed' | 'partial'

interface TargetOption {
  id: TargetType
  label: string
  icon: React.ElementType
  placeholder: string
  description: string
}

interface ModuleOption {
  id: string
  label: string
  icon: React.ElementType
  description: string
}

const TARGET_OPTIONS: TargetOption[] = [
  { id: 'auto', label: 'Auto Detect', icon: Activity, placeholder: 'example.com, 192.168.1.1...', description: 'Automatically detect target type from input' },
  { id: 'domain', label: 'Domain', icon: Globe, placeholder: 'example.com', description: 'Enter a fully qualified domain name (e.g., example.com)' },
  { id: 'ip', label: 'IP Address', icon: MapPin, placeholder: '192.168.1.1', description: 'Enter an IPv4 address to scan' },
  { id: 'url', label: 'Website URL', icon: LinkIcon, placeholder: 'https://example.com', description: 'Enter the full website URL including protocol' },
  { id: 'cloud', label: 'Cloud Provider', icon: Cloud, placeholder: '', description: 'Select a cloud provider to assess security posture' },
]

const MODULE_OPTIONS: ModuleOption[] = [
  { id: 'web', label: 'Web', icon: Globe, description: 'Web application security analysis' },
  { id: 'ssl', label: 'SSL/TLS', icon: Lock, description: 'SSL/TLS certificate and cipher audit' },
  { id: 'email', label: 'Email', icon: Mail, description: 'Email security (SPF, DKIM, DMARC)' },
  { id: 'dns', label: 'DNS', icon: Server, description: 'DNS configuration and zone review' },
  { id: 'cloud', label: 'Cloud', icon: Cloud, description: 'Cloud security posture assessment' },
]

const CLOUD_OPTIONS = [
  { id: 'aws' as CloudProvider, label: 'Amazon Web Services' },
  { id: 'azure' as CloudProvider, label: 'Microsoft Azure' },
  { id: 'gcp' as CloudProvider, label: 'Google Cloud Platform' },
]

const STATUS_ICONS: Record<string, React.ElementType> = {
  pending: Clock,
  running: Loader2,
  completed: CheckCircle,
  failed: XCircle,
}

const STATUS_STYLES: Record<string, string> = {
  pending: 'text-yellow-400 bg-yellow-900/20 border-yellow-700/40',
  running: 'text-blue-400 bg-blue-900/20 border-blue-700/40',
  completed: 'text-emerald-400 bg-emerald-900/20 border-emerald-700/40',
  failed: 'text-red-400 bg-red-900/20 border-red-700/40',
}

function getGrade(score: number): string {
  if (score >= 90) return 'A'
  if (score >= 75) return 'B'
  if (score >= 60) return 'C'
  if (score >= 40) return 'D'
  return 'F'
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

function getRiskLevel(score: number): string {
  if (score >= 80) return 'Low Risk'
  if (score >= 60) return 'Medium Risk'
  if (score >= 40) return 'High Risk'
  return 'Critical Risk'
}

function getRiskColor(score: number): string {
  if (score >= 80) return 'text-emerald-400'
  if (score >= 60) return 'text-yellow-400'
  if (score >= 40) return 'text-orange-400'
  return 'text-red-400'
}

export default function ScannerPage() {
  const navigate = useNavigate()

  const [targetType, setTargetType] = useState<TargetType>('domain')
  const [targetValue, setTargetValue] = useState('')
  const [cloudProvider, setCloudProvider] = useState<CloudProvider>('aws')
  const [scanTypeMode, setScanTypeMode] = useState<ScanTypeMode>('quick')
  const [selectedModules, setSelectedModules] = useState<string[]>(['web', 'ssl'])

  const [scanStatus, setScanStatus] = useState<ScanStatus>('idle')
  const [scanId, setScanId] = useState<string | null>(null)
  const [scanData, setScanData] = useState<Scan | null>(null)
  const [error, setError] = useState('')
  const [reportGenerated, setReportGenerated] = useState(false)

  const [moduleResults, setModuleResults] = useState<ScanResult[]>([])
  const [findings, setFindings] = useState<ScanFinding[]>([])
  const [progress, setProgress] = useState(0)

  const intervalRef = useRef<number | null>(null)

  const effectiveModules = useMemo(() => {
    if (scanTypeMode === 'quick') return ['web', 'ssl']
    if (scanTypeMode === 'full') return ['web', 'ssl', 'email', 'dns', 'cloud']
    return selectedModules
  }, [scanTypeMode, selectedModules])

  const overallScore = useMemo(() => {
    const withScores = moduleResults.filter(r => r.score != null && r.status === 'completed')
    if (withScores.length === 0) return 0
    return Math.round(withScores.reduce((s, r) => s + (r.score || 0), 0) / withScores.length)
  }, [moduleResults])

  const overallGrade = getGrade(overallScore)

  const severityCounts = useMemo(() => ({
    CRITICAL: findings.filter(f => f.severity === 'CRITICAL').length,
    HIGH: findings.filter(f => f.severity === 'HIGH').length,
    MEDIUM: findings.filter(f => f.severity === 'MEDIUM').length,
    LOW: findings.filter(f => f.severity === 'LOW').length,
    INFO: findings.filter(f => f.severity === 'INFO').length,
  }), [findings])

  const hasResults = (scanStatus === 'completed' || scanStatus === 'partial' || (scanStatus === 'failed' && moduleResults.length > 0)) && moduleResults.length > 0

  useEffect(() => {
    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current)
    }
  }, [])

  const resetForm = useCallback(() => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current)
      intervalRef.current = null
    }
    setScanStatus('idle')
    setScanId(null)
    setScanData(null)
    setModuleResults([])
    setFindings([])
    setProgress(0)
    setError('')
    setReportGenerated(false)
  }, [])

  const getModuleStatus = useCallback((moduleId: string): string => {
    if (scanStatus === 'idle' || scanStatus === 'creating') return 'pending'
    if (scanStatus === 'pending') return 'pending'
    if (scanStatus === 'failed') return 'failed'
    const result = moduleResults.find(r => r.module.toLowerCase() === moduleId.toLowerCase())
    if (result) return result.status
    if (scanStatus === 'completed') return 'completed'
    return 'running'
  }, [scanStatus, moduleResults])

  const fetchResults = useCallback(async (id: string) => {
    try {
      const [resultsRes, findingsRes] = await Promise.all([
        scansApi.getResults(id),
        scansApi.getFindings(id),
      ])
      setModuleResults(resultsRes.data || [])
      setFindings(findingsRes.data || [])
    } catch {
      setError('Failed to fetch scan results')
    }
  }, [])

  const startPolling = useCallback((id: string, modules: string[]) => {
    const terminalStates = ['completed', 'failed', 'cancelled', 'partial']

    if (intervalRef.current) clearInterval(intervalRef.current)

    intervalRef.current = window.setInterval(async () => {
      try {
        const res = await scansApi.get(id)
        const scan: Scan = res.data
        setScanData(scan)
        setScanStatus(scan.status as ScanStatus)

        if (terminalStates.includes(scan.status)) {
          if (intervalRef.current) clearInterval(intervalRef.current)
          intervalRef.current = null

          if (scan.status === 'failed' || scan.status === 'cancelled') {
            setError(scan.error_message || `Scan ${scan.status}`)
            setScanStatus('failed')
          } else {
            setProgress(100)
            await fetchResults(id)
          }
          return
        }

        if (scan.status === 'running') {
          try {
            const resultsRes = await scansApi.getResults(id)
            if (resultsRes.data?.length) {
              setModuleResults(resultsRes.data)
              const done = resultsRes.data.filter((r: ScanResult) => r.status === 'completed').length
              setProgress(Math.min(Math.round((done / modules.length) * 100), 95))
            } else {
              setProgress(prev => Math.min(prev + 5, 90))
            }
          } catch {
            setProgress(prev => Math.min(prev + 3, 90))
          }
        }
      } catch {
        if (intervalRef.current) clearInterval(intervalRef.current)
        intervalRef.current = null
        setError('Lost connection to scan service')
        setScanStatus('failed')
      }
    }, 2000)
  }, [fetchResults])

  const handleTargetTypeChange = (type: TargetType) => {
    if (scanStatus !== 'idle') resetForm()
    setTargetType(type)
    setTargetValue('')
    if (type !== 'cloud') setCloudProvider('aws')
  }

  const handleFormChange = () => {
    if (scanStatus !== 'idle' && scanStatus !== 'creating') resetForm()
  }

  const handleScanTypeChange = (mode: ScanTypeMode) => {
    handleFormChange()
    setScanTypeMode(mode)
    if (mode === 'custom' && selectedModules.length === 0) {
      setSelectedModules(['web', 'ssl'])
    }
  }

  const toggleModule = (moduleId: string) => {
    if (scanStatus !== 'idle') resetForm()
    setSelectedModules(prev =>
      prev.includes(moduleId) ? prev.filter(m => m !== moduleId) : [...prev, moduleId]
    )
  }

  const handleStartScan = async () => {
    let resolvedTargetValue = targetValue.trim()
    if (targetType === 'cloud') resolvedTargetValue = cloudProvider

    if (!resolvedTargetValue) {
      setError('Please enter a target value')
      return
    }

    if (scanTypeMode === 'custom' && selectedModules.length === 0) {
      setError('Please select at least one module')
      return
    }

    setScanStatus('creating')
    setError('')
    setModuleResults([])
    setFindings([])
    setProgress(0)
    setReportGenerated(false)

    let scanTypeValue: string
    if (scanTypeMode === 'quick') scanTypeValue = 'quick'
    else if (scanTypeMode === 'full') scanTypeValue = 'full'
    else scanTypeValue = selectedModules.join(',')

    try {
      const res = await scansApi.create({
        target_type: targetType,
        target_value: resolvedTargetValue,
        scan_type: scanTypeValue,
      })
      const scan: Scan = res.data
      setScanId(scan.id)
      setScanData(scan)

      if (scan.status === 'completed') {
        setScanStatus('completed')
        setProgress(100)
        await fetchResults(scan.id)
      } else if (scan.status === 'failed') {
        setScanStatus('failed')
        setError(scan.error_message || 'Scan failed immediately')
      } else {
        setScanStatus(scan.status as ScanStatus)
        startPolling(scan.id, effectiveModules)
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.response?.data?.message || err?.message || 'Failed to create scan')
      setScanStatus('idle')
    }
  }

  const handleGenerateReport = async () => {
    if (!scanId) return
    setError('')
    try {
      await reportsApi.generate(scanId, 'executive', 'pdf')
      setReportGenerated(true)
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.response?.data?.message || err?.message || 'Failed to generate report')
    }
  }

  const isFormValid = targetType === 'cloud' || targetValue.trim().length > 0
  const isScanBusy = scanStatus === 'creating' || scanStatus === 'pending' || scanStatus === 'running'
  const isScanDisabled = !isFormValid || isScanBusy || (scanTypeMode === 'custom' && selectedModules.length === 0)

  return (
    <div className="min-h-screen bg-slate-900 p-6 lg:p-8">
      <div className="max-w-4xl mx-auto space-y-6">

        <div className="flex items-center gap-4 mb-2">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-cyan-500 to-cyan-600 flex items-center justify-center shadow-lg shadow-cyan-500/20">
            <Shield className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Security Scanner</h1>
            <p className="text-slate-400 text-sm mt-1">
              Run comprehensive security assessments against your infrastructure targets
            </p>
          </div>
        </div>

        <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-6">
          <div className="flex items-center gap-2 mb-5">
            <MapPin className="w-5 h-5 text-cyan-400" />
            <h2 className="text-lg font-semibold text-white">Target</h2>
          </div>

          <div className="flex flex-wrap gap-2 mb-5">
            {TARGET_OPTIONS.map(opt => (
              <button
                key={opt.id}
                type="button"
                onClick={() => handleTargetTypeChange(opt.id)}
                title={opt.description}
                className={cn(
                  'flex items-center gap-2 px-4 py-2.5 rounded-lg text-sm font-medium transition-all border',
                  targetType === opt.id
                    ? 'bg-cyan-900/40 text-cyan-300 border-cyan-700/50 shadow-sm shadow-cyan-500/10'
                    : 'bg-slate-900/50 text-slate-400 border-slate-700/50 hover:border-slate-600 hover:text-slate-300'
                )}
              >
                <opt.icon className="w-4 h-4" />
                {opt.label}
              </button>
            ))}
          </div>

          {targetType !== 'cloud' ? (
            <div>
              <input
                type="text"
                value={targetValue}
                onChange={(e) => { setTargetValue(e.target.value); handleFormChange() }}
                placeholder={TARGET_OPTIONS.find(o => o.id === targetType)?.placeholder}
                disabled={isScanBusy}
                className="w-full px-4 py-3 bg-slate-900/70 border border-slate-700/50 rounded-xl text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/40 focus:border-cyan-500/50 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
              />
              <p className="text-slate-500 text-xs mt-2 flex items-center gap-1.5">
                <Info className="w-3 h-3" />
                {TARGET_OPTIONS.find(o => o.id === targetType)?.description}
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              <div>
                <label className="block text-slate-300 text-sm font-medium mb-2">Cloud Provider</label>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  {CLOUD_OPTIONS.map(cp => (
                    <button
                      key={cp.id}
                      type="button"
                      onClick={() => { setCloudProvider(cp.id); handleFormChange() }}
                      disabled={isScanBusy}
                      className={cn(
                        'flex items-center gap-3 px-4 py-3.5 rounded-xl text-sm font-medium transition-all border',
                        cloudProvider === cp.id
                          ? 'bg-cyan-900/40 text-cyan-300 border-cyan-700/50 shadow-sm shadow-cyan-500/10'
                          : 'bg-slate-900/50 text-slate-400 border-slate-700/50 hover:border-slate-600 hover:text-slate-300'
                      )}
                    >
                      <Cloud className="w-5 h-5" />
                      <span className="text-left">{cp.label}</span>
                    </button>
                  ))}
                </div>
              </div>
              <p className="text-slate-500 text-xs flex items-center gap-1.5">
                <Info className="w-3 h-3" />
                Select a cloud provider to scan for security misconfigurations and compliance issues
              </p>
            </div>
          )}
        </div>

        <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-6">
          <div className="flex items-center gap-2 mb-5">
            <Activity className="w-5 h-5 text-cyan-400" />
            <h2 className="text-lg font-semibold text-white">Scan Type</h2>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-5">
            {([
              { id: 'quick' as ScanTypeMode, icon: Zap, label: 'Quick Scan', desc: 'Web + SSL only \u2014 fast assessment' },
              { id: 'full' as ScanTypeMode, icon: Shield, label: 'Full Scan', desc: 'All applicable modules \u2014 comprehensive' },
              { id: 'custom' as ScanTypeMode, icon: Activity, label: 'Custom', desc: 'Select specific modules to run' },
            ]).map(item => (
              <button
                key={item.id}
                type="button"
                onClick={() => handleScanTypeChange(item.id)}
                className={cn(
                  'flex items-start gap-3 p-4 rounded-xl text-left transition-all border',
                  scanTypeMode === item.id
                    ? 'bg-cyan-900/40 text-cyan-300 border-cyan-700/50 shadow-sm shadow-cyan-500/10'
                    : 'bg-slate-900/50 text-slate-400 border-slate-700/50 hover:border-slate-600 hover:text-slate-300'
                )}
              >
                <item.icon className={cn('w-5 h-5 mt-0.5', scanTypeMode === item.id ? 'text-cyan-400' : 'text-slate-500')} />
                <div>
                  <p className="font-medium text-sm">{item.label}</p>
                  <p className="text-xs text-slate-500 mt-0.5">{item.desc}</p>
                </div>
              </button>
            ))}
          </div>

          {scanTypeMode === 'custom' && (
            <div>
              <p className="text-slate-400 text-sm mb-3">Select modules to include in this scan:</p>
              <div className="flex flex-wrap gap-3">
                {MODULE_OPTIONS.map(mod => (
                  <button
                    key={mod.id}
                    type="button"
                    onClick={() => toggleModule(mod.id)}
                    className={cn(
                      'flex items-center gap-2 px-4 py-2.5 rounded-lg text-sm font-medium transition-all border',
                      selectedModules.includes(mod.id)
                        ? 'bg-cyan-900/40 text-cyan-300 border-cyan-700/50 shadow-sm'
                        : 'bg-slate-900/50 text-slate-400 border-slate-700/50 hover:border-slate-600 hover:text-slate-300'
                    )}
                  >
                    <mod.icon className="w-4 h-4" />
                    {mod.label}
                  </button>
                ))}
              </div>
              {selectedModules.length === 0 && (
                <p className="text-red-400 text-xs mt-2">Select at least one module to proceed</p>
              )}
              <p className="text-slate-500 text-xs mt-2 flex items-center gap-1.5">
                <Info className="w-3 h-3" />
                Choose the specific security modules you want to run against your target
              </p>
            </div>
          )}

          {scanTypeMode === 'quick' && (
            <p className="text-slate-500 text-xs flex items-center gap-1.5">
              <Info className="w-3 h-3" />
              Quick scan performs web security checks and SSL/TLS certificate validation. Best for a fast health check.
            </p>
          )}
          {scanTypeMode === 'full' && (
            <p className="text-slate-500 text-xs flex items-center gap-1.5">
              <Info className="w-3 h-3" />
              Full scan runs all applicable modules for a thorough security posture assessment.
            </p>
          )}
        </div>

        <button
          type="button"
          onClick={handleStartScan}
          disabled={isScanDisabled}
          title={!isFormValid ? 'Enter a target value first' : isScanBusy ? 'Scan already in progress' : 'Start the security scan'}
          className={cn(
            'w-full flex items-center justify-center gap-3 py-4 rounded-xl text-white font-semibold text-lg transition-all',
            isScanDisabled
              ? 'bg-slate-700/50 text-slate-500 cursor-not-allowed'
              : 'bg-gradient-to-r from-cyan-600 to-cyan-500 hover:from-cyan-500 hover:to-cyan-400 shadow-lg shadow-cyan-500/20 hover:shadow-cyan-500/30 active:scale-[0.99]'
          )}
        >
          {scanStatus === 'creating' ? (
            <><Loader2 className="w-5 h-5 animate-spin" />Creating Scan...</>
          ) : scanStatus === 'pending' || scanStatus === 'running' ? (
            <><Loader2 className="w-5 h-5 animate-spin" />Scanning in Progress...</>
          ) : (
            <><Play className="w-5 h-5" />Start Security Scan</>
          )}
        </button>

        {error && (
          <div className="bg-red-900/20 border border-red-700/50 rounded-xl p-4 flex items-start gap-3">
            <XCircle className="w-5 h-5 text-red-400 mt-0.5 shrink-0" />
            <div className="flex-1 min-w-0">
              <p className="text-red-300 text-sm font-medium">Error</p>
              <p className="text-red-400/80 text-sm mt-0.5">{error}</p>
            </div>
            <button
              type="button"
              onClick={resetForm}
              className="shrink-0 px-3 py-1.5 bg-red-900/40 hover:bg-red-900/60 text-red-300 text-xs rounded-lg transition-colors"
            >
              Dismiss
            </button>
          </div>
        )}

        {(scanStatus === 'pending' || scanStatus === 'running') && (
          <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-6">
            <div className="flex items-center gap-4 mb-5">
              <div className="relative flex items-center justify-center w-14 h-14 shrink-0">
                <div className="absolute inset-0 rounded-full border-2 border-cyan-500/30 animate-ping" />
                <div className="absolute inset-1.5 rounded-full border-2 border-cyan-500/40" />
                <div className="w-3.5 h-3.5 rounded-full bg-cyan-400 animate-pulse" />
              </div>
              <div className="flex-1 min-w-0">
                <h3 className="text-white font-semibold">Scan in Progress</h3>
                <p className="text-slate-400 text-sm">
                  {scanStatus === 'pending'
                    ? 'Initializing scan modules...'
                    : `Analyzing ${scanData?.target_value || 'target'}...`}
                </p>
              </div>
            </div>

            <div className="w-full bg-slate-700 rounded-full h-2.5 mb-5 overflow-hidden">
              <div
                className="h-full rounded-full transition-all duration-700 ease-out relative overflow-hidden"
                style={{ width: `${Math.max(progress, 4)}%`, background: 'linear-gradient(90deg, #06b6d4, #22d3ee)' }}
              >
                <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/20 to-transparent animate-pulse" />
              </div>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
              {effectiveModules.map(modId => {
                const modInfo = MODULE_OPTIONS.find(m => m.id === modId)
                const status = getModuleStatus(modId)
                const Icon = modInfo?.icon || Shield
                const StatusIcon = STATUS_ICONS[status] || Clock
                const result = moduleResults.find(r => r.module.toLowerCase() === modId.toLowerCase())
                return (
                  <div key={modId} className={cn(
                    'flex flex-col items-center gap-2 p-3 rounded-xl border transition-all',
                    status === 'completed' ? 'bg-emerald-900/20 border-emerald-700/40' :
                    status === 'running' ? 'bg-blue-900/20 border-blue-700/40' :
                    status === 'failed' ? 'bg-red-900/20 border-red-700/40' :
                    'bg-slate-900/40 border-slate-700/40'
                  )}>
                    <div className="relative">
                      <Icon className={cn(
                        'w-6 h-6',
                        status === 'completed' ? 'text-emerald-400' :
                        status === 'running' ? 'text-blue-400' :
                        status === 'failed' ? 'text-red-400' : 'text-slate-500'
                      )} />
                      {status === 'running' && (
                        <div className="absolute -top-1 -right-1">
                          <div className="w-2.5 h-2.5 rounded-full bg-blue-400 animate-ping absolute" />
                          <div className="w-2.5 h-2.5 rounded-full bg-blue-400" />
                        </div>
                      )}
                    </div>
                    <span className={cn(
                      'text-xs font-medium',
                      status === 'completed' ? 'text-emerald-300' :
                      status === 'running' ? 'text-blue-300' :
                      status === 'failed' ? 'text-red-300' : 'text-slate-500'
                    )}>
                      {modInfo?.label || modId}
                    </span>
                    <div className={cn(
                      'flex items-center gap-1 text-xs px-2 py-0.5 rounded-full capitalize',
                      STATUS_STYLES[status] || 'text-slate-500 bg-slate-800/40'
                    )}>
                      {status === 'running' ? (
                        <Loader2 className="w-3 h-3 animate-spin" />
                      ) : (
                        <StatusIcon className="w-3 h-3" />
                      )}
                      {status === 'completed' && result ? `${result.score}` : status}
                    </div>
                  </div>
                )
              })}
            </div>
          </div>
        )}

        {hasResults && (
          <>
            {/* Assessment Result Header */}
            <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-6 lg:p-8">
              <div className="flex items-center gap-3 mb-6">
                {scanStatus === 'failed' ? (
                  <XCircle className="w-5 h-5 text-red-400" />
                ) : scanStatus === 'partial' ? (
                  <AlertTriangle className="w-5 h-5 text-yellow-400" />
                ) : (
                  <CheckCircle className="w-5 h-5 text-emerald-400" />
                )}
                <h2 className="text-lg font-semibold text-white">
                  {scanStatus === 'failed' ? 'Assessment Failed' :
                   scanStatus === 'partial' ? 'Assessment Partial' : 'Assessment Complete'}
                </h2>
              </div>

              <div className="flex flex-col lg:flex-row items-center gap-8">
                <div className="relative w-40 h-40 shrink-0">
                  <div className={cn(
                    'absolute inset-0 rounded-full bg-gradient-to-br opacity-20',
                    overallScore > 0 ? getScoreRingGradient(overallScore) : 'from-slate-500 to-slate-400'
                  )} />
                  <div className="absolute inset-3 rounded-full bg-slate-800 flex items-center justify-center border border-slate-700/50">
                    <div className="text-center">
                      <p className={cn('text-5xl font-bold', overallScore > 0 ? getScoreColor(overallScore) : 'text-slate-400')}>
                        {overallScore > 0 ? overallScore : 'N/A'}
                      </p>
                      <p className="text-slate-400 text-xs uppercase tracking-wider mt-1">Score</p>
                    </div>
                  </div>
                </div>
                <div className="text-center lg:text-left flex-1">
                  <div className="flex items-center gap-3 justify-center lg:justify-start">
                    <span className={cn('text-4xl font-bold',
                      overallScore > 0 ? getGradeColor(overallGrade) : 'text-slate-400'
                    )}>{overallScore > 0 ? overallGrade : 'N/A'}</span>
                    <span className="text-slate-500 text-xl">·</span>
                    <span className={cn('text-lg capitalize font-medium',
                      overallScore > 0 ? getRiskColor(overallScore) : 'text-slate-400'
                    )}>{overallScore > 0 ? getRiskLevel(overallScore) : 'Unknown'}</span>
                  </div>
                  <p className="text-slate-400 text-sm mt-2">
                    {scanStatus === 'failed' ? 'Scan failed for' : 'Scan completed for'}{' '}
                    <span className="text-white font-medium">{scanData?.target_value || targetValue}</span>
                    {scanData?.completed_at && (
                      <> on <span className="text-slate-300">
                        {new Date(scanData.completed_at).toLocaleDateString('en-US', {
                          year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'
                        })}
                      </span></>
                    )}
                  </p>
                  <p className="text-slate-500 text-xs mt-1">
                    {moduleResults.length} module{moduleResults.length !== 1 ? 's' : ''} assessed
                    {' \u00b7 '}
                    {findings.length} finding{findings.length !== 1 ? 's' : ''} identified
                  </p>
                  {scanData?.error_message && (
                    <div className="mt-3 p-3 bg-red-900/20 border border-red-700/50 rounded-lg">
                      <p className="text-red-300 text-xs font-medium">Reason:</p>
                      <p className="text-red-400/80 text-xs mt-0.5">{scanData.error_message}</p>
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Module Results */}
            <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-6">
              <div className="flex items-center gap-2 mb-5">
                <Shield className="w-5 h-5 text-cyan-400" />
                <h2 className="text-lg font-semibold text-white">Module Results</h2>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
                {moduleResults.map(result => {
                  const modInfo = MODULE_OPTIONS.find(m => m.id === result.module.toLowerCase())
                  const Icon = modInfo?.icon || Shield
                  const isComplete = result.status === 'completed'
                  const isFailed = result.status === 'failed'
                  const isNA = result.status === 'not_applicable'
                  const displayScore = isComplete ? (result.score ?? 0) : null
                  return (
                    <div key={result.id} className={cn(
                      'bg-slate-900/60 border rounded-xl p-4 transition-colors',
                      isFailed ? 'border-red-700/50' :
                      isNA ? 'border-slate-700/30' :
                      'border-slate-700/50 hover:border-slate-600/50'
                    )}>
                      <div className="flex items-center gap-2 mb-3">
                        <Icon className={cn('w-5 h-5', isFailed ? 'text-red-400' : 'text-cyan-400')} />
                        <span className="text-white font-medium text-sm capitalize">{result.module}</span>
                      </div>
                      {isComplete && displayScore !== null ? (
                        <>
                          <p className={cn('text-2xl font-bold', getScoreColor(displayScore))}>{displayScore}</p>
                          <div className="flex items-center gap-2 mt-1">
                            <span className="text-slate-400 text-sm font-medium">{result.grade}</span>
                            <span className={cn('text-xs capitalize font-medium',
                              result.risk_level === 'critical' ? 'text-red-400' :
                              result.risk_level === 'high' ? 'text-orange-400' :
                              result.risk_level === 'medium' ? 'text-yellow-400' : 'text-emerald-400'
                            )}>
                              {result.risk_level}
                            </span>
                          </div>
                          <p className="text-slate-500 text-xs mt-2">
                            {result.findings_count} finding{result.findings_count !== 1 ? 's' : ''}
                          </p>
                        </>
                      ) : isFailed ? (
                        <>
                          <p className="text-2xl font-bold text-red-400">N/A</p>
                          <span className="inline-block mt-1 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider rounded-full bg-red-900/30 text-red-300 border border-red-700/40">
                            Failed
                          </span>
                        </>
                      ) : (
                        <>
                          <p className="text-2xl font-bold text-slate-500">N/A</p>
                          <span className="inline-block mt-1 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider rounded-full bg-slate-800/60 text-slate-400 border border-slate-600/40">
                            N/A
                          </span>
                        </>
                      )}
                    </div>
                  )
                })}
              </div>
            </div>

            {/* Findings Summary */}
            <div className="bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-6">
              <div className="flex items-center gap-2 mb-5">
                <AlertTriangle className="w-5 h-5 text-cyan-400" />
                <h2 className="text-lg font-semibold text-white">Findings Summary</h2>
              </div>
              <div className="flex flex-wrap gap-3">
                {([
                  { severity: 'CRITICAL', count: severityCounts.CRITICAL, color: 'text-red-400', bg: 'bg-red-900/30 border-red-700/50' },
                  { severity: 'HIGH', count: severityCounts.HIGH, color: 'text-orange-400', bg: 'bg-orange-900/30 border-orange-700/50' },
                  { severity: 'MEDIUM', count: severityCounts.MEDIUM, color: 'text-yellow-400', bg: 'bg-yellow-900/30 border-yellow-700/50' },
                  { severity: 'LOW', count: severityCounts.LOW, color: 'text-emerald-400', bg: 'bg-emerald-900/30 border-emerald-700/50' },
                  { severity: 'INFO', count: severityCounts.INFO, color: 'text-blue-400', bg: 'bg-blue-900/30 border-blue-700/50' },
                ]).map(item => (
                  <div key={item.severity} className={cn('flex items-center gap-2.5 px-4 py-2.5 rounded-lg border', item.bg)}>
                    <span className={cn('text-xl font-bold', item.color)}>{item.count}</span>
                    <div>
                      <span className="text-slate-300 text-sm font-medium">{item.severity}</span>
                    </div>
                  </div>
                ))}
                {findings.length === 0 && (
                  <p className="text-slate-500 text-sm">No findings detected</p>
                )}
              </div>
            </div>

            {/* Action Buttons */}
            <div className="flex flex-wrap gap-4">
              <button
                type="button"
                onClick={() => navigate(`/scans/${scanId}`)}
                className="flex items-center gap-2 px-6 py-3 bg-cyan-600 hover:bg-cyan-500 text-white rounded-xl font-medium transition-all shadow-lg shadow-cyan-500/20 hover:shadow-cyan-500/30 active:scale-[0.98]"
              >
                <Eye className="w-5 h-5" />
                View Full Details
                <ChevronRight className="w-4 h-4" />
              </button>
              {scanId && (
                <button
                  type="button"
                  onClick={handleGenerateReport}
                  disabled={reportGenerated}
                  className={cn(
                    'flex items-center gap-2 px-6 py-3 rounded-xl font-medium transition-all border',
                    reportGenerated
                      ? 'bg-emerald-900/30 text-emerald-300 border-emerald-700/50 cursor-default'
                      : 'bg-slate-700/50 text-white border-slate-600/50 hover:bg-slate-600/50 hover:border-slate-500/50'
                  )}
                >
                  {reportGenerated ? (
                    <><CheckCircle className="w-5 h-5" />Report Generated</>
                  ) : (
                    <><FileText className="w-5 h-5" />Generate Report</>
                  )}
                </button>
              )}
            </div>
          </>
        )}

      </div>
    </div>
  )
}
