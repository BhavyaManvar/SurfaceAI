'use client'

import { SubdomainScoreItem } from '@/types'

interface Props {
  scores: SubdomainScoreItem[]
}

function ScoreBar({ score }: { score: number }) {
  const pct = Math.min(100, Math.max(0, score))
  const color =
    pct >= 70 ? 'bg-red-500' : pct >= 40 ? 'bg-yellow-500' : 'bg-green-500'

  return (
    <div className="flex items-center gap-2 min-w-[120px]">
      <div className="flex-1 h-2 rounded-full bg-gray-700 overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${color}`}
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className={`text-sm font-bold tabular-nums ${
        pct >= 70 ? 'text-red-400' : pct >= 40 ? 'text-yellow-400' : 'text-green-400'
      }`}>
        {pct}
      </span>
    </div>
  )
}

export default function ScoringTable({ scores }: Props) {
  const sorted = [...scores].sort((a, b) => b.score - a.score || a.subdomain.localeCompare(b.subdomain))

  return (
    <div className="mt-6">
      <h2 className="text-xl font-semibold text-white mb-3">
        Subdomain Risk Scores
        <span className="ml-2 text-sm font-normal text-gray-400">
          ({sorted.length} {sorted.length === 1 ? 'host' : 'hosts'})
        </span>
      </h2>

      <div className="overflow-x-auto rounded-lg border border-gray-700">
        <table className="w-full text-sm text-left text-gray-300">
          <thead className="text-xs uppercase tracking-wider text-gray-400 bg-gray-800 border-b border-gray-700">
            <tr>
              <th className="px-4 py-3 w-1/3">Subdomain</th>
              <th className="px-4 py-3 w-40">Score / 100</th>
              <th className="px-4 py-3 text-center">Verified Findings</th>
              <th className="px-4 py-3 text-center">Unique Rules</th>
              <th className="px-4 py-3">Top Finding</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((row, i) => {
              const topFinding = row.top_findings?.[0]
              const isEven = i % 2 === 0
              return (
                <tr
                  key={row.subdomain}
                  className={`border-b border-gray-700/50 ${
                    isEven ? 'bg-gray-900' : 'bg-gray-800/40'
                  } hover:bg-gray-700/40 transition-colors`}
                >
                  <td className="px-4 py-3 font-mono text-xs text-blue-300 break-all">
                    {row.subdomain}
                  </td>
                  <td className="px-4 py-3">
                    <ScoreBar score={row.score} />
                  </td>
                  <td className="px-4 py-3 text-center">
                    <span className="text-white font-semibold">{row.verified_findings}</span>
                  </td>
                  <td className="px-4 py-3 text-center">
                    <span className="text-gray-400">{row.unique_rules}</span>
                  </td>
                  <td className="px-4 py-3 text-xs text-gray-300 max-w-xs truncate">
                    {topFinding ? (
                      <span title={topFinding.finding}>
                        {topFinding.finding}
                        <span className="ml-1 text-gray-500">
                          [{topFinding.rule_id}]
                        </span>
                      </span>
                    ) : (
                      <span className="text-gray-600 italic">—</span>
                    )}
                  </td>
                </tr>
              )
            })}

            {sorted.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-8 text-center text-gray-500 italic">
                  No scores yet — waiting for scan to complete…
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
