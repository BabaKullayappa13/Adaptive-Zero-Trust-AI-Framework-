/** @type {import('next').NextConfig} */
const frontendHost = process.env.VERCEL_URL || process.env.VERCEL_PROJECT_PRODUCTION_URL || ""

function sanitizeEnvValue(value) {
  let cleaned = (value || '').replace(/[\u0000-\u001f\u007f]/g, '').trim()
  if (
    cleaned.length >= 2 &&
    cleaned[0] === cleaned[cleaned.length - 1] &&
    (cleaned[0] === '"' || cleaned[0] === "'")
  ) {
    cleaned = cleaned.slice(1, -1).trim()
  }
  return cleaned
}

const configuredBackendUrls = [
  process.env.BACKEND_API_URL,
  process.env.BACKEND_API_URL_4,
  process.env.BACKEND_API_URL_3,
  process.env.BACKEND_API_URL_2_2,
  process.env.BACKEND_API_URL_2,
  process.env.NEXT_PUBLIC_API_URL,
].flatMap((value) =>
  sanitizeEnvValue(value)
    .split(',')
    .map((entry) => entry.trim().replace(/\/+$/, ''))
    .filter(Boolean)
)

function isUsableBackendUrl(value) {
  if (!value) return false
  try {
    const url = new URL(value)
    if (!['http:', 'https:'].includes(url.protocol)) return false
    if ((url.hostname === 'localhost' || url.hostname === '127.0.0.1') && process.env.VERCEL) return false
    if (url.hostname.includes('example.com') || (frontendHost && url.hostname === frontendHost)) return false
    return true
  } catch {
    return false
  }
}

const isProductionDeploy = process.env.NODE_ENV === 'production' || Boolean(process.env.VERCEL)
const resolvedBackendUrl = configuredBackendUrls.find(isUsableBackendUrl)
if (!resolvedBackendUrl && isProductionDeploy) {
  throw new Error('[next.config.mjs] FATAL: BACKEND_API_URL (or NEXT_PUBLIC_API_URL) must be configured in production. Hardcoded production fallbacks are disabled.')
}
const backendApiUrl = (resolvedBackendUrl || 'http://localhost:8000').replace(/\/$/, '')

const nextConfig = {
  reactStrictMode: true,
  experimental: {
    optimizePackageImports: ["lucide-react", "recharts"],
  },
  async headers() {
    return [
      {
        source: '/(.*)',
        headers: [
          { key: 'X-Content-Type-Options', value: 'nosniff' },
          { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
          { key: 'Strict-Transport-Security', value: 'max-age=63072000' },
          { key: 'Permissions-Policy', value: 'camera=(), microphone=(), geolocation=()' },
          { key: 'X-Frame-Options', value: 'SAMEORIGIN' },
          { key: 'Content-Security-Policy-Report-Only', value: "default-src 'self'; img-src 'self' data: https:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self' https:; font-src 'self' data: https:; frame-ancestors 'self'" },
        ],
      },
    ]
  },
  async rewrites() {
    if (!backendApiUrl) {
      return []
    }

    return {
      // Let local Next.js route handlers (such as /api/admin/login) resolve
      // before proxying the remaining API surface to FastAPI.
      afterFiles: [
        {
          // Keep the Neon Auth catch-all route local. Proxying it to the
          // FastAPI service caused login requests to hit localhost:8000.
          source: "/api/:path((?!neon-auth(?:/|$)).*)",
          destination: `${backendApiUrl}/api/:path*`,
        },
        {
          source: "/openapi.json",
          destination: `${backendApiUrl}/openapi.json`,
        },
      ],
    }
  },
}

export default nextConfig
