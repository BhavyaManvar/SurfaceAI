'use client'

/**
 * /design-preview
 * ──────────────────────────────────────────────────────────────────────────
 * Minimal route to confirm the 21st.dev hero-section-4 block renders.
 * Sanity marker is always visible — if the HeroSection fails, you'll still
 * see the green banner and the red fallback message.
 */

import { HeroSection } from '@/components/blocks/hero-section-4'
import React from 'react'

class HeroErrorBoundary extends React.Component<
  { children: React.ReactNode },
  { hasError: boolean; message: string }
> {
  constructor(props: { children: React.ReactNode }) {
    super(props)
    this.state = { hasError: false, message: '' }
  }
  static getDerivedStateFromError(err: Error) {
    return { hasError: true, message: err.message }
  }
  render() {
    if (this.state.hasError) {
      return (
        <div className="p-8 bg-red-950 border border-red-500 rounded-lg m-8 text-white">
          <p className="font-bold text-red-400 text-lg mb-2">⚠ HeroSection failed to render</p>
          <p className="font-mono text-sm text-red-300">{this.state.message}</p>
          <p className="mt-4 text-gray-300 text-sm">
            Check the browser console for more details.
          </p>
        </div>
      )
    }
    return this.props.children
  }
}

export default function DesignPreviewPage() {
  return (
    <div style={{ minHeight: '100vh', background: '#060814' }}>
      {/* ── Sanity marker — always visible ──────────────── */}
      <div
        style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          zIndex: 9999,
          background: '#00ff88',
          color: '#000',
          textAlign: 'center',
          padding: '6px 0',
          fontSize: '13px',
          fontWeight: 700,
          fontFamily: 'monospace',
          letterSpacing: '0.05em',
        }}
      >
        ✅ DESIGN PREVIEW WORKING — /design-preview route is active
      </div>

      {/* ── Hero block (with error boundary) ────────────── */}
      <div style={{ paddingTop: '28px' }}>
        <HeroErrorBoundary>
          <HeroSection
            title="SurfaceAI – Advanced Attack Surface Intelligence"
            subtitle="Discover subdomains, endpoints, vulnerabilities & misconfigurations in seconds."
            ctaLabel="Start Scan"
          />
        </HeroErrorBoundary>
      </div>
    </div>
  )
}
