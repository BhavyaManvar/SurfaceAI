'use client'
import React from 'react'
import Link from 'next/link'
import { Button } from '@/components/ui/button'
import { Button1 } from '@/components/ui/button-1'
import { GlowButton } from '@/components/ui/glow-button'
import { cn } from '@/lib/utils'
import { Menu, X } from 'lucide-react'

// ─── Types ───────────────────────────────────────────────────────────────────

export interface HeroSectionProps {
  /** Override the main headline */
  title?: string
  /** Override the subtitle paragraph */
  subtitle?: string
}

// ─── Nav ─────────────────────────────────────────────────────────────────────

const menuItems = [
  { name: '', href: '#features' },
  { name: '', href: '#scan' },
  { name: '', href: '#pricing' },
  { name: '', href: '#about' },
]

const HeroHeader = () => {
  const [menuState, setMenuState] = React.useState(false)
  return (
    <header>
      <nav
        data-state={menuState ? 'active' : undefined}
        className="group bg-background/50 fixed z-20 w-full border-b backdrop-blur-3xl"
      >
        <div className="mx-auto max-w-6xl px-6 transition-all duration-300">
          <div className="relative flex flex-wrap items-center justify-between gap-6 py-3 lg:gap-0 lg:py-4">
            <div className="flex w-full items-center justify-between gap-12 lg:w-auto">
              <Link href="/" aria-label="home" className="flex items-center space-x-2">
                <SurfaceLogo />
              </Link>

              <button
                onClick={() => setMenuState(!menuState)}
                aria-label={menuState ? 'Close Menu' : 'Open Menu'}
                className="relative z-20 -m-2.5 -mr-4 block cursor-pointer p-2.5 lg:hidden"
              >
                <Menu className="group-data-[state=active]:rotate-180 group-data-[state=active]:scale-0 group-data-[state=active]:opacity-0 m-auto size-6 duration-200" />
                <X className="group-data-[state=active]:rotate-0 group-data-[state=active]:scale-100 group-data-[state=active]:opacity-100 absolute inset-0 m-auto size-6 -rotate-180 scale-0 opacity-0 duration-200" />
              </button>

              <div className="hidden lg:block">
                <ul className="flex gap-8 text-sm">
                  {menuItems.map((item, i) => (
                    <li key={i}>
                      <Link
                        href={item.href}
                        className="text-muted-foreground hover:text-accent-foreground block duration-150"
                      >
                        <span>{item.name}</span>
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            <div className="bg-background group-data-[state=active]:block lg:group-data-[state=active]:flex mb-6 hidden w-full flex-wrap items-center justify-end space-y-8 rounded-3xl border p-6 shadow-2xl shadow-zinc-300/20 md:flex-nowrap lg:m-0 lg:flex lg:w-fit lg:gap-6 lg:space-y-0 lg:border-transparent lg:bg-transparent lg:p-0 lg:shadow-none dark:shadow-none dark:lg:bg-transparent">
              <div className="lg:hidden">
                <ul className="space-y-6 text-base">
                  {menuItems.map((item, i) => (
                    <li key={i}>
                      <Link
                        href={item.href}
                        className="text-muted-foreground hover:text-accent-foreground block duration-150"
                      >
                        <span>{item.name}</span>
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
              <div className="flex w-full flex-col space-y-3 sm:flex-row sm:gap-3 sm:space-y-0 md:w-fit">
                <Button asChild size="sm">
                  <Link href="https://github.com/BhavyaManvar" target="_blank" rel="noopener">
                    <span>GitHub</span>
                  </Link>
                </Button>
              </div>
            </div>
          </div>
        </div>
      </nav>
    </header>
  )
}

// ─── Logo ─────────────────────────────────────────────────────────────────────

const SurfaceLogo = ({ className }: { className?: string }) => (
  <span className={cn('font-bold text-lg tracking-tight text-primary', className)}>
    Surface<span className="text-foreground">AI</span>
  </span>
)

// ─── Main export ─────────────────────────────────────────────────────────────

export function HeroSection({
  title = 'SurfaceAI – Advanced Attack Surface Intelligence',
  subtitle = 'Discover subdomains, endpoints, vulnerabilities & misconfigurations in seconds.',
}: HeroSectionProps) {
  return (
    <>
      <HeroHeader />
      <main className="overflow-x-hidden">
        {/* ── Hero ─────────────────────────────── */}
        <section className="relative min-h-screen flex items-center">
          {/* Full-screen background image */}
          <img
            className="pointer-events-none absolute inset-0 h-full w-full object-cover"
            src="/1.png"
            alt=""
            aria-hidden="true"
          />
          {/* Overlay */}
          <div className="absolute inset-0 bg-black/55" />

          <div className="relative z-10 w-full pb-24 pt-12 md:pb-32 lg:pb-56 lg:pt-44">
            <div className="relative mx-auto flex max-w-6xl flex-col px-6 lg:block">
              <div className="mx-auto max-w-lg text-center lg:ml-0 lg:w-1/2 lg:text-left">
                <h1 className="mt-8 max-w-2xl text-balance text-5xl font-medium text-white md:text-6xl lg:mt-16 xl:text-7xl">
                  {title}
                </h1>
                <p className="mt-8 max-w-2xl text-pretty text-lg text-white/70">
                  {subtitle}
                </p>

                {/* Glow CTA — scrolls to scan section */}
                <div className="mt-12 flex lg:justify-start justify-center">
                  <GlowButton
                    onClick={() => document.getElementById('scan')?.scrollIntoView({ behavior: 'smooth' })}
                  >
                    Start Scan
                  </GlowButton>
                </div>
              </div>
            </div>
          </div>
        </section>
      </main>
    </>
  )
}
