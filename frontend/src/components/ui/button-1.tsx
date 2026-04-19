'use client'

import * as React from 'react'
import { cn } from '@/lib/utils'

export interface Button1Props extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  size?: 'small' | 'default'
}

const Button1 = React.forwardRef<HTMLButtonElement, Button1Props>(
  ({ className, size = 'default', children, ...props }, ref) => {
    return (
      <button
        ref={ref}
        className={cn(
          'relative inline-flex items-center justify-center overflow-hidden rounded-full',
          'border border-white/10 bg-white/5 backdrop-blur-md',
          'text-white font-medium tracking-wide',
          'transition-all duration-300',
          'hover:bg-white/10 hover:border-white/20 hover:shadow-[0_0_20px_rgba(255,255,255,0.08)]',
          'active:scale-[0.97]',
          'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white/30',
          'disabled:pointer-events-none disabled:opacity-50',
          size === 'small' ? 'h-8 px-4 text-xs' : 'h-9 px-5 text-sm',
          className,
        )}
        {...props}
      >
        {children}
      </button>
    )
  },
)
Button1.displayName = 'Button1'

export { Button1 }
