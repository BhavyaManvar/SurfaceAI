'use client'

import React from 'react'
import { GlassFilter } from '@/components/ui/liquid-radio'
import { cn } from '@/lib/utils'
import { ScanSize } from '@/types'

const SIZE_OPTS: { value: ScanSize; label: string }[] = [
  { value: 'small', label: 'Small' },
  { value: 'medium', label: 'Medium' },
  { value: 'large', label: 'Large' },
]

export default function ScanSizeSelector({
  value,
  onChange,
  disabled = false,
}: {
  value: ScanSize
  onChange: (v: ScanSize) => void
  disabled?: boolean
}) {
  return (
    <div className="inline-flex w-full h-9 rounded-lg bg-input/50 p-0.5">
      <div
        data-state={value}
        className={cn(
          'group relative inline-grid w-full grid-cols-[1fr_1fr_1fr] items-center gap-0 text-sm font-medium',
          'after:absolute after:inset-y-0 after:w-1/3 after:rounded-md after:bg-background/80',
          'after:shadow-[0_0_6px_rgba(0,0,0,0.03),0_2px_6px_rgba(0,0,0,0.08),inset_3px_3px_0.5px_-3px_rgba(0,0,0,0.9),inset_-3px_-3px_0.5px_-3px_rgba(0,0,0,0.85),inset_1px_1px_1px_-0.5px_rgba(0,0,0,0.6),inset_-1px_-1px_1px_-0.5px_rgba(0,0,0,0.6),inset_0_0_6px_6px_rgba(0,0,0,0.12),inset_0_0_2px_2px_rgba(0,0,0,0.06),0_0_12px_rgba(255,255,255,0.15)]',
          'dark:after:shadow-[0_0_8px_rgba(0,0,0,0.03),0_2px_6px_rgba(0,0,0,0.08),inset_3px_3px_0.5px_-3.5px_rgba(255,255,255,0.09),inset_-3px_-3px_0.5px_-3.5px_rgba(255,255,255,0.85),inset_1px_1px_1px_-0.5px_rgba(255,255,255,0.6),inset_-1px_-1px_1px_-0.5px_rgba(255,255,255,0.6),inset_0_0_6px_6px_rgba(255,255,255,0.12),inset_0_0_2px_2px_rgba(255,255,255,0.06),0_0_12px_rgba(0,0,0,0.15)]',
          'after:transition-transform after:duration-300 after:[transition-timing-function:cubic-bezier(0.16,1,0.3,1)]',
          'data-[state=small]:after:translate-x-0',
          'data-[state=medium]:after:translate-x-full',
          'data-[state=large]:after:translate-x-[200%]',
          disabled && 'opacity-50 pointer-events-none',
        )}
      >
        <div
          className="absolute top-0 left-0 isolate -z-10 h-full w-full overflow-hidden rounded-md"
          style={{ filter: 'url("#radio-glass")' }}
        />

        {SIZE_OPTS.map(opt => (
          <button
            key={opt.value}
            type="button"
            disabled={disabled}
            onClick={() => onChange(opt.value)}
            className={cn(
              'relative z-10 inline-flex h-full w-full cursor-pointer select-none items-center justify-center whitespace-nowrap px-4 transition-colors focus:outline-none',
              value === opt.value ? 'text-foreground' : 'text-muted-foreground/70',
            )}
          >
            {opt.label}
          </button>
        ))}

        <GlassFilter />
      </div>
    </div>
  )
}
