export interface User {
  id: string
  email: string
  username: string
  full_name: string
  company?: string
  role: "admin" | "analyst" | "viewer"
  is_active: boolean
  is_superuser: boolean
  created_at: string
  updated_at: string
  last_login?: string
}

export interface AuthTokens {
  access_token: string
  refresh_token: string
  token_type: string
}

export interface Scan {
  id: string
  target_type: string
  target_value: string
  status: "pending" | "running" | "completed" | "failed" | "partial" | "cancelled"
  scan_type: string
  started_at?: string
  completed_at?: string
  created_by: string
  created_at: string
  error_message?: string
  score?: number
  grade?: string
}

export interface ScanResult {
  id: string
  scan_id: string
  module: string
  status: string
  score?: number
  grade?: string
  risk_level?: string
  findings_count: number
  summary: string
  created_at: string
}

export interface ScanFinding {
  id: string
  finding_id: string
  title: string
  description: string
  severity: string
  category: string
  remediation: string
  cvss_score?: number
  cve_id?: string
  owasp_id?: string
  is_passed: boolean
  affected_asset?: string
  compliance_mappings?: Record<string, string[]>
  module?: string
  scan_id?: string
  scan_target?: string
  created_at?: string
}

export interface DashboardOverview {
  overall_score: number | null
  overall_grade: string | null
  total_assets: number
  total_scans: number
  critical_findings: number
  high_findings: number
  medium_findings: number
  low_findings: number
  risk_level: string | null
  maturity_level?: string | null
  maturity_score?: number | null
  compliance_coverage?: number | null
}

export interface ModuleScore {
  module: string
  score: number | null
  grade: string | null
  risk_level: string | null
  findings_count: number
  failed_findings?: number
  status?: string
}

export interface TrendData {
  date: string
  score: number
  grade: string
}

export interface RiskHeatmap {
  category: string
  critical: number
  high: number
  medium: number
  low: number
  total: number
  impact_score: number
}

export interface Report {
  id: string
  scan_id: string
  type: string
  format: string
  generated_at: string
  filename?: string
}

export interface ComplianceFramework {
  name: string
  status: string
  passed: number
  failed: number
  total: number
  coverage_pct: number
}

export interface ComplianceData {
  frameworks: Record<string, ComplianceFramework>
  coverage: {
    coverage_pct: number | null
    controls_mapped: number
    controls_passed: number
  }
  controls_mapped: number
  controls_passed: number
  controls_missing: number
  summary: string
}

export interface Recommendation {
  priority_rank: number
  title: string
  severity: string
  module: string
  category: string
  risk_reduction: string
  remediation: string
  affected_asset: string
}

export interface MaturityData {
  level: number
  name: string
  score: number
  progress_to_next: number
  next_level: string | null
  description: string
}
