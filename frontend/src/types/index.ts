// API Response Types

export type ScanMode = 'all' | 'subdomain' | 'endpoint'
export type ScanSize = 'small' | 'medium' | 'large'

export interface ScanStartResponse {
  scan_id: string
  mode: ScanMode
  size?: ScanSize
  target?: string
  endpoint_url?: string
  stream_url: string
  progress_url: string
  results_url: string
}

export interface ProgressResponse {
  scan_id: string
  target: string
  mode: string
  total_tested: number
  completed_tasks: number
  live_found: number
  redirects_found: number
  resolved: number
  progress: number
  status: string
  elapsed_time: number
  error_message?: string
  scan_config_hash?: string
}

export interface SubdomainResult {
  subdomain: string
  status: number | null
  scheme: string
  final_url?: string
  redirect_chain: string[]
  resolved_ips: string[]
  confidence: string
  notes: string
  url?: string
}

export interface ScanResult {
  target: string
  scan_id: string
  mode: string
  size?: string
  scan_settings: Record<string, any>
  scan_config_hash: string
  total_tested: number
  resolved: number
  live_found: number
  redirects_found: number
  progress: number
  started_at?: string
  finished_at?: string
  duration_ms: number
  elapsed_time: number
  results: SubdomainResult[]
}

// Form Types

export interface ScanFormData {
  mode: ScanMode
  target: string
  size: ScanSize
  endpointUrl: string
  consistencyMode: boolean
}

//  Endpoint discovery SSE types 

export interface Endpoint200 {
  type: 'endpoint_200'
  subdomain: string
  url: string
  status: 200
}

export interface VerificationFinding {
  type: 'verified_finding'
  subdomain: string
  endpoint: string
  status: 200
  finding: string
  rule_id: string
}

export interface EndpointProgress {
  type: 'endpoint_progress'
  tested: number
  total: number
  percent: number
}

export interface SubdomainScanComplete {
  type: 'subdomain_scan_complete'
  live_found: number
  redirects_found: number
  total_tested: number
  // Full subdomain phase results — allows immediate UI transition
  target: string
  scan_id: string
  resolved: number
  results: SubdomainResult[]
  scan_settings: Record<string, any>
  scan_config_hash: string
  started_at?: string
  finished_at?: string
  duration_ms: number
}

export interface EndpointScanStarting {
  type: 'endpoint_scan_starting'
  subdomains_count: number
  base_origin?: string
  prefix_path?: string
}

export interface EndpointScanComplete {
  type: 'endpoint_scan_complete'
  found: number
  tested: number
  total: number
}

export interface ScanComplete {
  type: 'scan_complete'
}

export interface ScanError {
  type: 'scan_error'
  error: string
}

export interface TopFinding {
  finding: string
  rule_id: string
  weight: number
}

export interface SubdomainScore {
  type: 'subdomain_score'
  subdomain: string
  score: number
  verified_findings: number
  unique_rules: number
  top_findings: TopFinding[]
}

export type SSEMessage =
  | SubdomainScanComplete
  | EndpointScanStarting
  | Endpoint200
  | VerificationFinding
  | SubdomainScore
  | EndpointProgress
  | EndpointScanComplete
  | ScanComplete
  | ScanError

//  Endpoint result item for UI 

export interface EndpointResultItem {
  key: string
  url: string
  status: number
}

//  Verification finding item for UI 

export interface VerificationFindingItem {
  key: string
  subdomain: string
  endpoint: string
  status: number
  finding: string
  rule_id: string
}

//  Subdomain score item for UI 

export interface SubdomainScoreItem {
  subdomain: string
  score: number
  verified_findings: number
  unique_rules: number
  top_findings: TopFinding[]
}
