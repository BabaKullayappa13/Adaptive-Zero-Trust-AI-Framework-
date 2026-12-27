const LOCAL_HOSTNAMES = new Set(['localhost', '127.0.0.1', '0.0.0.0'])

export function sanitizeEnvValue(value: string | undefined | null): string {
  if (!value) return ''
  let cleaned = value.replace(/[\u0000-\u001f\u007f]/g, '').trim()
  if (
    cleaned.length >= 2 &&
    cleaned[0] === cleaned[cleaned.length - 1] &&
    (cleaned[0] === '"' || cleaned[0] === "'")
  ) {
    cleaned = cleaned.slice(1, -1).trim()
  }
  return cleaned
}

export function splitUrlList(value: string | undefined | null): string[] {
  const cleaned = sanitizeEnvValue(value)
  if (!cleaned) return []
  return cleaned
    .split(',')
    .map((entry) => entry.trim().replace(/\/+$/, ''))
    .filter(Boolean)
}

function isLocalHostname(hostname: string): boolean {
  return LOCAL_HOSTNAMES.has(hostname) || hostname.endsWith('.localhost')
}

function isHttpUrl(value: string): URL | null {
  try {
    const url = new URL(value)
    return url.protocol === 'http:' || url.protocol === 'https:' ? url : null
  } catch {
    return null
  }
}

export function firstUsableBackendUrl(...values: Array<string | undefined | null>): string | null {
  for (const candidate of values.flatMap(splitUrlList)) {
    const url = isHttpUrl(candidate)
    if (!url) continue
    if (isLocalHostname(url.hostname) && process.env.VERCEL) continue
    if (url.hostname.includes('example.com')) continue
    return candidate
  }
  return null
}

export function getServerBackendUrl(env: Record<string, string | undefined> = process.env): string | null {
  return firstUsableBackendUrl(
    env.BACKEND_API_URL,
    env.BACKEND_API_URL_4,
    env.BACKEND_API_URL_3,
    env.BACKEND_API_URL_2_2,
    env.BACKEND_API_URL_2,
    env.NEXT_PUBLIC_API_URL
  )
}

export function resolvePublicApiBaseUrl(value: string | undefined | null): string {
  const candidates = splitUrlList(value)
  const runningLocally =
    typeof window === 'undefined'
      ? process.env.NODE_ENV !== 'production'
      : window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'

  for (const candidate of candidates) {
    const url = isHttpUrl(candidate)
    if (!url) continue
    if (isLocalHostname(url.hostname) && !runningLocally) continue
    return candidate
  }
  return candidates[0] || ''
}
