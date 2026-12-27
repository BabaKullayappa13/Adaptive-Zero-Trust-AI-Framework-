import { cookies } from 'next/headers'
import { NextResponse } from 'next/server'
import { firstUsableBackendUrl } from '../../../../lib/backend-url'

export async function POST(request: Request) {
  const origin = request.headers.get('origin')
  const host = request.headers.get('host')
  if (origin && host) {
    try {
      if (new URL(origin).host !== host) {
        return NextResponse.json({ detail: 'Cross-origin logout rejected.' }, { status: 403 })
      }
    } catch {
      return NextResponse.json({ detail: 'Invalid request origin.' }, { status: 403 })
    }
  }

  const cookieStore = await cookies()
  const adminJwt = cookieStore.get('admin_jwt')?.value
  const backendUrl =
    firstUsableBackendUrl(process.env.BACKEND_API_URL, process.env.NEXT_PUBLIC_API_URL) ||
    (process.env.NODE_ENV !== 'production' ? 'http://localhost:8000' : '')

  if (adminJwt && backendUrl) {
    try {
      await fetch(`${backendUrl}/api/admin/logout`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${adminJwt}`,
          Accept: 'application/json',
        },
        cache: 'no-store',
      })
    } catch {
      // Proceed to expire cookies even if backend is unreachable
    }
  }

  const forwardedProto = request.headers.get('x-forwarded-proto') || ''
  const isHttps = forwardedProto.split(',')[0].trim() === 'https' || request.url.startsWith('https://')
  const useSecureCookie = process.env.NODE_ENV === 'production' && isHttps
  const response = NextResponse.json({ ok: true }, { headers: { 'Cache-Control': 'no-store' } })
  response.cookies.set('admin_session', '', { httpOnly: true, secure: useSecureCookie, sameSite: 'lax', path: '/', maxAge: 0 })
  response.cookies.set('admin_jwt', '', { httpOnly: true, secure: useSecureCookie, sameSite: 'lax', path: '/', maxAge: 0 })
  response.cookies.set('admin_token', '', { httpOnly: false, secure: useSecureCookie, sameSite: 'lax', path: '/', maxAge: 0 })
  return response
}
