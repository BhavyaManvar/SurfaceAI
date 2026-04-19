'use client'

import * as React from 'react'
import { cn } from '@/lib/utils'

export interface GlowButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  children?: React.ReactNode
}

const GlowButton = React.forwardRef<HTMLButtonElement, GlowButtonProps>(
  ({ className, children = 'Start Scan', ...props }, ref) => {
    return (
      <button
        ref={ref}
        className={cn(
          'group relative inline-flex items-center justify-center',
          'rounded-full px-8 py-3 text-base font-semibold',
          'bg-gradient-to-r from-cyan-500 via-cyan-400 to-emerald-400',
          'text-black',
          'shadow-[0_0_24px_rgba(0,255,200,0.35)]',
          'transition-all duration-300',
          'hover:shadow-[0_0_40px_rgba(0,255,200,0.55)] hover:scale-[1.03]',
          'active:scale-[0.98]',
          'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-cyan-400/50 focus-visible:ring-offset-2 focus-visible:ring-offset-black',
          className,
        )}
        {...props}
      >
        {/* Animated glow ring */}
        <span className="pointer-events-none absolute inset-0 rounded-full bg-gradient-to-r from-cyan-400 via-emerald-400 to-cyan-400 opacity-0 blur-xl transition-opacity duration-500 group-hover:opacity-40" />
        <span className="relative z-10">{children}</span>
      </button>
    )
  },
)
GlowButton.displayName = 'GlowButton'

export { GlowButton }

export function Component() {
  return (
    <GlowButton onClick={() => document.getElementById('scan')?.scrollIntoView({ behavior: 'smooth' })}>
      Start Scan
    </GlowButton>
  )
}
