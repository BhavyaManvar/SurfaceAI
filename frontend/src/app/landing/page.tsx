import SurfaceHero from '@/components/hero/SurfaceHero'

/**
 * /landing — marketing homepage powered by SurfaceHero + hero-section-4 block.
 *
 * The CTA posts to the backend and redirects to /dashboard/[scan_id].
 * The full scanning UI lives at / (page.tsx).
 */
export default function LandingPage() {
  return <SurfaceHero />
}
