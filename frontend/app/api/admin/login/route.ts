import { createHmac, timingSafeEqual } from 'node:crypto'
import { NextResponse } from 'next/server'

const SESSION_TTL_SECONDS = 60 * 60 * 8

function getSessionSecret(): string | null {
  const envSecret =
    process.env.ADMIN_SESSION_SECRET ||
    process.env.ADMIN_ACCESS_KEY ||
    process.env.SECRET_KEY_3 ||
    process.env.ADMIN_ACCESS_KEY_4
  if (envSecret) return envSecret
  if (process.env.NODE_ENV !== 'production') {
    return 'adaptive-zero-trust-admin-session-secret-2026'
  }
  return null
}

function getBackendUrl(): string | null {
  const raw =
    process.env.BACKEND_API_URL ||
    process.env.NEXT_PUBLIC_API_URL ||
    (process.env.NODE_ENV !== 'production' ? 'http://localhost:8000' : '')
  if (!raw) return null
  try {
    const parsed = new URL(raw)
    if (!['http:', 'https:'].includes(parsed.protocol)) return null
    return raw.replace(/\/$/, '')
  } catch {
    return null
  }
}

function isSameOriginRequest(request: Request): boolean {
  const origin = request.headers.get('origin')
  const host = request.headers.get('host')
  if (!origin || !host) return true
  try {
    return new URL(origin).host === host
  } catch {
    return false
  }
}

function signature(value: string) {
  const secret = getSessionSecret()
  return secret ? createHmac('sha256', secret).update(value).digest('hex') : null
}

export async function POST(request: Request) {
  if (!isSameOriginRequest(request)) {
    return NextResponse.json({ detail: 'Cross-origin admin login rejected.' }, { status: 403 })
  }

  const body = await request.json().catch(() => null)
  const providedKey = typeof body?.key === 'string' ? body.key.trim() : ''
  if (!providedKey) {
    return NextResponse.json({ detail: 'Secure access key is required' }, { status: 400 })
  }

  const backendUrl = getBackendUrl()
  if (!backendUrl) {
    return NextResponse.json(
      { detail: 'Backend API URL is not configured on the server.' },
      { status: 503 }
    )
  }

  let authenticated = false
  let adminToken: string | null = null
  let backendErrorDetail = ''

  // 1. Authoritative Backend Authentication via FastAPI (try direct URL + IPv4 fallback if localhost stalls)
  try {
    const candidateUrls = [backendUrl]
    if (backendUrl.includes('://localhost')) {
      candidateUrls.push(backendUrl.replace('://localhost', '://127.0.0.1'))
    }
    let backendResp: Response | null = null
    let lastFetchErr: unknown = null
    for (const targetBase of candidateUrls) {
      try {
        backendResp = await fetch(`${targetBase}/api/admin/login`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
          body: JSON.stringify({ key: providedKey }),
          cache: 'no-store',
          signal: AbortSignal.timeout(20000),
        })
        break
      } catch (err) {
        lastFetchErr = err
      }
    }
    if (!backendResp) {
      throw lastFetchErr || new Error('Backend admin endpoint unreachable')
    }

    if (backendResp.ok) {
      const data = await backendResp.json().catch(() => null)
      if (data?.authenticated && data?.access_token) {
        authenticated = true
        adminToken = data.access_token
      }
    } else {
      const errData = await backendResp.json().catch(() => null)
      backendErrorDetail = errData?.detail || 'Invalid admin key'
      if (backendResp.status === 429 || backendResp.status === 503) {
        return NextResponse.json({ detail: backendErrorDetail }, { status: backendResp.status })
      }
    }
  } catch (backendErr) {
    if (process.env.NODE_ENV === 'production') {
      return NextResponse.json(
        { detail: 'Authoritative admin authentication service is unreachable.' },
        { status: 503 }
      )
    }
    console.warn('[Admin Login] Backend unreachable in development, attempting local key verification:', backendErr)
    const configuredKey = (process.env.ADMIN_ACCESS_KEY || process.env.ADMIN_ACCESS_KEY_4)?.trim()
    if (configuredKey) {
      const expected = Buffer.from(configuredKey)
      const received = Buffer.from(providedKey)
      if (expected.length === received.length && timingSafeEqual(expected, received)) {
        authenticated = true
      }
    }
  }

  if (!authenticated) {
    return NextResponse.json(
      { detail: backendErrorDetail || 'Invalid admin key' },
      { status: 401 }
    )
  }

  const issuedAt = Math.floor(Date.now() / 1000).toString()
  const sig = signature(issuedAt)
  if (!sig) {
    return NextResponse.json({ detail: 'Admin session secret is not configured.' }, { status: 503 })
  }
  const value = `${issuedAt}.${sig}`
  const forwardedProto = request.headers.get('x-forwarded-proto') || ''
  const isHttps = forwardedProto.split(',')[0].trim() === 'https' || request.url.startsWith('https://')
  const useSecureCookie = process.env.NODE_ENV === 'production' && isHttps

  // Never expose raw admin JWT to browser JavaScript or response JSON
  const response = NextResponse.json(
    { ok: true, authenticated: true, role: 'admin' },
    { headers: { 'Cache-Control': 'no-store' } }
  )

  response.cookies.set('admin_session', value, {
    httpOnly: true,
    secure: useSecureCookie,
    sameSite: 'lax',
    path: '/',
    maxAge: SESSION_TTL_SECONDS,
  })

  if (adminToken) {
    response.cookies.set('admin_jwt', adminToken, {
      httpOnly: true,
      secure: useSecureCookie,
      sameSite: 'lax',
      path: '/',
      maxAge: SESSION_TTL_SECONDS,
    })
  }

  // Clear any legacy non-HttpOnly admin_token cookie
  response.cookies.set('admin_token', '', {
    httpOnly: false,
    secure: useSecureCookie,
    sameSite: 'lax',
    path: '/',
    maxAge: 0,
  })

  return response
}
