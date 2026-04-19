'use client'

/**
 * /dashboard/[scan_id]
 *
 * Lightweight results page for scans started from the hero CTA.
 * Shows status info and links back to the full scan interface.
 *
 * Extend this page with the full ResultsTable / ProgressTracker as needed.
 */

import { useParams, useRouter } from 'next/navigation'
import { useEffect, useState } from 'react'
import Link from 'next/link'
import { Button } from '@/components/ui/button'
import { getScanProgress } from '@/lib/api'

interface ProgressData {
  status: string
  progress: number
  target: string
  live_found: number
  total_tested: number
}

export default function DashboardPage() {
  const { scan_id } = useParams<{ scan_id: string }>()
  const router = useRouter()
  const [data, setData] = useState<ProgressData | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!scan_id) return

    const poll = async () => {
      try {
        const progress = await getScanProgress(scan_id) as ProgressData
        setData(progress)
        if (progress.status === 'completed' || progress.status === 'failed') return
        setTimeout(poll, 2000)
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : 'Failed to fetch progress')
      }
    }

    poll()
  }, [scan_id])

  return (
    <main className="min-h-screen bg-background flex flex-col items-center justify-center px-6 py-20">
      <div className="w-full max-w-xl space-y-6">
        {/* Header */}
        <div className="space-y-1">
          <p className="text-xs font-mono uppercase tracking-widest text-muted-foreground">
            Scan ID
          </p>
          <h1 className="text-2xl font-bold font-mono text-foreground break-all">{scan_id}</h1>
        </div>

        {/* Status card */}
        {error ? (
          <div className="rounded-lg border border-destructive/40 bg-destructive/10 p-5 text-destructive text-sm">
            {error}
          </div>
        ) : data ? (
          <div className="rounded-lg border border-border bg-card p-6 space-y-4">
            <StatusRow label="Target" value={data.target} />
            <StatusRow label="Status" value={<StatusBadge status={data.status} />} />
            <StatusRow label="Progress" value={`${data.progress}%`} />
            <StatusRow label="Live hosts found" value={String(data.live_found)} />
            <StatusRow label="Total tested" value={String(data.total_tested)} />

            {/* Progress bar */}
            <div className="h-1.5 w-full rounded-full bg-secondary overflow-hidden">
              <div
                className="h-full rounded-full bg-primary transition-all duration-500"
                style={{ width: `${data.progress}%` }}
              />
            </div>
          </div>
        ) : (
          <div className="rounded-lg border border-border bg-card p-6 text-muted-foreground text-sm animate-pulse">
            Loading scan status…
          </div>
        )}

        {/* Actions */}
        <div className="flex gap-3 flex-wrap">
          <Button asChild variant="outline" size="sm">
            <Link href="/">← Open full scan interface</Link>
          </Button>
          <Button asChild variant="ghost" size="sm">
            <Link href="/landing">Back to home</Link>
          </Button>
        </div>
      </div>
    </main>
  )
}

// ─── Sub-components ───────────────────────────────────────────────────────────

function StatusRow({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between text-sm gap-4">
      <span className="text-muted-foreground shrink-0">{label}</span>
      <span className="font-medium text-foreground text-right truncate">{value}</span>
    </div>
  )
}

function StatusBadge({ status }: { status: string }) {
  const color =
    status === 'completed'
      ? 'text-primary'
      : status === 'failed'
      ? 'text-destructive'
      : 'text-accent'

  return <span className={`font-semibold capitalize ${color}`}>{status}</span>
}
