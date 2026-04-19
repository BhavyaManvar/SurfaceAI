// API Client for SurfaceAI Backend

import { ScanMode, ScanSize } from "@/types"

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api'

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message)
    this.name = 'ApiError'
  }
}

async function fetchAPI<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const controller = new AbortController()
  const timeoutId = setTimeout(() => controller.abort(), 15000)

  try {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...options,
      signal: controller.signal,
      headers: {
        'Content-Type': 'application/json',
        ...options?.headers,
      },
    })

    clearTimeout(timeoutId)

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Unknown error' }))
      throw new ApiError(response.status, error.detail || 'Request failed')
    }

    return response.json()
  } catch (err: any) {
    clearTimeout(timeoutId)
    if (err.name === 'AbortError') {
      throw new ApiError(0, 'Request timed out — is the backend running on port 8000?')
    }
    if (err instanceof ApiError) throw err
    throw new ApiError(0, 'Cannot reach backend — make sure it is running on port 8000')
  }
}

export interface StartScanOptions {
  mode: ScanMode
  target?: string
  size?: ScanSize
  endpointUrl?: string
  consistencyMode?: boolean
}

/** Start a new scan with the given configuration. */
export async function startScan(options: StartScanOptions) {
  const body: Record<string, unknown> = {
    mode: options.mode,
    consistency_mode: options.consistencyMode ?? true,
  }

  if (options.mode === 'all' || options.mode === 'subdomain') {
    body.target = options.target
    body.size = options.size ?? 'small'
  }

  if (options.mode === 'endpoint') {
    body.endpoint_url = options.endpointUrl
    body.size = options.size ?? 'small'
  }

  return fetchAPI('/scan/start', {
    method: 'POST',
    body: JSON.stringify(body),
  })
}

/** Get current progress of a scan. */
export async function getScanProgress(scanId: string) {
  return fetchAPI(`/scan/progress/${scanId}`)
}

// ─── Hero Scan ───────────────────────────────────────────────────────────────

export interface HeroScanResponse {
  scan_id: string
  status: string
}

/**
 * Kick off a quick "all" mode scan from the hero domain input.
 * POSTs to /scan/start with mode=all and the entered domain as the target.
 */
export async function startHeroScan(domain: string): Promise<HeroScanResponse> {
  // Normalize: strip protocol if user typed one
  const target = domain.replace(/^https?:\/\//i, '').replace(/\/$/, '')

  return fetchAPI<HeroScanResponse>('/scan/start', {
    method: 'POST',
    body: JSON.stringify({
      mode: 'all',
      target,
      size: 'small',
      consistency_mode: true,
    }),
  })
}

/** Get final results of a completed scan. */
export async function getScanResults(scanId: string) {
  return fetchAPI(`/scan/results/${scanId}`)
}

/** Cancel a running scan. */
export async function cancelScan(scanId: string) {
  return fetchAPI(`/scan/${scanId}/cancel`, { method: 'POST' })
}

/** Delete scan tracking data. */
export async function deleteScan(scanId: string) {
  return fetchAPI(`/scan/${scanId}`, { method: 'DELETE' })
}

/** Get SSE stream URL for a scan. */
export function getScanStreamUrl(scanId: string): string {
  return `${API_BASE_URL}/scan/stream/${scanId}`
}
