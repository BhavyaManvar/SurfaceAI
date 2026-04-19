'use client'

import { useState, useMemo, useRef, useEffect } from 'react'
import { EndpointResultItem } from '@/types'

interface EndpointResultsTableProps {
  endpoints: EndpointResultItem[]
  progress: { tested: number; total: number; percent: number } | null
  isScanning: boolean
}

export default function EndpointResultsTable({
  endpoints,
  progress,
  isScanning,
}: EndpointResultsTableProps) {
  const [searchQuery, setSearchQuery] = useState('')
  const [autoScroll, setAutoScroll] = useState(true)
  const bottomRef = useRef<HTMLDivElement>(null)

  // Auto-scroll to newest entry
  useEffect(() => {
    if (autoScroll && bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: 'smooth' })
    }
  }, [endpoints, autoScroll])

  const filtered = useMemo(() => {
    if (!searchQuery) return endpoints
    const q = searchQuery.toLowerCase()
    return endpoints.filter(e => e.url.toLowerCase().includes(q))
  }, [endpoints, searchQuery])

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="bg-cyber-dark/50 backdrop-blur-sm cyber-border p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-semibold text-cyber-secondary">
            Endpoint Discovery
          </h2>
          {isScanning && (
            <span className="flex items-center space-x-2 text-sm text-gray-400">
              <svg className="animate-spin h-4 w-4 text-cyber-secondary" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
              </svg>
              <span>Scanning endpoints…</span>
            </span>
          )}
        </div>

        {/* Progress bar */}
        {progress && (
          <div className="mb-4">
            <div className="flex justify-between text-sm mb-1">
              <span className="text-gray-400">
                Tested: {progress.tested.toLocaleString()} / {progress.total.toLocaleString()}
              </span>
              <span className="text-cyber-secondary font-semibold">{progress.percent}%</span>
            </div>
            <div className="relative h-2 bg-cyber-darker rounded-full overflow-hidden">
              <div
                className="absolute top-0 left-0 h-full bg-gradient-to-r from-cyber-secondary to-cyber-primary transition-all duration-300"
                style={{ width: `${progress.percent}%` }}
              />
            </div>
          </div>
        )}

        {/* Stats */}
        <div className="grid grid-cols-2 gap-4">
          <div>
            <div className="text-sm text-gray-400 mb-1">200 OK Endpoints Found</div>
            <div className="text-lg font-semibold text-cyber-primary">{endpoints.length}</div>
          </div>
          <div>
            <div className="text-sm text-gray-400 mb-1">Total Tested</div>
            <div className="text-lg font-semibold text-white">
              {progress ? progress.tested.toLocaleString() : '—'}
            </div>
          </div>
        </div>
      </div>

      {/* Table */}
      <div className="bg-cyber-dark/50 backdrop-blur-sm cyber-border">
        {/* Search + auto-scroll toggle */}
        <div className="p-4 border-b border-cyber-primary/20 flex gap-3 items-center">
          <input
            type="text"
            placeholder="Search endpoints…"
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            className="flex-1 px-4 py-2 bg-cyber-darker border border-cyber-primary/30
              rounded-lg focus:outline-none focus:ring-2 focus:ring-cyber-secondary/50
              text-white placeholder-gray-500"
          />
          <button
            onClick={() => setAutoScroll(v => !v)}
            className={`px-3 py-2 rounded-lg text-xs font-medium transition-colors ${
              autoScroll
                ? 'bg-cyber-secondary/20 text-cyber-secondary border border-cyber-secondary/40'
                : 'bg-gray-700/40 text-gray-400 border border-gray-600'
            }`}
          >
            {autoScroll ? 'Auto-scroll ON' : 'Auto-scroll OFF'}
          </button>
        </div>

        {filtered.length > 0 ? (
          <div className="overflow-x-auto max-h-[400px] overflow-y-auto">
            <table className="w-full">
              <thead className="bg-cyber-darker/50 sticky top-0">
                <tr>
                  <th className="text-left p-4 text-sm font-semibold text-gray-300">Endpoint URL</th>
                  <th className="text-left p-4 text-sm font-semibold text-gray-300 w-28">Status</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map(ep => (
                  <tr
                    key={ep.key}
                    className="border-t border-cyber-primary/10 hover:bg-cyber-darker/30 transition-colors"
                  >
                    <td className="p-4">
                      <a
                        href={ep.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="font-mono text-sm text-white hover:text-cyber-secondary transition-colors break-all"
                        title={ep.url}
                      >
                        {ep.url}
                      </a>
                    </td>
                    <td className="p-4">
                      <span className="px-3 py-1 rounded-full text-sm font-semibold bg-cyber-primary/20 text-cyber-primary">
                        {ep.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div ref={bottomRef} />
          </div>
        ) : (
          <div className="p-8 text-center">
            <p className="text-gray-500 text-sm">
              {isScanning
                ? 'Waiting for 200 OK endpoints…'
                : searchQuery
                  ? 'No endpoints match your search'
                  : 'No 200 OK endpoints discovered'}
            </p>
          </div>
        )}

        {filtered.length > 0 && (
          <div className="p-4 border-t border-cyber-primary/20 text-sm text-gray-400">
            Showing {filtered.length} of {endpoints.length} endpoints
          </div>
        )}
      </div>
    </div>
  )
}

