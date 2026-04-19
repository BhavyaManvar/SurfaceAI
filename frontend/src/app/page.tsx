'use client'

import { useState, useEffect, useRef, useCallback } from 'react'
import ScanForm from '@/components/ScanForm'
import ProgressTracker from '@/components/ProgressTracker'
import ResultsTable from '@/components/ResultsTable'
import EndpointResultsTable from '@/components/EndpointResultsTable'
import VerificationTable from '@/components/VerificationTable'
import ScoringTable from '@/components/ScoringTable'
import SurfaceHero from '@/components/hero/SurfaceHero'
import { getScanStreamUrl } from '@/lib/api'
import {
  ScanMode,
  ScanResult,
  EndpointResultItem,
  VerificationFindingItem,
  SubdomainScoreItem,
  SSEMessage,
} from '@/types'

/** Normalize a URL for client-side dedup (mirrors backend normalize_url). */
function normalizeUrl(url: string): string {
  try {
    const u = new URL(url)
    const path = u.pathname.replace(/\/+$/, '') || '/'
    return `${u.protocol}//${u.host}${path}`
  } catch {
    return url
  }
}

export default function Home() {
  const [scanId, setScanId] = useState<string | null>(null)
  const [scanMode, setScanMode] = useState<ScanMode>('all')
  const [isScanning, setIsScanning] = useState(false)
  const [subdomainResults, setSubdomainResults] = useState<ScanResult | null>(null)
  const [error, setError] = useState<string | null>(null)

  const [endpoints, setEndpoints] = useState<EndpointResultItem[]>([])
  const [verificationFindings, setVerificationFindings] = useState<VerificationFindingItem[]>([])
  const [subdomainScores, setSubdomainScores] = useState<SubdomainScoreItem[]>([])
  const [endpointProgress, setEndpointProgress] = useState<{
    tested: number; total: number; percent: number
  } | null>(null)
  const [isEndpointScanning, setIsEndpointScanning] = useState(false)
  const [endpointPhaseStarted, setEndpointPhaseStarted] = useState(false)

  const seenKeysRef = useRef<Set<string>>(new Set())
  const eventSourceRef = useRef<EventSource | null>(null)

  useEffect(() => { return () => { eventSourceRef.current?.close() } }, [])

  const connectSSE = useCallback((id: string, mode: ScanMode) => {
    const url = getScanStreamUrl(id)
    const es = new EventSource(url)
    eventSourceRef.current = es

    es.onmessage = (event) => {
      try {
        const msg: SSEMessage = JSON.parse(event.data)

        switch (msg.type) {
          case 'subdomain_scan_complete':
            setSubdomainResults({
              target: msg.target,
              scan_id: msg.scan_id,
              mode,
              total_tested: msg.total_tested,
              live_found: msg.live_found,
              redirects_found: msg.redirects_found,
              resolved: msg.resolved,
              progress: 100,
              elapsed_time: msg.duration_ms / 1000,
              duration_ms: msg.duration_ms,
              results: msg.results,
              scan_settings: msg.scan_settings,
              scan_config_hash: msg.scan_config_hash,
              started_at: msg.started_at ?? undefined,
              finished_at: msg.finished_at ?? undefined,
            })
            if (mode === 'subdomain') { setIsScanning(false); es.close() }
            break

          case 'endpoint_scan_starting':
            setIsEndpointScanning(true)
            setEndpointPhaseStarted(true)
            break

          case 'endpoint_200': {
            const key = normalizeUrl(msg.url)
            setEndpoints(prev => {
              if (prev.some(e => normalizeUrl(e.url) === key)) return prev
              return [...prev, { key, url: msg.url, status: 200 }]
            })
            break
          }

          case 'verified_finding': {
            const vKey = `${msg.endpoint}|${msg.finding}`
            setVerificationFindings(prev => {
              if (prev.some(f => f.endpoint === msg.endpoint && f.finding === msg.finding)) return prev
              return [...prev, { key: vKey, subdomain: msg.subdomain ?? '', endpoint: msg.endpoint, status: msg.status, finding: msg.finding, rule_id: msg.rule_id ?? '' }]
            })
            break
          }

          case 'subdomain_score': {
            const item: SubdomainScoreItem = {
              subdomain: msg.subdomain,
              score: msg.score,
              verified_findings: msg.verified_findings,
              unique_rules: msg.unique_rules,
              top_findings: msg.top_findings,
            }
            setSubdomainScores(prev => {
              const exists = prev.some(s => s.subdomain === msg.subdomain)
              const next = exists
                ? prev.map(s => s.subdomain === msg.subdomain ? item : s)
                : [...prev, item]
              return next.sort((a, b) => b.score - a.score || a.subdomain.localeCompare(b.subdomain))
            })
            break
          }

          case 'endpoint_progress':
            setEndpointProgress({ tested: msg.tested, total: msg.total, percent: msg.percent })
            break

          case 'endpoint_scan_complete':
            setIsEndpointScanning(false)
            break

          case 'scan_complete':
            setIsScanning(false)
            setIsEndpointScanning(false)
            es.close()
            break

          case 'scan_error':
            setError(msg.error)
            setIsScanning(false)
            setIsEndpointScanning(false)
            es.close()
            break

          default:
            break
        }
      } catch {
        // ignore parse errors
      }
    }

    es.onerror = () => { /* EventSource auto-reconnects */ }
  }, [])

  const handleScanStart = (newScanId: string, mode: ScanMode) => {
    setScanId(newScanId)
    setScanMode(mode)
    setIsScanning(true)
    setSubdomainResults(null)
    setEndpoints([])
    setVerificationFindings([])
    setSubdomainScores([])
    setEndpointProgress(null)
    setIsEndpointScanning(false)
    setEndpointPhaseStarted(mode === 'endpoint')
    setError(null)
    seenKeysRef.current = new Set()
    connectSSE(newScanId, mode)
  }

  const handleScanComplete = (scanResults: ScanResult) => {
    setSubdomainResults(scanResults)
  }

  const handleScanError = (errorMessage: string) => {
    setError(errorMessage)
    setIsScanning(false)
    setIsEndpointScanning(false)
    setScanId(null)
    eventSourceRef.current?.close()
  }

  const handleReset = () => {
    eventSourceRef.current?.close()
    setScanId(null)
    setIsScanning(false)
    setSubdomainResults(null)
    setEndpoints([])
    setVerificationFindings([])
    setSubdomainScores([])
    setEndpointProgress(null)
    setIsEndpointScanning(false)
    setEndpointPhaseStarted(false)
    setError(null)
    seenKeysRef.current = new Set()
  }

  const showSubdomainProgress = isScanning && scanId && !subdomainResults && scanMode !== 'endpoint'
  const showEndpointSection = endpointPhaseStarted || (scanMode === 'endpoint' && isScanning)

  return (
    <>
      {/* ── Hero design (full-width, first thing the visitor sees) ── */}
      <SurfaceHero />

      {/* ── Scan interface ── */}
      <main id="scan" className="min-h-screen bg-cyber-darker scroll-mt-0">
        <div className="container mx-auto px-4 py-8 max-w-7xl">

          {/* Scan mode info cards — always visible above the form */}
          <div className="mb-6 grid grid-cols-1 sm:grid-cols-3 gap-4 text-left">
            <div className="p-4 bg-cyber-dark/30 rounded-lg border border-gray-700/50">
              <div className="text-cyber-primary font-semibold text-sm mb-1">⚡ All Scan</div>
              <div className="text-gray-500 text-xs">Subdomain enumeration then endpoint discovery on live hosts</div>
            </div>
            <div className="p-4 bg-cyber-dark/30 rounded-lg border border-gray-700/50">
              <div className="text-cyber-primary font-semibold text-sm mb-1">🌐 Subdomain Scan</div>
              <div className="text-gray-500 text-xs">Discover subdomains using wordlist-based brute-force</div>
            </div>
            <div className="p-4 bg-cyber-dark/30 rounded-lg border border-gray-700/50">
              <div className="text-cyber-primary font-semibold text-sm mb-1">🔍 Endpoint Scan</div>
              <div className="text-gray-500 text-xs">Enumerate paths under a specific URL for API surface mapping</div>
            </div>
          </div>

          {/* Scan form */}
          <div className="mb-8">
            <div className="mb-6 text-center">
              <h2 className="text-3xl font-bold text-cyber-primary mb-2">Choose Your Scan Mode</h2>
              <p className="text-gray-400">Configure and launch an attack surface scan below.</p>
            </div>
            <ScanForm onScanStart={handleScanStart} isScanning={isScanning} onReset={handleReset} />
          </div>

          {error && (
            <div className="mb-8 p-4 bg-cyber-error/10 border border-cyber-error/30 rounded-lg">
              <div className="flex items-start space-x-3">
                <svg className="w-5 h-5 text-cyber-error mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                    d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <div>
                  <h3 className="text-cyber-error font-semibold mb-1">Scan Failed</h3>
                  <p className="text-sm text-gray-300">{error}</p>
                </div>
              </div>
            </div>
          )}

          {showSubdomainProgress && (
            <div className="mb-8">
              <ProgressTracker scanId={scanId!} onComplete={handleScanComplete} onError={handleScanError} />
            </div>
          )}

          {subdomainResults && (
            <div className="mb-8">
              <ResultsTable results={subdomainResults} />
            </div>
          )}

          {showEndpointSection && (
            <div className="mb-8">
              <EndpointResultsTable endpoints={endpoints} progress={endpointProgress} isScanning={isEndpointScanning} />
            </div>
          )}

          {verificationFindings.length > 0 && (
            <div className="mb-8">
              <VerificationTable findings={verificationFindings} />
            </div>
          )}

          {subdomainScores.length > 0 && (
            <div className="mb-8">
              <ScoringTable scores={subdomainScores} />
            </div>
          )}

        </div>
      </main>

      {/* ── Footer ── */}
      <footer className="bg-cyber-dark border-t border-gray-700/40">
        <div className="container mx-auto px-4 py-10 max-w-7xl">
          <div className="flex flex-col md:flex-row justify-between items-start gap-10">

            {/* Left — 3-5 short items */}
            <div className="flex flex-col gap-3 text-sm">
              <span className="font-bold text-cyber-primary tracking-tight text-base">Other Projects</span>
              <a href="https://github.com/BhavyaManvar/Automated_Vulnerabilities_Scanner" target="_blank" rel="noopener" className="text-gray-400 hover:text-white transition-colors">Automated Vulnerability Scanner</a>
              <a href="https://github.com/BhavyaManvar/QR_scanner" target="_blank" rel="noopener" className="text-gray-400 hover:text-white transition-colors">QR code Vulnerability Scanner</a>
              <a href="https://github.com/BhavyaManvar/warehouse_robot" target="_blank" rel="noopener" className="text-gray-400 hover:text-white transition-colors">Warehous Robot</a>
              <a href="https://github.com/BhavyaManvar/PortStorm" target="_blank" rel="noopener" className="text-gray-400 hover:text-white transition-colors">PortStorm</a>
            </div>

            {/* Right — social icons + text */}
            <div className="flex flex-col items-end gap-3">
              <div className="flex items-center gap-2">
                {/* Google */}
                <a href="https://www.google.com/search?q=bhavya+Manvar" target="_blank" rel="noopener"
                  className="inline-flex items-center justify-center h-9 w-9 rounded-md border border-gray-700 bg-transparent hover:bg-gray-700/40 transition-colors">
                  <img src="https://cdn.shadcnstudio.com/ss-assets/brand-logo/google-icon.png?width=20&height=20&format=auto" alt="Google" className="size-5" />
                </a>
                {/* Facebook */}
                <a href="https://www.linkedin.com/in/bhavya-manvar" target="_blank" rel="noopener"
                  className="inline-flex items-center justify-center h-9 w-9 rounded-md border border-gray-700 bg-transparent hover:bg-gray-700/40 transition-colors">
                  <img src="https://upload.wikimedia.org/wikipedia/commons/c/ca/LinkedIn_logo_initials.png" alt="Facebook" className="size-5" />
                </a>
                {/* GitHub */}
                <a href="https://github.com/BhavyaManvar" target="_blank" rel="noopener"
                  className="inline-flex items-center justify-center h-9 w-9 rounded-md border border-gray-700 bg-transparent hover:bg-gray-700/40 transition-colors">
                  <img src="https://cdn.shadcnstudio.com/ss-assets/brand-logo/github-icon.png?width=20&height=20&format=auto" alt="GitHub" className="size-5 invert" />
                </a>
              </div>
              <p className="text-xs text-gray-500 text-right">
                Advanced attack surface intelligence platform.<br />
                Built for security teams and researchers.
              </p>
            </div>

          </div>
        </div>
      </footer>
    </>
  )
}
