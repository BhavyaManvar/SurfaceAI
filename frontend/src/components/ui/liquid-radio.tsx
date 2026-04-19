/**
 * GlassFilter — inline SVG filter that gives the liquid/glass morph effect
 * to the RadioGroup sliding indicator.
 *
 * Usage: render <GlassFilter /> anywhere inside the RadioGroup (it's hidden).
 */
export function GlassFilter() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
      className="pointer-events-none absolute size-0"
    >
      <defs>
        <filter id="radio-glass">
          <feGaussianBlur in="SourceGraphic" stdDeviation="4" result="blur" />
          <feColorMatrix
            in="blur"
            mode="matrix"
            values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 18 -7"
            result="glass"
          />
          <feBlend in="SourceGraphic" in2="glass" />
        </filter>
      </defs>
    </svg>
  )
}
