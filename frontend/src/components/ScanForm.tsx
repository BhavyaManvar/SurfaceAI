'use client'

import { useState, FormEvent } from 'react'
import { startScan, StartScanOptions } from '@/lib/api'
import { validateDomain, sanitizeDomain, validateEndpointUrl, normalizeEndpointUrl } from '@/lib/validation'
import { ScanStartResponse, ScanMode, ScanSize } from '@/types'
import ScanModeSelector from '@/components/ScanModeSelector'
import ScanSizeSelector from '@/components/ScanSizeSelector'

interface ScanFormProps {
  onScanStart: (scanId: string, mode: ScanMode) => void
  isScanning: boolean
  onReset: () => void
}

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

  const inputClass = (hasError: boolean) =>
    `w-full px-4 py-3 bg-cyber-darker border rounded-lg focus:outline-none focus:ring-2 transition-all disabled:opacity-50 disabled:cursor-not-allowed text-white placeholder-gray-500 ${
      hasError
        ? 'border-cyber-error focus:ring-cyber-error/50'
        : 'border-cyber-primary/30 focus:ring-cyber-primary/50 focus:border-cyber-primary'
    }`

  return (
    <form onSubmit={handleSubmit} className="space-y-5">

        {/* Scan Mode — liquid radio selector */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">Scan Mode</label>
          <ScanModeSelector
            value={mode}
            onChange={(v) => { setMode(v); setError(null) }}
            disabled={isScanning}
          />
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
              <ScanSizeSelector value={size} onChange={setSize} disabled={isScanning} />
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
              <ScanSizeSelector value={size} onChange={setSize} disabled={isScanning} />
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
  )
}
