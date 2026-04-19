'use client'

import { useState } from 'react'
import { ScanResult, SubdomainResult } from '@/types'

interface ResultsTableProps {
  results: ScanResult
}

export default function ResultsTable({ results }: ResultsTableProps) {
  const [sortField, setSortField] = useState<'subdomain' | 'status'>('subdomain')
  const [sortDirection, setSortDirection] = useState<'asc' | 'desc'>('asc')
  const [searchQuery, setSearchQuery] = useState('')

  // Filter results based on search
  const filteredResults = results.results.filter(result =>
    result.subdomain.toLowerCase().includes(searchQuery.toLowerCase())
  )

  // Sort results
  const sortedResults = [...filteredResults].sort((a, b) => {
    if (sortField === 'subdomain') {
      return sortDirection === 'asc'
        ? a.subdomain.localeCompare(b.subdomain)
        : b.subdomain.localeCompare(a.subdomain)
    } else {
      const statusA = a.status ?? 0
      const statusB = b.status ?? 0
      return sortDirection === 'asc'
        ? statusA - statusB
        : statusB - statusA
    }
  })

  const handleSort = (field: 'subdomain' | 'status') => {
    if (sortField === field) {
      setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc')
    } else {
      setSortField(field)
      setSortDirection('asc')
    }
  }

  const getStatusColor = (status: number | null) => {
    if (!status) return 'text-gray-400'
    if (status >= 200 && status < 300) return 'text-cyber-primary'
    if (status >= 300 && status < 400) return 'text-cyber-secondary'
    if (status >= 400 && status < 500) return 'text-yellow-400'
    return 'text-gray-400'
  }

  const getStatusBadge = (status: number | null) => {
    if (!status) return 'bg-gray-400/20 text-gray-400'
    if (status >= 200 && status < 300) return 'bg-cyber-primary/20 text-cyber-primary'
    if (status >= 300 && status < 400) return 'bg-cyber-secondary/20 text-cyber-secondary'
    if (status >= 400 && status < 500) return 'bg-yellow-400/20 text-yellow-400'
    return 'bg-gray-400/20 text-gray-400'
  }

  return (
    <div className="space-y-4">
      {/* Summary Stats */}
      <div className="bg-cyber-dark/50 backdrop-blur-sm cyber-border p-6">
        <h2 className="text-xl font-semibold text-cyber-primary mb-4">
          Scan Results
        </h2>
        
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div>
            <div className="text-sm text-gray-400 mb-1">Target</div>
            <div className="text-lg font-semibold text-white font-mono">
              {results.target}
            </div>
          </div>
          
          <div>
            <div className="text-sm text-gray-400 mb-1">Total Tested</div>
            <div className="text-lg font-semibold text-white">
              {results.total_tested.toLocaleString()}
            </div>
          </div>
          
          <div>
            <div className="text-sm text-gray-400 mb-1">Live Found</div>
            <div className="text-lg font-semibold text-cyber-primary">
              {results.live_found}
            </div>
          </div>
          
          <div>
            <div className="text-sm text-gray-400 mb-1">Time Taken</div>
            <div className="text-lg font-semibold text-cyber-secondary">
              {(results.elapsed_time || (results.duration_ms / 1000)).toFixed(2)}s
            </div>
          </div>
        </div>
      </div>

      {/* Results Table */}
      <div className="bg-cyber-dark/50 backdrop-blur-sm cyber-border">
        {/* Search Bar */}
        <div className="p-4 border-b border-cyber-primary/20">
          <input
            type="text"
            placeholder="Search subdomains..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full px-4 py-2 bg-cyber-darker border border-cyber-primary/30 
              rounded-lg focus:outline-none focus:ring-2 focus:ring-cyber-primary/50
              text-white placeholder-gray-500"
          />
        </div>

        {/* Table */}
        {sortedResults.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-cyber-darker/50">
                <tr>
                  <th className="text-left p-4 text-sm font-semibold text-gray-300">
                    <button
                      onClick={() => handleSort('subdomain')}
                      className="flex items-center space-x-2 hover:text-cyber-primary transition-colors"
                    >
                      <span>Subdomain</span>
                      {sortField === 'subdomain' && (
                        <svg
                          className={`w-4 h-4 transform ${sortDirection === 'desc' ? 'rotate-180' : ''}`}
                          fill="none"
                          viewBox="0 0 24 24"
                          stroke="currentColor"
                        >
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 15l7-7 7 7" />
                        </svg>
                      )}
                    </button>
                  </th>
                  <th className="text-left p-4 text-sm font-semibold text-gray-300">
                    <button
                      onClick={() => handleSort('status')}
                      className="flex items-center space-x-2 hover:text-cyber-primary transition-colors"
                    >
                      <span>Status Code</span>
                      {sortField === 'status' && (
                        <svg
                          className={`w-4 h-4 transform ${sortDirection === 'desc' ? 'rotate-180' : ''}`}
                          fill="none"
                          viewBox="0 0 24 24"
                          stroke="currentColor"
                        >
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 15l7-7 7 7" />
                        </svg>
                      )}
                    </button>
                  </th>
                  <th className="text-left p-4 text-sm font-semibold text-gray-300">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody>
                {sortedResults.map((result, index) => (
                  <tr
                    key={index}
                    className="border-t border-cyber-primary/10 hover:bg-cyber-darker/30 transition-colors"
                  >
                    <td className="p-4">
                      <span className="font-mono text-white">{result.subdomain}</span>
                    </td>
                    <td className="p-4">
                      <span className={`px-3 py-1 rounded-full text-sm font-semibold ${getStatusBadge(result.status)}`}>
                        {result.status ?? 'N/A'}
                      </span>
                    </td>
                    <td className="p-4">
                      <a
                        href={result.final_url || result.url || `http://${result.subdomain}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-cyber-primary hover:text-cyber-primary/80 transition-colors
                          flex items-center space-x-1 text-sm"
                      >
                        <span>Visit</span>
                        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} 
                            d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                        </svg>
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-8 text-center">
            <div className="inline-flex items-center justify-center w-16 h-16 bg-gray-700/30 rounded-full mb-4">
              <svg className="w-8 h-8 text-gray-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} 
                  d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
            </div>
            <h3 className="text-lg font-semibold text-gray-400 mb-2">
              No results found
            </h3>
            <p className="text-sm text-gray-500">
              {searchQuery ? 'Try adjusting your search query' : 'No live subdomains discovered'}
            </p>
          </div>
        )}

        {/* Footer */}
        {sortedResults.length > 0 && (
          <div className="p-4 border-t border-cyber-primary/20 text-sm text-gray-400">
            Showing {sortedResults.length} of {results.live_found} results
          </div>
        )}
      </div>
    </div>
  )
}
