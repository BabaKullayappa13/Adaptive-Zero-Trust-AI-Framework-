import dns from 'node:dns'
import fs from 'node:fs'
import https from 'node:https'
import path from 'node:path'
import { NextRequest, NextResponse } from 'next/server'
import { sanitizeEnvValue } from '../../../../lib/backend-url'

function readRootEnvValue(keys: string[]): string {
  for (const key of keys) {
    const val = sanitizeEnvValue(process.env[key])
    if (val) return val
  }
  const candidates = [
    path.resolve(process.cwd(), '.env.local'),
    path.resolve(process.cwd(), '.env'),
    path.resolve(process.cwd(), '..', '.env'),
  ]
  for (const filePath of candidates) {
    try {
      if (!fs.existsSync(filePath)) continue
      const content = fs.readFileSync(filePath, 'utf8')
      for (const line of content.split(/\r?\n/)) {
        const trimmed = line.trim()
        if (!trimmed || trimmed.startsWith('#')) continue
        const eqIdx = trimmed.indexOf('=')
        if (eqIdx <= 0) continue
        const k = trimmed.slice(0, eqIdx).trim()
        if (!keys.includes(k)) continue
        const raw = sanitizeEnvValue(trimmed.slice(eqIdx + 1))
        if (raw) return raw
      }
    } catch {
      continue
    }
  }
  return ''
}

function validateNeonAuthUrl(raw: string): string {
  const cleaned = sanitizeEnvValue(raw).replace(/\/+$/, '')
  if (!cleaned) return ''
  try {
    const parsed = new URL(cleaned)
    if (!['http:', 'https:'].includes(parsed.protocol) || !parsed.hostname) return ''
    return cleaned
  } catch {
    return ''
  }
}

function getNeonAuthBaseUrl(): string {
  for (const key of [
    'NEON_AUTH_BASE_URL',
    'NEON_AUTH_URL',
    'NEXT_PUBLIC_NEON_AUTH_URL',
    'VITE_NEON_AUTH_URL',
  ]) {
    const validUrl = validateNeonAuthUrl(readRootEnvValue([key]))
    if (validUrl) return validUrl
  }
  return ''
}

const DOH_CACHE = new Map<string, { ip: string; expiresAt: number }>()

async function resolveWithDohFallback(hostname: string): Promise<string> {
  const now = Date.now()
  const cached = DOH_CACHE.get(hostname)
  if (cached && cached.expiresAt > now) {
    return cached.ip
  }

  try {
    const native = await dns.promises.lookup(hostname, { family: 4 })
    if (native?.address) {
      DOH_CACHE.set(hostname, { ip: native.address, expiresAt: now + 120_000 })
      return native.address
    }
  } catch {
    // Fall back to RFC 8484 DNS-over-HTTPS when local DNS refuses *.neon.tech queries
  }

  const providers = [
    `https://1.1.1.1/dns-query?name=${encodeURIComponent(hostname)}&type=A`,
    `https://8.8.8.8/resolve?name=${encodeURIComponent(hostname)}&type=A`,
    `https://dns.google/resolve?name=${encodeURIComponent(hostname)}&type=A`,
  ]
  for (const url of providers) {
    try {
      const resp = await fetch(url, {
        headers: { accept: 'application/dns-json' },
        cache: 'no-store',
        signal: AbortSignal.timeout(5000),
      })
      if (!resp.ok) continue
      const data = (await resp.json()) as { Status?: number; Answer?: Array<{ type?: number; data?: string; TTL?: number }> }
      if (data?.Status !== 0) continue
      const record = data.Answer?.find((ans) => ans.type === 1 && ans.data)
      if (record?.data) {
        const ttlMs = Math.max(60, Math.min(record.TTL ?? 120, 300)) * 1000
        DOH_CACHE.set(hostname, { ip: record.data, expiresAt: Date.now() + ttlMs })
        return record.data
      }
    } catch {
      continue
    }
  }

  throw new Error(`DNS resolution failed for Neon Auth host (${hostname})`)
}

async function resilientFetchUpstream(
  targetUrl: string,
  method: string,
  headers: Record<string, string>,
  bodyBuffer?: Buffer
): Promise<{ status: number; statusText: string; headers: Record<string, string | string[] | undefined>; body: Buffer }> {
  const url = new URL(targetUrl)
  const resolvedIp = await resolveWithDohFallback(url.hostname)

  return new Promise((resolve, reject) => {
    const req = https.request(
      {
        protocol: url.protocol,
        hostname: url.hostname,
        port: url.port ? Number(url.port) : 443,
        path: `${url.pathname}${url.search}`,
        method,
        headers,
        servername: url.hostname,
        timeout: 12000,
        lookup: (_host, options, callback) => {
          const cb = typeof options === 'function' ? options : callback
          const opts = typeof options === 'object' && options !== null ? options : {}
          if ((opts as { all?: boolean }).all) {
            ;(cb as (err: NodeJS.ErrnoException | null, addresses: dns.LookupAddress[]) => void)(null, [
              { address: resolvedIp, family: 4 },
            ])
          } else {
            ;(cb as (err: NodeJS.ErrnoException | null, address: string, family: number) => void)(null, resolvedIp, 4)
          }
        },
      },
      (res) => {
        const chunks: Buffer[] = []
        res.on('data', (chunk: Buffer) => chunks.push(chunk))
        res.on('end', () => {
          resolve({
            status: res.statusCode ?? 502,
            statusText: res.statusMessage ?? '',
            headers: res.headers,
            body: Buffer.concat(chunks),
          })
        })
      }
    )

    req.on('timeout', () => {
      req.destroy(new Error('Neon Auth upstream request timed out'))
    })
    req.on('error', reject)

    if (bodyBuffer && bodyBuffer.length > 0) {
      req.write(bodyBuffer)
    }
    req.end()
  })
}

async function proxy(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const neonAuthBaseUrl = getNeonAuthBaseUrl()
  if (!neonAuthBaseUrl) {
    return NextResponse.json(
      {
        error: 'Authentication service is not configured correctly on the server.',
        detail:
          'Neon Auth URL is missing or malformed. Check NEON_AUTH_BASE_URL, NEON_AUTH_URL or NEXT_PUBLIC_NEON_AUTH_URL for line breaks or invalid characters.',
      },
      { status: 503 }
    )
  }

  const { path } = await context.params
  const target = `${neonAuthBaseUrl}/${path.join('/')}${request.nextUrl.search}`
  const forwardHeaders: Record<string, string> = {}
  request.headers.forEach((value, key) => {
    const lower = key.toLowerCase()
    if (
      lower === 'host' ||
      lower === 'content-length' ||
      lower === 'connection' ||
      lower === 'accept-encoding' ||
      lower === 'forwarded' ||
      lower.startsWith('x-forwarded-')
    ) {
      return
    }
    forwardHeaders[lower] = value
  })
  forwardHeaders['host'] = new URL(target).host
  forwardHeaders['accept'] = 'application/json'

  const bodyBuffer =
    request.method === 'GET' || request.method === 'HEAD'
      ? undefined
      : Buffer.from(await request.arrayBuffer())

  try {
    const upstream = await resilientFetchUpstream(target, request.method, forwardHeaders, bodyBuffer)
    const responseHeaders = new Headers()
    Object.entries(upstream.headers).forEach(([key, val]) => {
      const lower = key.toLowerCase()
      if (lower === 'content-length' || lower === 'transfer-encoding' || lower === 'connection' || !val) return
      if (Array.isArray(val)) {
        val.forEach((item) => responseHeaders.append(key, item))
      } else {
        responseHeaders.set(key, val)
      }
    })
    responseHeaders.set('cache-control', 'no-store')

    return new NextResponse(new Uint8Array(upstream.body), {
      status: upstream.status,
      statusText: upstream.statusText,
      headers: responseHeaders,
    })
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error)
    console.error('[v0] Neon Auth proxy failed:', message)
    return NextResponse.json(
      { error: 'Authentication service is temporarily unavailable', detail: message },
      { status: 503 }
    )
  }
}

export const GET = proxy
export const POST = proxy
export const PUT = proxy
export const PATCH = proxy
export const DELETE = proxy
export const OPTIONS = proxy
