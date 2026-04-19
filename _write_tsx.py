import pathlib

ROOT = pathlib.Path(r"C:\Users\Bhavya Manvar\Surfaceai\frontend\src")

#  ScanForm.tsx 
SCAN_FORM = r"""'use client'

import { useState, FormEvent } from 'react'
import { startScan, StartScanOptions } from '@/lib/api'
import { validateDomain, sanitizeDomain, validateEndpointUrl, normalizeEndpointUrl } from '@/lib/validation'
import { ScanStartResponse, ScanMode, ScanSize } from '@/types'

interface ScanFormProps {
  onScanStart: (scanId: string, mode: ScanMode) => void
  isScanning: boolean
  onReset: () => void
}

const MODE_OPTIONS: { value: ScanMode; label: string; description: string }[] = [
  { value: 'all',       label: 'All Scan',       description: 'Subdomain enumeration + endpoint discovery' },
  { value: 'subdomain', label: 'Subdomain Scan',  description: 'Subdomain discovery only' },
  { value: 'endpoint',  label: 'Endpoint Scan',   description: 'Endpoint discovery on a specific URL' },
]

const SIZE_OPTIONS: { value: ScanSize; label: string; description: string }[] = [
  { value: 'small',  label: 'Small',  description: 'common.txt (~4k entries) \u2014 fast' },
  { value: 'medium', label: 'Medium', description: 'raft-medium-files.txt (~17k) \u2014 thorough' },
  { value: 'large',  label: 'Large',  description: 'raft-medium-directories + common (~35k) \u2014 deep' },
]

export default function ScanForm({ onScanStart, isScanning, onReset }: ScanFormProps) {
  const [mode, setMode] = useState<ScanMode>('all')
  const [target, setTarget] = useState('')
  const [size, setSize] = useState<ScanSize>('small')
  const [endpointUrl, setEndpointUrl] = useState('')
  const [consistencyMode, setConsistencyMode] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(false)

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setError(null)

    if (mode === 'all' || mode === 'subdomain') {
      const v = validateDomain(target)
      if (!v.valid) { setError(v.error || 'Invalid domain'); return }
    } else {
      const v = validateEndpointUrl(endpointUrl)
      if (!v.valid) { setError(v.error || 'Invalid URL'); return }
    }

    setIsLoading(true)
    try {
      const options: StartScanOptions = { mode, consistencyMode, size }
      if (mode === 'all' || mode === 'subdomain') {
        options.target = sanitizeDomain(target)
      } else {
        options.endpointUrl = normalizeEndpointUrl(endpointUrl)
      }
      const response = await startScan(options) as ScanStartResponse
      setIsLoading(false)
      onScanStart(response.scan_id, mode)
    } catch (err: any) {
      setError(err.message || 'Failed to start scan')
      setIsLoading(false)
    }
  }

  const handleReset = () => {
    setTarget(''); setEndpointUrl(''); setError(null); setIsLoading(false)
    onReset()
  }

  const isFormEmpty = mode === 'endpoint' ? !endpointUrl.trim() : !target.trim()

  const modeCardClass = (active: boolean) =>
    `text-left px-4 py-3 rounded-lg border transition-all disabled:opacity-50 disabled:cursor-not-allowed ${
      active
        ? 'border-cyber-primary bg-cyber-primary/10 text-cyber-primary'
        : 'border-gray-600 bg-cyber-darker text-gray-400 hover:border-gray-400'
    }`

  const sizeCardClass = (active: boolean) =>
    `text-left px-3 py-2.5 rounded-lg border transition-all disabled:opacity-50 disabled:cursor-not-allowed ${
      active
        ? 'border-cyber-primary bg-cyber-primary/10 text-cyber-primary'
        : 'border-gray-600 bg-cyber-darker text-gray-400 hover:border-gray-400'
    }`

  const inputClass = (hasError: boolean) =>
    `w-full px-4 py-3 bg-cyber-darker border rounded-lg focus:outline-none focus:ring-2 transition-all disabled:opacity-50 disabled:cursor-not-allowed text-white placeholder-gray-500 ${
      hasError
        ? 'border-cyber-error focus:ring-cyber-error/50'
        : 'border-cyber-primary/30 focus:ring-cyber-primary/50 focus:border-cyber-primary'
    }`

  return (
    <div className="bg-cyber-dark/50 backdrop-blur-sm cyber-border p-6">
      <h2 className="text-xl font-semibold text-cyber-primary mb-6">Scan Configuration</h2>

      <form onSubmit={handleSubmit} className="space-y-5">

        {/* Scan Mode */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">Scan Mode</label>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            {MODE_OPTIONS.map(opt => (
              <button
                key={opt.value}
                type="button"
                disabled={isScanning}
                onClick={() => { setMode(opt.value); setError(null) }}
                className={modeCardClass(mode === opt.value)}
              >
                <div className="font-semibold text-sm">{opt.label}</div>
                <div className="text-xs mt-0.5 opacity-70">{opt.description}</div>
              </button>
            ))}
          </div>
        </div>

        {/* All / Subdomain inputs */}
        {(mode === 'all' || mode === 'subdomain') && (
          <>
            <div>
              <label htmlFor="target" className="block text-sm font-medium text-gray-300 mb-2">
                Target Domain
              </label>
              <input
                type="text"
                id="target"
                value={target}
                onChange={e => setTarget(e.target.value)}
                placeholder="example.com"
                disabled={isScanning}
                className={inputClass(!!error)}
              />
              <p className="mt-1.5 text-xs text-gray-500">Enter domain without protocol \u2014 e.g. example.com</p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Scan Size
                <span className="ml-2 text-xs text-gray-500 font-normal">(endpoint wordlist depth)</span>
              </label>
              <div className="grid grid-cols-3 gap-3">
                {SIZE_OPTIONS.map(opt => (
                  <button
                    key={opt.value}
                    type="button"
                    disabled={isScanning}
                    onClick={() => setSize(opt.value)}
                    className={sizeCardClass(size === opt.value)}
                  >
                    <div className="font-semibold text-sm">{opt.label}</div>
                    <div className="text-xs mt-0.5 opacity-70">{opt.description}</div>
                  </button>
                ))}
              </div>
            </div>
          </>
        )}

        {/* Endpoint mode inputs */}
        {mode === 'endpoint' && (
          <>
            <div>
              <label htmlFor="endpointUrl" className="block text-sm font-medium text-gray-300 mb-2">
                Endpoint URL
              </label>
              <input
                type="text"
                id="endpointUrl"
                value={endpointUrl}
                onChange={e => setEndpointUrl(e.target.value)}
                placeholder="https://example.com/api/v1/"
                disabled={isScanning}
                className={inputClass(!!error)}
              />
              <div className="mt-1.5 text-xs text-gray-500 space-y-0.5">
                <p>Enter a full URL. Paths are appended after the last path segment.</p>
                <p><span className="text-gray-400">Example:</span> https://xyz.com/api/v1/ scans under /api/v1/</p>
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Scan Size</label>
              <div className="grid grid-cols-3 gap-3">
                {SIZE_OPTIONS.map(opt => (
                  <button
                    key={opt.value}
                    type="button"
                    disabled={isScanning}
                    onClick={() => setSize(opt.value)}
                    className={sizeCardClass(size === opt.value)}
                  >
                    <div className="font-semibold text-sm">{opt.label}</div>
                    <div className="text-xs mt-0.5 opacity-70">{opt.description}</div>
                  </button>
                ))}
              </div>
            </div>
          </>
        )}

        {/* Error */}
        {error && (
          <p className="text-sm text-cyber-error flex items-center space-x-1">
            <svg className="w-4 h-4 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span>{error}</span>
          </p>
        )}

        {/* Consistency Mode toggle */}
        <div className="flex items-center justify-between py-2 px-3 bg-cyber-darker/50 rounded-lg border border-gray-700/50">
          <div>
            <p className="text-sm text-gray-300 font-medium">Consistency Mode</p>
            <p className="text-xs text-gray-500 mt-0.5">Fixed concurrency + timeouts for reproducible results</p>
          </div>
          <button
            type="button"
            disabled={isScanning}
            onClick={() => setConsistencyMode(v => !v)}
            className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors focus:outline-none disabled:opacity-50 ${consistencyMode ? 'bg-cyber-primary' : 'bg-gray-600'}`}
          >
            <span className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${consistencyMode ? 'translate-x-6' : 'translate-x-1'}`} />
          </button>
        </div>

        {/* Submit */}
        <div className="flex space-x-3">
          <button
            type="submit"
            disabled={isScanning || isLoading || isFormEmpty}
            className={`flex-1 px-6 py-3 rounded-lg font-semibold transition-all ${
              isScanning || isLoading || isFormEmpty
                ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
                : 'bg-cyber-primary text-cyber-dark hover:bg-cyber-primary/90 cyber-glow'
            }`}
          >
            {isLoading ? (
              <span className="flex items-center justify-center space-x-2">
                <svg className="animate-spin h-5 w-5" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor"
                    d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                </svg>
                <span>Starting...</span>
              </span>
            ) : isScanning ? (
              <span className="flex items-center justify-center space-x-2">
                <svg className="animate-pulse h-5 w-5" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd"
                    d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-12a1 1 0 10-2 0v4a1 1 0 00.293.707l2.828 2.829a1 1 0 101.415-1.415L11 9.586V6z"
                    clipRule="evenodd" />
                </svg>
                <span>Scanning...</span>
              </span>
            ) : (
              'Start Scan'
            )}
          </button>

          {isScanning && (
            <button
              type="button"
              onClick={handleReset}
              className="px-6 py-3 rounded-lg font-semibold transition-all bg-cyber-error/20 text-cyber-error hover:bg-cyber-error/30 border border-cyber-error/30"
            >
              Cancel
            </button>
          )}
        </div>
      </form>
    </div>
  )
}
"""

#  page.tsx 
PAGE = r"""'use client'

import { useState, useEffect, useRef, useCallback } from 'react'
import ScanForm from '@/components/ScanForm'
import ProgressTracker from '@/components/ProgressTracker'
import ResultsTable from '@/components/ResultsTable'
import EndpointResultsTable from '@/components/EndpointResultsTable'
import { getScanStreamUrl } from '@/lib/api'
import {
  ScanMode,
  ScanResult,
  EndpointResultItem,
  SSEMessage,
} from '@/types'

/** Client-side dedup key matching backend logic. */
function endpointDedupKey(msg: SSEMessage): string | null {
  if (msg.type === 'endpoint_found') return `${msg.url}|${msg.status}`
  if (msg.type === 'endpoint_redirect') return `${msg.url}|${msg.final_url}`
  return null
}

export default function Home() {
  const [scanId, setScanId] = useState<string | null>(null)
  const [scanMode, setScanMode] = useState<ScanMode>('all')
  const [isScanning, setIsScanning] = useState(false)
  const [subdomainResults, setSubdomainResults] = useState<ScanResult | null>(null)
  const [error, setError] = useState<string | null>(null)

  const [endpoints, setEndpoints] = useState<EndpointResultItem[]>([])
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

          case 'endpoint_found':
          case 'endpoint_redirect': {
            const key = endpointDedupKey(msg)
            if (key && !seenKeysRef.current.has(key)) {
              seenKeysRef.current.add(key)
              const item: EndpointResultItem = {
                key,
                subdomain: msg.subdomain,
                url: msg.url,
                status: msg.status,
                content_type: msg.content_type,
                final_url: msg.final_url,
                redirect_chain: msg.redirect_chain,
                display: msg.type === 'endpoint_redirect' ? msg.display : undefined,
                isRedirect: msg.type === 'endpoint_redirect',
              }
              setEndpoints(prev => [...prev, item])
            }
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
    setEndpointProgress(null)
    setIsEndpointScanning(false)
    setEndpointPhaseStarted(false)
    setError(null)
    seenKeysRef.current = new Set()
  }

  const showSubdomainProgress = isScanning && scanId && !subdomainResults && scanMode !== 'endpoint'
  const showEndpointSection = endpointPhaseStarted || (scanMode === 'endpoint' && isScanning)

  return (
    <main className="min-h-screen bg-cyber-darker">
      <header className="border-b border-cyber-primary/20 bg-cyber-dark/50 backdrop-blur-sm">
        <div className="container mx-auto px-4 py-6">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 bg-cyber-primary/20 rounded-lg flex items-center justify-center">
              <span className="text-cyber-primary text-xl font-bold">S</span>
            </div>
            <div>
              <h1 className="text-2xl font-bold text-cyber-primary">SurfaceAI</h1>
              <p className="text-sm text-gray-400">Asset Discovery Platform</p>
            </div>
          </div>
        </div>
      </header>

      <div className="container mx-auto px-4 py-8 max-w-7xl">
        <div className="mb-8">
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

        {!isScanning && !subdomainResults && !error && endpoints.length === 0 && (
          <div className="text-center py-16">
            <div className="inline-flex items-center justify-center w-20 h-20 bg-cyber-primary/10 rounded-full mb-4">
              <svg className="w-10 h-10 text-cyber-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
            </div>
            <h2 className="text-xl font-semibold text-gray-300 mb-2">Ready to Discover Assets</h2>
            <p className="text-gray-500 max-w-md mx-auto">Choose a scan mode above and enter a target to begin.</p>
            <div className="mt-6 grid grid-cols-1 sm:grid-cols-3 gap-4 text-left max-w-2xl mx-auto">
              <div className="p-4 bg-cyber-dark/30 rounded-lg border border-gray-700/50">
                <div className="text-cyber-primary font-semibold text-sm mb-1">All Scan</div>
                <div className="text-gray-500 text-xs">Subdomain enumeration then endpoint discovery on live hosts</div>
              </div>
              <div className="p-4 bg-cyber-dark/30 rounded-lg border border-gray-700/50">
                <div className="text-cyber-primary font-semibold text-sm mb-1">Subdomain Scan</div>
                <div className="text-gray-500 text-xs">Discover subdomains using wordlist-based brute-force</div>
              </div>
              <div className="p-4 bg-cyber-dark/30 rounded-lg border border-gray-700/50">
                <div className="text-cyber-primary font-semibold text-sm mb-1">Endpoint Scan</div>
                <div className="text-gray-500 text-xs">Enumerate paths under a specific URL for API surface mapping</div>
              </div>
            </div>
          </div>
        )}
      </div>
    </main>
  )
}
"""

pathlib.Path(r"C:\Users\Bhavya Manvar\Surfaceai\frontend\src\components\ScanForm.tsx").write_text(SCAN_FORM, encoding="utf-8")
pathlib.Path(r"C:\Users\Bhavya Manvar\Surfaceai\frontend\src\app\page.tsx").write_text(PAGE, encoding="utf-8")
print("Done. ScanForm:", len(SCAN_FORM), "page:", len(PAGE))
