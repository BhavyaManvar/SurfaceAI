'use client'

/**
 * ScanModeSelector — liquid-glass 3-column segmented control.
 * Uses plain buttons for selection so nested interactives work correctly.
 */

import React, { useState } from 'react'
import { GlassFilter } from '@/components/ui/liquid-radio'
import { Info, X } from 'lucide-react'
import { cn } from '@/lib/utils'
import { ScanMode } from '@/types'

// ─── Info data ──────────────────────────────────────────────────────────────

const MODE_INFO: Record<
  ScanMode,
  { icon: string; what: string; when: string; wordlist: string; time: string }
> = {
  all: {
    icon: '⚡',
    what: 'Runs subdomain enumeration first, then endpoint discovery on every live host.',
    when: 'Full attack surface coverage on a root domain.',
    wordlist: 'subdomains-top1million-20000 + endpoint wordlist (size-dependent)',
    time: 'Slowest — several minutes depending on live host count.',
  },
  subdomain: {
    icon: '🌐',
    what: 'Enumerates subdomains via wordlist brute-force + DNS resolution.',
    when: 'Map subdomains without probing endpoints.',
    wordlist: 'subdomains-top1million-20000.txt (20 k entries, fixed)',
    time: 'Medium — usually 1–3 minutes.',
  },
  endpoint: {
    icon: '🔍',
    what: 'Probes paths under a given base URL to discover files, dirs, and API routes.',
    when: 'You already have a target URL and want to enumerate its surface.',
    wordlist: 'common.txt / raft-medium-files / raft-medium-directories+common',
    time: 'Fast to medium — depends on wordlist size.',
  },
}

// ─── Info panel ─────────────────────────────────────────────────────────────

function InfoPanel({ mode, onClose }: { mode: ScanMode; onClose: () => void }) {
  const info = MODE_INFO[mode]
  const labels: Record<ScanMode, string> = {
    all: 'All Scan',
    subdomain: 'Subdomain Scan',
    endpoint: 'Endpoint Scan',
  }
  return (
    <div className="mt-3 w-full rounded-xl border border-border bg-card p-4 shadow-lg">
      <div className="flex items-center justify-between mb-3">
        <span className="flex items-center gap-2 text-sm font-semibold text-foreground">
          <span>{info.icon}</span>
          {labels[mode]}
        </span>
        <button
          onClick={onClose}
          className="rounded-md p-0.5 text-muted-foreground hover:text-foreground transition-colors"
          aria-label="Close"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
        {(
          [
            { icon: '📋', label: 'What', value: info.what },
            { icon: '🎯', label: 'When', value: info.when },
            { icon: '📁', label: 'Wordlist', value: info.wordlist },
            { icon: '⏱', label: 'Time', value: info.time },
          ] as const
        ).map(({ icon, label, value }) => (
          <div key={label} className="rounded-lg bg-muted/40 p-2.5 space-y-0.5">
            <p className="text-[10px] font-semibold uppercase tracking-wide text-muted-foreground">
              {icon} {label}
            </p>
            <p className="text-xs text-foreground leading-snug">{value}</p>
          </div>
        ))}
      </div>
    </div>
  )
}

// ─── Main ────────────────────────────────────────────────────────────────────

export default function ScanModeSelector({
  value,
  onChange,
  disabled = false,
}: {
  value: ScanMode
  onChange: (v: ScanMode) => void
  disabled?: boolean
}) {
  const [openInfo, setOpenInfo] = useState<ScanMode | null>(null)

  const toggleInfo = (m: ScanMode) =>
    setOpenInfo(prev => (prev === m ? null : m))

  return (
    <div className="w-full">
      {/* ── liquid toggle ─────────────────────────────── */}
      <div className="inline-flex w-full h-9 rounded-lg bg-input/50 p-0.5">
        <div
          data-state={value}
          className={cn(
            'group relative inline-grid w-full grid-cols-[1fr_1fr_1fr] items-center gap-0 text-sm font-medium',
            // sliding white indicator
            'after:absolute after:inset-y-0 after:w-1/3 after:rounded-md after:bg-background/80',
            'after:shadow-[0_0_6px_rgba(0,0,0,0.03),0_2px_6px_rgba(0,0,0,0.08),inset_3px_3px_0.5px_-3px_rgba(0,0,0,0.9),inset_-3px_-3px_0.5px_-3px_rgba(0,0,0,0.85),inset_1px_1px_1px_-0.5px_rgba(0,0,0,0.6),inset_-1px_-1px_1px_-0.5px_rgba(0,0,0,0.6),inset_0_0_6px_6px_rgba(0,0,0,0.12),inset_0_0_2px_2px_rgba(0,0,0,0.06),0_0_12px_rgba(255,255,255,0.15)]',
            'dark:after:shadow-[0_0_8px_rgba(0,0,0,0.03),0_2px_6px_rgba(0,0,0,0.08),inset_3px_3px_0.5px_-3.5px_rgba(255,255,255,0.09),inset_-3px_-3px_0.5px_-3.5px_rgba(255,255,255,0.85),inset_1px_1px_1px_-0.5px_rgba(255,255,255,0.6),inset_-1px_-1px_1px_-0.5px_rgba(255,255,255,0.6),inset_0_0_6px_6px_rgba(255,255,255,0.12),inset_0_0_2px_2px_rgba(255,255,255,0.06),0_0_12px_rgba(0,0,0,0.15)]',
            'after:transition-transform after:duration-300 after:[transition-timing-function:cubic-bezier(0.16,1,0.3,1)]',
            'data-[state=all]:after:translate-x-0',
            'data-[state=subdomain]:after:translate-x-full',
            'data-[state=endpoint]:after:translate-x-[200%]',
            disabled && 'opacity-50 pointer-events-none',
          )}
        >
          <div
            className="absolute top-0 left-0 isolate -z-10 h-full w-full overflow-hidden rounded-md"
            style={{ filter: 'url("#radio-glass")' }}
          />

          {/* All */}
          <div className={cn(
            'relative z-10 inline-flex h-full select-none items-center justify-center gap-1 whitespace-nowrap px-3 transition-colors',
            value === 'all' ? 'text-foreground' : 'text-muted-foreground/70',
          )}>
            <button
              type="button"
              disabled={disabled}
              onClick={() => onChange('all')}
              className="flex-1 flex items-center justify-center h-full focus:outline-none"
            >
              All
            </button>
            <button
              type="button"
              onClick={e => { e.stopPropagation(); toggleInfo('all') }}
              className={cn('rounded-full p-0.5 transition-colors flex-shrink-0', openInfo === 'all' ? 'text-foreground' : 'text-muted-foreground/40 hover:text-muted-foreground')}
              aria-label="Info: All Scan"
            >
              <Info className="w-3 h-3" />
            </button>
          </div>

          {/* Subdomain */}
          <div className={cn(
            'relative z-10 inline-flex h-full select-none items-center justify-center gap-1 whitespace-nowrap px-3 transition-colors',
            value === 'subdomain' ? 'text-foreground' : 'text-muted-foreground/70',
          )}>
            <button
              type="button"
              disabled={disabled}
              onClick={() => onChange('subdomain')}
              className="flex-1 flex items-center justify-center h-full focus:outline-none"
            >
              Subdomain
            </button>
            <button
              type="button"
              onClick={e => { e.stopPropagation(); toggleInfo('subdomain') }}
              className={cn('rounded-full p-0.5 transition-colors flex-shrink-0', openInfo === 'subdomain' ? 'text-foreground' : 'text-muted-foreground/40 hover:text-muted-foreground')}
              aria-label="Info: Subdomain Scan"
            >
              <Info className="w-3 h-3" />
            </button>
          </div>

          {/* Endpoint */}
          <div className={cn(
            'relative z-10 inline-flex h-full select-none items-center justify-center gap-1 whitespace-nowrap px-3 transition-colors',
            value === 'endpoint' ? 'text-foreground' : 'text-muted-foreground/70',
          )}>
            <button
              type="button"
              disabled={disabled}
              onClick={() => onChange('endpoint')}
              className="flex-1 flex items-center justify-center h-full focus:outline-none"
            >
              Endpoint
            </button>
            <button
              type="button"
              onClick={e => { e.stopPropagation(); toggleInfo('endpoint') }}
              className={cn('rounded-full p-0.5 transition-colors flex-shrink-0', openInfo === 'endpoint' ? 'text-foreground' : 'text-muted-foreground/40 hover:text-muted-foreground')}
              aria-label="Info: Endpoint Scan"
            >
              <Info className="w-3 h-3" />
            </button>
          </div>

          <GlassFilter />
        </div>
      </div>

      {/* info panel */}
      {openInfo && <InfoPanel mode={openInfo} onClose={() => setOpenInfo(null)} />}
    </div>
  )
}

