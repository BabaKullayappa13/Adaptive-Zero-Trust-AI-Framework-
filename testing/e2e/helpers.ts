import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import type { Page } from '@playwright/test'

const ROOT = path.resolve(__dirname, '..', '..')
const PYTHON_EXE = path.join(ROOT, 'backend', '.venv', 'Scripts', 'python.exe')
const DB_SEED_SCRIPT = path.join(ROOT, 'testing', 'e2e', 'db_seed.py')
export const SCREENSHOT_DIR = path.join(ROOT, 'testing', 'evidence', 'screenshots')

fs.mkdirSync(SCREENSHOT_DIR, { recursive: true })

export interface RuntimeMonitor {
  consoleErrors: string[]
  pageErrors: string[]
  serverErrors: Array<{ url: string; status: number }>
  stop: () => void
}

export function attachRuntimeMonitor(page: Page): RuntimeMonitor {
  const consoleErrors: string[] = []
  const pageErrors: string[] = []
  const serverErrors: Array<{ url: string; status: number }> = []

  const onConsole = (msg: any) => {
    if (msg.type() === 'error') {
      const text = msg.text()
      // Ignore expected 40x/423 browser resource logs when tests deliberately submit invalid credentials or lock sessions
      if (
        !text.includes('Failed to load resource: the server responded with a status of 40') &&
        !text.includes('Failed to load resource: the server responded with a status of 423')
      ) {
        consoleErrors.push(text)
      }
    }
  }
  const onPageError = (err: Error) => {
    pageErrors.push(err.message || String(err))
  }
  const onResponse = (resp: any) => {
    if (resp.status() >= 500) {
      serverErrors.push({ url: resp.url(), status: resp.status() })
    }
  }

  page.on('console', onConsole)
  page.on('pageerror', onPageError)
  page.on('response', onResponse)

  return {
    consoleErrors,
    pageErrors,
    serverErrors,
    stop: () => {
      page.off('console', onConsole)
      page.off('pageerror', onPageError)
      page.off('response', onResponse)
    },
  }
}

export function seedDisposableUser(opts: {
  email: string
  password: string
  name?: string
  pin?: string
  verified?: boolean
  withAudit?: boolean
  expiredPinToken?: boolean
}): { id: string; email: string; expired_pin_setup_token?: string } {
  const args = [
    DB_SEED_SCRIPT,
    'create',
    '--email',
    opts.email,
    '--password',
    opts.password,
    '--name',
    opts.name || 'Playwright E2E Operator',
  ]
  if (opts.pin) args.push('--pin', opts.pin)
  if (opts.verified) args.push('--verified')
  if (opts.withAudit) args.push('--with-audit')
  if (opts.expiredPinToken) args.push('--expired-pin-token')

  const raw = execFileSync(PYTHON_EXE, args, { encoding: 'utf8', cwd: ROOT })
  const lines = raw.trim().split(/\r?\n/)
  return JSON.parse(lines[lines.length - 1])
}

export function cleanupDisposableUsers(prefix = 'pw_e2e_') {
  execFileSync(PYTHON_EXE, [DB_SEED_SCRIPT, 'cleanup', '--prefix', prefix], {
    encoding: 'utf8',
    cwd: ROOT,
  })
}

export async function saveEvidenceScreenshot(page: Page, filename: string) {
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, filename), fullPage: true })
}
