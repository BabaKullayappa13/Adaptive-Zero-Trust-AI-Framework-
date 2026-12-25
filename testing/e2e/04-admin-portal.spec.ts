import { expect, test } from '@playwright/test'
import {
  attachRuntimeMonitor,
  cleanupDisposableUsers,
  saveEvidenceScreenshot,
  seedDisposableUser,
} from './helpers'

test.describe.serial('Administrator Authentication, User Deletion, Threat Simulation & Admin Modules', () => {
  const unique = Date.now().toString(36)
  const disposableDeleteEmail = `pw_e2e_del_${unique}@example.com`
  const adminKey = process.env.E2E_ADMIN_KEY || 'TempVerifyAdminKey_2026!'

  test.beforeAll(() => {
    seedDisposableUser({ email: disposableDeleteEmail, password: 'DeleteMePwd#2026!', verified: true })
  })

  test.afterAll(() => {
    cleanupDisposableUsers('pw_e2e_')
  })

  test('Admin Login feedback, Users Deletion, Compact Threat Simulation, All Admin Routes & Logout', async ({ page }) => {
    const monitor = attachRuntimeMonitor(page)

    // 1. Admin Login: wrong key error -> valid key explicit success message -> /admin
    await page.goto('/admin/login')
    await page.locator('#admin-key').fill('invalid-admin-key-probe')
    const [badAdminResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/admin/login')),
      page.getByRole('button', { name: /Enter operations center/i }).click(),
    ])
    expect(badAdminResp.status()).toBe(401)
    await expect(page.locator('form [role="alert"]')).toContainText(/Invalid admin key/i)

    await page.locator('#admin-key').fill(adminKey)
    const [okAdminResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/admin/login')),
      page.getByRole('button', { name: /Enter operations center/i }).click(),
    ])
    expect(okAdminResp.status()).toBe(200)
    await expect(page.getByRole('status')).toContainText(/Admin authentication successful/i)
    await saveEvidenceScreenshot(page, 'admin-login-success.png')

    await page.waitForURL('**/admin', { timeout: 20_000 })
    await expect(page.getByRole('heading', { name: 'Admin Command Center' })).toBeVisible({ timeout: 20_000 })

    // 2. Admin Users: search, delete confirmation dialog, backend delete, immediate UI removal & exact success banner
    await page.goto('/admin/users')
    await expect(page.getByPlaceholder('Search by email, name, role...')).toBeVisible()
    await page.getByPlaceholder('Search by email, name, role...').fill(disposableDeleteEmail)
    await expect(page.getByText(disposableDeleteEmail)).toBeVisible({ timeout: 25_000 })

    await page.getByRole('button', { name: `Delete user ${disposableDeleteEmail}` }).click()
    await expect(page.getByRole('dialog')).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Delete User Account' })).toBeVisible()

    const [delResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/admin/users/') && r.request().method() === 'DELETE'),
      page.getByRole('button', { name: 'Confirm Delete' }).click(),
    ])
    expect(delResp.status()).toBe(200)
    const delJson = await delResp.json()
    expect(delJson.message).toBe('User account deleted successfully.')

    await expect(page.getByText('User account deleted successfully.')).toBeVisible()
    await expect(page.getByText(disposableDeleteEmail)).toHaveCount(0)
    await saveEvidenceScreenshot(page, 'admin-user-deleted.png')

    // 3. Threat Simulation (/admin/phase4): compact layout + execute vector + real backend decision & audit trail
    await page.goto('/admin/phase4')
    await expect(page.getByText('ADAPTIVE SECURITY LAB · POLICY VALIDATION')).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Threat Simulation & Response' })).toBeVisible()
    await expect(
      page.getByText('Run controlled security scenarios to validate AI risk assessment, access policies and security enforcement.')
    ).toBeVisible()

    const [simResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/simulation/scenario') && r.request().method() === 'POST'),
      page.getByRole('button', { name: /Execute/i }).first().click(),
    ])
    expect(simResp.status()).toBe(200)
    await expect(page.getByText(/Policy Enforced:/i)).toBeVisible()
    await expect(page.getByText(/1 events in session/i)).toBeVisible()
    await saveEvidenceScreenshot(page, 'admin-phase4-simulation.png')

    // 4. Admin Policies CRUD (Create -> Edit -> Delete with confirmation)
    await page.goto('/admin/policies')
    await expect(page.getByRole('heading', { name: 'Zero Trust Policy Management' })).toBeVisible()
    const tempPolicyName = `E2E Policy ${unique}`
    const editedPolicyName = `E2E Policy Edited ${unique}`
    await page.getByRole('button', { name: /Add Policy/i }).click()
    await page.getByPlaceholder('e.g. Critical High-Security Cloud Vault Policy').fill(tempPolicyName)
    await page.getByPlaceholder('Policy enforcement parameters and risk thresholds').fill('Initial E2E description')
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/policies') && r.request().method() === 'POST'),
      page.getByRole('button', { name: /Save Policy/i }).click(),
    ])
    await expect(page.getByText(tempPolicyName)).toBeVisible()

    // Edit the created policy
    await page.getByRole('button', { name: `Edit policy ${tempPolicyName}` }).click()
    const dialogInputs = page.locator('[role="dialog"] input[type="text"]')
    await dialogInputs.nth(0).fill(editedPolicyName)
    await dialogInputs.nth(1).fill('Updated E2E policy description')
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/policies/') && r.request().method() === 'PUT'),
      page.getByRole('button', { name: /Update Policy/i }).click(),
    ])
    await expect(page.getByText(editedPolicyName)).toBeVisible()

    // Delete the created policy with confirmation dialog
    await page.getByRole('button', { name: `Delete policy ${editedPolicyName}` }).click()
    await expect(page.getByRole('heading', { name: 'Delete Zero Trust Policy' })).toBeVisible()
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/policies/') && r.request().method() === 'DELETE'),
      page.getByRole('button', { name: 'Confirm Delete' }).click(),
    ])
    await expect(page.getByText(`Zero Trust policy "${editedPolicyName}" deleted successfully.`)).toBeVisible()
    await expect(page.locator('section article').filter({ hasText: editedPolicyName })).toHaveCount(0)

    // 5. Admin Audit: User Email, Human-Readable Reasons & Independent View/Hide Details
    await page.goto('/admin/audit')
    await expect(page.getByRole('heading', { name: 'System & Security Audit Logs' })).toBeVisible()
    await page.waitForLoadState('networkidle')
    const adminAuditText = await page.locator('table').innerText()
    expect(adminAuditText).not.toContain('{"')
    const viewButtons = page.getByRole('button', { name: 'View Details' })
    const btnCount = await viewButtons.count()
    if (btnCount >= 2) {
      await viewButtons.first().click()
      await expect(page.getByRole('button', { name: 'Hide Details' })).toHaveCount(1)
      await expect(page.getByText(/Immutable Audit Record Summary/i)).toHaveCount(1)
      await page.getByRole('button', { name: 'Hide Details' }).first().click()
      await expect(page.getByRole('button', { name: 'Hide Details' })).toHaveCount(0)
    }
    await saveEvidenceScreenshot(page, 'admin-audit-trail.png')

    // 6. Admin Reports: PDF default download, JSON Format removed, Statement Preview renders English instead of raw JSON
    await page.goto('/admin/reports')
    await expect(page.getByRole('heading', { name: 'User Activity Statement & Reports' })).toBeVisible()
    await page.waitForLoadState('networkidle')
    await expect(page.getByRole('button', { name: /JSON Format/i })).toHaveCount(0)
    await expect(page.getByRole('button', { name: /PDF Format/i })).toBeVisible()
    const reportTableText = await page.locator('table').innerText()
    expect(reportTableText).not.toContain('{"since"')
    const [pdfResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/admin/reports/activity-statement') && r.url().includes('format=pdf')),
      page.getByRole('button', { name: /Download .* Statement/i }).click(),
    ])
    expect(pdfResp.status()).toBe(200)
    expect(pdfResp.headers()['content-type'] || '').toContain('application/pdf')

    // 7. Admin Active Sessions: Search Bar inside Live Session Inventory header & Numerical Session ID Ordering
    await page.goto('/admin/sessions')
    await expect(page.getByRole('heading', { name: 'Active Zero-Trust Sessions' })).toBeVisible()
    await page.waitForLoadState('networkidle')
    const inventoryPanel = page.locator('section.soc-panel').filter({ hasText: 'Live Session Inventory' })
    const sessSearch = inventoryPanel.getByLabel('Search sessions by username, email, user ID, or session ID')
    await expect(sessSearch).toBeVisible()
    const sessionIdsText = await page.locator('tbody tr td:first-child').allInnerTexts()
    const parsedIds = sessionIdsText
      .map((s) => parseInt(s.replace(/[^0-9]/g, ''), 10))
      .filter((n) => Number.isFinite(n))
    for (let i = 1; i < parsedIds.length; i++) {
      expect(parsedIds[i]).toBeGreaterThanOrEqual(parsedIds[i - 1])
    }
    if (parsedIds.length > 0) {
      await sessSearch.fill(String(parsedIds[0]))
      await expect(page.getByText(`#${parsedIds[0]}`).first()).toBeVisible()
      await page.getByRole('button', { name: 'Clear session search' }).click()
    }

    // 8. Live Threat Feed (/admin/security): Live Zero Trust User Sessions search bar + AI & Dataset Intelligence (/admin/xai)
    await page.goto('/admin/security')
    await expect(page.getByRole('heading', { name: 'Live Threat Feed & Security Posture' })).toBeVisible()
    await page.waitForLoadState('networkidle')
    const liveFeedPanel = page.locator('section.soc-panel').filter({ hasText: 'Live Zero Trust User Sessions' })
    const feedSearch = liveFeedPanel.getByLabel(
      'Search live Zero Trust user sessions by username, email, session ID, IP address, session status, or risk level'
    )
    await expect(feedSearch).toBeVisible()
    const liveFeedRows = liveFeedPanel.locator('tbody tr')
    if ((await liveFeedRows.count()) > 0 && !(await liveFeedRows.first().innerText()).includes('No active sessions')) {
      const firstRowCells = await liveFeedRows.first().locator('td').allInnerTexts()
      const firstIp = (firstRowCells[5] || '').trim()
      if (firstIp) {
        await feedSearch.fill(firstIp)
        await expect(liveFeedPanel.locator('tbody tr').first()).toContainText(firstIp)
        await liveFeedPanel.getByRole('button', { name: 'Clear search query' }).click()
      }
      const firstRisk = (firstRowCells[3] || '').trim().split(/\s+/).pop() || ''
      if (firstRisk) {
        await feedSearch.fill(firstRisk)
        await expect(liveFeedPanel.locator('tbody tr').first()).toContainText(firstRisk)
        await liveFeedPanel.getByRole('button', { name: 'Clear search query' }).click()
      }
    }
    await feedSearch.fill('__no_such_session_query_2026__')
    await expect(liveFeedPanel.getByText('No matching sessions found')).toBeVisible()
    await liveFeedPanel.getByRole('button', { name: 'Clear search query' }).click()
    await expect(feedSearch).toHaveValue('')

    const adminRoutes = [
      '/admin/performance',
      '/admin/federated-learning',
      '/admin/xai',
      '/admin/research',
    ]
    for (const route of adminRoutes) {
      await page.goto(route)
      await expect(page.getByRole('heading').first()).toBeVisible()
      const txt = await page.locator('body').innerText()
      expect(txt).not.toContain('Cannot read properties of null')
      expect(txt).not.toContain('CICIDS2026')
    }
    await page.goto('/admin/xai')
    await page.waitForLoadState('networkidle')
    await expect(page.getByText(/CICIDS2017 \(Cleaned \/ Unified Multi-Class Dataset\)/i)).toBeVisible()
    await expect(page.getByText('500,000').first()).toBeVisible()
    await expect(page.getByText('DDoS-HTTP3-RapidReset-2026', { exact: true })).toBeVisible()
    await expect(page.getByText(/Model Status: Trained$/i)).toBeVisible()
    await expect(page.getByText('Training Accuracy')).toBeVisible()
    await expect(page.getByText('Validation Accuracy')).toBeVisible()
    await expect(page.getByText('Model Loading Status')).toBeVisible()
    await saveEvidenceScreenshot(page, 'admin-xai-dataset-intel.png')

    // 9. Admin logout
    const logoutBtn = page.getByRole('button', { name: /Admin logout/i }).first()
    await expect(logoutBtn).toBeVisible()
    await logoutBtn.click()
    await page.waitForURL('**/admin/login**', { timeout: 15_000 })

    expect(monitor.pageErrors).toEqual([])
    expect(monitor.consoleErrors).toEqual([])
    expect(monitor.serverErrors).toEqual([])
    monitor.stop()
  })
})
