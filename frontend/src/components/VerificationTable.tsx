'use client'

import { useState, useMemo } from 'react'
import { VerificationFindingItem } from '@/types'

interface VerificationTableProps {
  findings: VerificationFindingItem[]
}

export default function VerificationTable({ findings }: VerificationTableProps) {
  const [searchQuery, setSearchQuery] = useState('')

  const filtered = useMemo(() => {
    if (!searchQuery) return findings
    const q = searchQuery.toLowerCase()
    return findings.filter(
      f =>
        f.endpoint.toLowerCase().includes(q) ||
        f.finding.toLowerCase().includes(q)
    )
  }, [findings, searchQuery])

  return (
    <div className="space-y-4">
      <div className="bg-cyber-dark/50 backdrop-blur-sm cyber-border p-6">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-xl font-semibold text-cyber-error">
              Verified Findings
            </h2>
            <p className="text-sm text-gray-400 mt-1">
              Endpoints matching DATA.txt security rules
            </p>
          </div>
          <div className="text-right">
            <div className="text-2xl font-bold text-cyber-error">{findings.length}</div>
            <div className="text-xs text-gray-400">findings</div>
          </div>
        </div>
      </div>

      <div className="bg-cyber-dark/50 backdrop-blur-sm cyber-border">
        {/* Search */}
        <div className="p-4 border-b border-cyber-error/20">
          <input
            type="text"
            placeholder="Search findings"
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            className="w-full px-4 py-2 bg-cyber-darker border border-cyber-error/30
              rounded-lg focus:outline-none focus:ring-2 focus:ring-cyber-error/50
              text-white placeholder-gray-500"
          />
        </div>

        {filtered.length > 0 ? (
          <div className="overflow-x-auto max-h-[400px] overflow-y-auto">
            <table className="w-full">
              <thead className="bg-cyber-darker/50 sticky top-0">
                <tr>
                  <th className="text-left p-4 text-sm font-semibold text-gray-300">Endpoint URL</th>
                  <th className="text-left p-4 text-sm font-semibold text-gray-300 w-24">Status</th>
                  <th className="text-left p-4 text-sm font-semibold text-gray-300 w-64">Finding</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map(f => (
                  <tr
                    key={f.key}
                    className="border-t border-cyber-error/10 hover:bg-cyber-darker/30 transition-colors"
                  >
                    <td className="p-4">
                      <a
                        href={f.endpoint}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="font-mono text-sm text-white hover:text-cyber-secondary transition-colors break-all"
                        title={f.endpoint}
                      >
                        {f.endpoint}
                      </a>
                    </td>
                    <td className="p-4">
                      <span className="px-3 py-1 rounded-full text-sm font-semibold bg-cyber-primary/20 text-cyber-primary">
                        {f.status}
                      </span>
                    </td>
                    <td className="p-4">
                      <span className="text-sm text-cyber-error font-medium">
                        {f.finding}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-8 text-center">
            <p className="text-gray-500 text-sm">
              {searchQuery ? 'No findings match your search' : 'No verified findings yet'}
            </p>
          </div>
        )}

        {filtered.length > 0 && (
          <div className="p-4 border-t border-cyber-error/20 text-sm text-gray-400">
            Showing {filtered.length} of {findings.length} findings
          </div>
        )}
      </div>
    </div>
  )
}
