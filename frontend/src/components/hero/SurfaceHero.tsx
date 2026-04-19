'use client'

/**
 * SurfaceHero — thin wrapper around HeroSection.
 * The "Start Scan" glow button lives inside HeroSection itself now.
 */

import React from 'react'
import { HeroSection } from '@/components/blocks/hero-section-4'

export default function SurfaceHero() {
  return (
    <HeroSection
      title="SurfaceAI – Advanced Attack Surface Intelligence"
      subtitle="Discover subdomains, endpoints, vulnerabilities & misconfigurations in seconds."
    />
  )
}
