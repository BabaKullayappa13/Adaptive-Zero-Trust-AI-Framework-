import { expect, test } from '@playwright/test'
import {
  attachRuntimeMonitor,
  cleanupDisposableUsers,
  saveEvidenceScreenshot,
  seedDisposableUser,
} from './helpers'

test.describe.serial('User Dashboard Modules, Continuous Auth, RBAC & Logout', () => {
  const unique = Date.now().toString(36)
  const userEmail = `pw_e2e_usr_${unique}@example.com`
  const password = 'UserModulesPwd#2026!'
  const pin = '849271'

  test.beforeAll(() => {
    seedDisposableUser({ email: userEmail, password, pin, verified: true, withAudit: true })
  })

  test.afterAll(() => {
    cleanupDisposableUsers('pw_e2e_')
  })

  async function signInUser(page: any) {
    await page.goto('/auth/login')
    await page.getByPlaceholder('operator@zerotrust.ai').fill(userEmail)
    await page.locator('input[type="password"]').fill(password)
    await Promise.all([
      page.waitForResponse((r: any) => r.url().includes('/api/auth/login')),
      page.getByRole('button', { name: /Verify & Proceed to Secure PIN/i }).click(),
    ])
    await page.locator('input[inputmode="numeric"]').fill(pin)
    await Promise.all([
      page.waitForResponse((r: any) => r.url().includes('/api/auth/login-mfa-complete')),
      page.getByRole('button', { name: /Verify PIN & Complete MFA/i }).click(),
    ])
    await page.waitForURL('**/dashboard', { timeout: 25_000 })
  }

  test('User visits all dashboard modules, inspects Profile & User Audit Activities, tests RBAC and Logout', async ({ page }) => {
    const monitor = attachRuntimeMonitor(page)
    await signInUser(page)

    // 1. Security Profile Modal (Policy Activity removed; registration date & role/permissions shown; 6-digit PIN label verified)
    await page.getByTitle('Open User Profile').click()
    const modal = page.locator('div.fixed.inset-0')
    await expect(modal).toBeVisible()
    await expect(modal.getByText(userEmail).first()).toBeVisible()
    await expect(modal.getByText('Account Registration Date')).toBeVisible()
    await expect(modal.getByText('Role & Permissions')).toBeVisible()
    await expect(modal.getByRole('button', { name: 'Policy Activity' })).toHaveCount(0)
    await expect(modal.getByRole('button', { name: 'See Profile Information' })).toBeVisible()
    await modal.getByRole('button', { name: 'MFA Settings' }).click()
    await expect(modal.getByText(/6-digit zero-trust PIN/i)).toBeVisible()
    await modal.getByRole('button', { name: 'Device & Sessions' }).click()
    await modal.getByRole('button', { name: 'Activity History' }).click()
    await saveEvidenceScreenshot(page, 'user-profile-modal.png')
    // Close modal via header X button
    await modal.locator('button').first().click()
    await expect(modal).toBeHidden()

    // 1b. Academic Scenario Demonstration / Real Application Simulation Panel completely removed from User Command Center
    await expect(page.getByText('Academic Scenario Demonstration')).toHaveCount(0)
    await expect(page.getByText('Real Application Simulation Panel')).toHaveCount(0)
    await expect(page.getByText('Administrator Privileges Required for Threat Simulation')).toHaveCount(0)
    await expect(page.getByText('Admin-Restricted Control')).toHaveCount(0)
    await expect(page.getByRole('button', { name: /Execute Scenario/i })).toHaveCount(0)
    // Legitimate behavioral monitoring accuracy disclosure reflects CICIDS2017
    await expect(page.getByText(/CICIDS2017 Unified Dataset/i)).toBeVisible()

    // 2. User Audit Activities (/dashboard/audit) — verifies user-only isolation, collapsed-by-default View/Hide toggle, & English explanations
    await page.getByRole('link', { name: 'User Audit Activities' }).click()
    await expect(page).toHaveURL(/\/dashboard\/audit/)
    await expect(page.getByRole('heading', { name: 'User Audit Activities', exact: true })).toBeVisible()
    await expect(page.getByText('SECURE_PIN_CONFIGURED')).toBeVisible()
    await expect(page.getByText('ADMIN_INTERNAL_MARKER')).toHaveCount(0)
    await expect(page.getByText(/Activity Explanation & Details/i)).toHaveCount(0)
    const auditTableText = await page.locator('table').innerText()
    expect(auditTableText).not.toContain('{"')
    const viewButtons = page.getByRole('button', { name: /^View$/ })
    if ((await viewButtons.count()) >= 1) {
      await viewButtons.first().click()
      await expect(page.getByText(/Activity Explanation & Details/i)).toHaveCount(1)
      await page.getByRole('button', { name: /^Hide$/ }).first().click()
      await expect(page.getByText(/Activity Explanation & Details/i)).toHaveCount(0)
    }
    await saveEvidenceScreenshot(page, 'user-audit-activities.png')

    // 3. Session Inactive & Locked -> Enter 6 Digit Secret PIN -> Resume Session -> restores access
    await page.goto('/dashboard')
    await expect(page.getByRole('heading').first()).toBeVisible()
    await page.evaluate(async () => {
      const tok = localStorage.getItem('azt_access_token')
      const sid = localStorage.getItem('azt_session_id')
      await fetch('/api/session/lock', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${tok}` },
        body: JSON.stringify({ session_id: sid ? Number(sid) : undefined, reason: 'inactivity' }),
      })
    })
    // Trigger a protected API probe (returns 423 -> opens Session Inactive & Locked overlay)
    await page.reload()
    await expect(page.getByText('Session Inactive & Locked')).toBeVisible({ timeout: 15_000 })
    await expect(page.getByText('Enter 6 Digit Secret PIN')).toBeVisible()
    await expect(page.getByRole('button', { name: /^Sign In$/i })).toBeVisible()
    await saveEvidenceScreenshot(page, 'session-locked-modal.png')

    const lockPinInput = page.locator('div.fixed.inset-0 input[inputmode="numeric"]')
    await expect(lockPinInput).toHaveAttribute('maxlength', '6')

    // Wrong 6-digit PIN -> 401
    await lockPinInput.fill('998877')
    const [badUnlock] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/session/unlock')),
      page.getByRole('button', { name: /Resume Session/i }).click(),
    ])
    expect(badUnlock.status()).toBe(401)
    await expect(page.getByText(/Invalid 6-digit Secret PIN/i)).toBeVisible()

    // Correct 6-digit PIN -> Resume -> overlay closes & dashboard stays active
    await lockPinInput.fill(pin)
    const [okUnlock] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/session/unlock')),
      page.getByRole('button', { name: /Resume Session/i }).click(),
    ])
    expect(okUnlock.status()).toBe(200)
    await expect(page.getByText('Session Inactive & Locked')).toBeHidden({ timeout: 10_000 })

    // 4. Visit every user module & confirm HTTP 200 renders + 0 JS runtime exceptions
    const userRoutes: Array<{ url: string; marker: RegExp }> = [
      { url: '/dashboard/continuous-authentication', marker: /Continuous/i },
      { url: '/security/continuous-auth', marker: /Continuous/i },
      { url: '/dashboard/xai', marker: /Explainable AI|XAI/i },
      { url: '/dashboard/threats', marker: /Threat/i },
      { url: '/dashboard/security-events', marker: /Security Events/i },
      { url: '/dashboard/policies', marker: /Policies/i },
      { url: '/cloud', marker: /Cloud/i },
      { url: '/federated', marker: /Federated/i },
    ]
    for (const r of userRoutes) {
      await page.goto(r.url)
      await expect(page.getByRole('heading').first()).toBeVisible()
      const bodyText = await page.locator('body').innerText()
      expect(bodyText).toMatch(r.marker)
      expect(bodyText).not.toContain('Cannot read properties of null')
      if (r.url === '/dashboard/xai') {
        await page.waitForLoadState('networkidle')
        const inspectBtn = page.getByRole('button', { name: /^Inspect$/ }).first()
        if ((await inspectBtn.count()) > 0) {
          const firstRowTs = await page.locator('tbody tr td:first-child').first().innerText()
          expect(firstRowTs).toMatch(/\d{2}\s+[A-Za-z]{3}\s+\d{4},\s+\d{2}:\d{2}\s+(AM|PM)/)
          await inspectBtn.click()
          await expect(page.getByText('Plain-English AI Security Decision Explanation')).toBeVisible()
          await expect(page.locator('pre')).toHaveCount(0)
        }
      }
      if (r.url === '/dashboard/security-events') {
        await page.waitForLoadState('networkidle')
        const evtInspect = page.getByRole('button', { name: /^Inspect$/ }).first()
        if ((await evtInspect.count()) > 0) {
          await evtInspect.click()
          await expect(page.getByText(/Security Event Details/i)).toBeVisible()
          await expect(page.locator('pre')).toHaveCount(0)
        }
      }
    }

    // 4. Verify regular operator token cannot access /api/admin/users (401/403 rejected)
    const adminApiStatus = await page.evaluate(async () => {
      const tok = localStorage.getItem('azt_access_token')
      const res = await fetch('/api/admin/users', { headers: { Authorization: `Bearer ${tok}` } })
      return res.status
    })
    expect([401, 403]).toContain(adminApiStatus)

    // 5. Logout & verify session termination
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/logout'), { timeout: 8_000 }).catch(() => null),
      page.getByRole('button', { name: 'Log out' }).first().click(),
    ])
    await page.waitForURL((url) => url.pathname === '/' || url.pathname.startsWith('/auth/login'), { timeout: 15_000 })

    // Protected route redirects back to login once logged out
    await page.goto('/dashboard')
    await page.waitForURL('**/auth/login', { timeout: 15_000 })

    expect(monitor.pageErrors).toEqual([])
    expect(monitor.consoleErrors).toEqual([])
    expect(monitor.serverErrors).toEqual([])
    monitor.stop()
  })
})
