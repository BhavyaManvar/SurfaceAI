// Domain validation utilities

export function validateDomain(domain: string): { valid: boolean; error?: string } {
  // Remove whitespace
  const trimmed = domain.trim()

  // Check if empty
  if (!trimmed) {
    return { valid: false, error: 'Domain cannot be empty' }
  }

  // Check length
  if (trimmed.length < 3 || trimmed.length > 253) {
    return { valid: false, error: 'Domain must be between 3 and 253 characters' }
  }

  // Remove protocol if present
  let cleanDomain = trimmed.toLowerCase()
  cleanDomain = cleanDomain.replace(/^https?:\/\//, '')
  cleanDomain = cleanDomain.split('/')[0]
  cleanDomain = cleanDomain.split(':')[0]

  // Check for blocked domains
  const blockedPatterns = [
    /localhost/i,
    /127\.0\.0\.1/,
    /0\.0\.0\.0/,
    /10\.\d+\.\d+\.\d+/,
    /172\.(1[6-9]|2[0-9]|3[0-1])\.\d+\.\d+/,
    /192\.168\.\d+\.\d+/,
    /169\.254\.\d+\.\d+/,
  ]

  for (const pattern of blockedPatterns) {
    if (pattern.test(cleanDomain)) {
      return { valid: false, error: 'Cannot scan localhost or private IP addresses' }
    }
  }

  // Basic domain format validation
  const domainPattern = /^([a-z0-9]+(-[a-z0-9]+)*\.)+[a-z]{2,}$/
  if (!domainPattern.test(cleanDomain)) {
    return { valid: false, error: 'Invalid domain format' }
  }

  return { valid: true }
}

export function sanitizeDomain(domain: string): string {
  let clean = domain.toLowerCase().trim()
  clean = clean.replace(/^https?:\/\//, '')
  clean = clean.split('/')[0]
  clean = clean.split(':')[0]
  return clean
}

// ── URL validation for endpoint mode ──────────────────────────────────────────

export function validateEndpointUrl(url: string): { valid: boolean; error?: string } {
  const trimmed = url.trim()

  if (!trimmed) {
    return { valid: false, error: 'Endpoint URL cannot be empty' }
  }

  // Accept with or without protocol
  const withScheme = /^https?:\/\//i.test(trimmed) ? trimmed : `https://${trimmed}`

  let parsed: URL
  try {
    parsed = new URL(withScheme)
  } catch {
    return { valid: false, error: 'Invalid URL format' }
  }

  const blockedPatterns = [
    /^localhost$/i,
    /^127\.0\.0\.1$/,
    /^0\.0\.0\.0$/,
    /^10\.\d+\.\d+\.\d+$/,
    /^172\.(1[6-9]|2[0-9]|3[0-1])\.\d+\.\d+$/,
    /^192\.168\.\d+\.\d+$/,
    /^169\.254\.\d+\.\d+$/,
    /^::1$/,
  ]

  const host = parsed.hostname.toLowerCase()
  for (const pattern of blockedPatterns) {
    if (pattern.test(host)) {
      return { valid: false, error: 'Cannot scan localhost or private IP addresses' }
    }
  }

  return { valid: true }
}

export function normalizeEndpointUrl(url: string): string {
  const trimmed = url.trim()
  if (!/^https?:\/\//i.test(trimmed)) {
    return `https://${trimmed}`
  }
  return trimmed
}
