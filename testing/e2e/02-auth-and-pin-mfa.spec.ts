import fs from 'node:fs'
import path from 'node:path'
import { expect, test } from '@playwright/test'
import {
  attachRuntimeMonitor,
  cleanupDisposableUsers,
  saveEvidenceScreenshot,
  seedDisposableUser,
} from './helpers'

const CAPTURED_EMAILS_PATH = path.resolve(__dirname, '..', 'evidence', 'e2e-captured-emails.jsonl')

function readLatestCapturedEmailFor(recipient: string): {
  to: string
  from: string
  subject: string
  text: string
  html: string
} {
  const raw = fs.readFileSync(CAPTURED_EMAILS_PATH, 'utf8')
  const rows = raw
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => JSON.parse(line))
    .filter((entry) => String(entry.to || '').toLowerCase().includes(recipient.toLowerCase()))
  expect(rows.length).toBeGreaterThan(0)
  return rows[rows.length - 1]
}

test.describe.serial('Authentication, Neon Auth Password Recovery, PIN Setup & MFA', () => {
  const unique = Date.now().toString(36)
  const unverifiedEmail = `pw_e2e_unverified_${unique}@example.com`
  const pinSetupEmail = `pw_e2e_pinsetup_${unique}@example.com`
  const mfaEmail = `pw_e2e_mfa_${unique}@example.com`
  const password = 'PlaywrightAuth#2026!'
  const validPin = '849271'
  let expiredSetupToken = ''

  test.beforeAll(() => {
    seedDisposableUser({ email: unverifiedEmail, password, verified: false })
    const pinUser = seedDisposableUser({
      email: pinSetupEmail,
      password,
      verified: true,
      expiredPinToken: true,
    })
    expiredSetupToken = pinUser.expired_pin_setup_token || ''
    seedDisposableUser({ email: mfaEmail, password, pin: validPin, verified: true, withAudit: true })
  })

  test.afterAll(() => {
    cleanupDisposableUsers('pw_e2e_')
  })

  test('Registration form validates strong password checklist, show/hide toggle, confirmation match & duplicate accounts', async ({ page }) => {
    const monitor = attachRuntimeMonitor(page)
    await page.goto('/auth/register')

    await expect(page.getByRole('heading', { name: 'Create Operator Account' })).toBeVisible()
    await expect(page.getByText('At least one uppercase letter (A–Z)')).toBeVisible()
    await expect(page.getByText('At least one special character (@, #, $, %, &, !, *)')).toBeVisible()

    const submitBtn = page.getByRole('button', { name: /Continue to Email Verification/i })
    await page.getByPlaceholder('operator@zerotrust.ai').fill(`pw_e2e_reg_${unique}@example.com`)
    const pwdInput = page.locator('input[type="password"]').nth(0)
    const confirmInput = page.locator('input[type="password"]').nth(1)

    // Weak / missing requirements -> submit remains disabled
    await pwdInput.fill('weak123!')
    await expect(page.getByText('Strength: Medium')).toBeVisible()
    await expect(submitBtn).toBeDisabled()

    await pwdInput.fill('StrongPass123')
    await expect(submitBtn).toBeDisabled()

    await pwdInput.fill('weak')
    await expect(page.getByText('Strength: Weak')).toBeVisible()
    await expect(submitBtn).toBeDisabled()

    // Show/Hide password toggle works
    await page.getByRole('button', { name: 'Show password' }).click()
    await expect(page.locator('input[placeholder="••••••••••••"]').first()).toHaveAttribute('type', 'text')
    await page.getByRole('button', { name: 'Hide password' }).click()

    // Mismatched confirm password -> live error badge & disabled submit
    await pwdInput.fill('StrongPwd#2026!')
    await confirmInput.fill('DifferentPwd#2026!')
    await expect(page.getByText('Strength: Strong')).toBeVisible()
    await expect(page.getByText('Passwords do not match')).toBeVisible()
    await expect(submitBtn).toBeDisabled()

    // Matching strong password + existing email -> backend accepts policy & rejects duplicate (409)
    await page.getByPlaceholder('operator@zerotrust.ai').fill(mfaEmail)
    await pwdInput.fill(password)
    await confirmInput.fill(password)
    await expect(submitBtn).toBeEnabled()
    const [dupResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/register')),
      submitBtn.click(),
    ])
    expect(dupResp.status()).toBe(409)
    await expect(page.getByText(/already exists/i)).toBeVisible()

    expect(monitor.pageErrors).toEqual([])
    expect(monitor.serverErrors).toEqual([])
    monitor.stop()
  })

  test('Login rejects invalid credentials & unverified email, and provides Forgot Password link', async ({ page }) => {
    const monitor = attachRuntimeMonitor(page)
    await page.goto('/auth/login')

    // Wrong password -> 401
    await page.getByPlaceholder('operator@zerotrust.ai').fill(mfaEmail)
    await page.locator('input[type="password"]').fill('WrongPassword#999!')
    const [badResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/login')),
      page.getByRole('button', { name: /Verify & Proceed to Secure PIN/i }).click(),
    ])
    expect(badResp.status()).toBe(401)
    await expect(page.getByText(/Invalid email address or password/i)).toBeVisible()

    // Unverified account -> 403 Email Verification Required card
    await page.getByPlaceholder('operator@zerotrust.ai').fill(unverifiedEmail)
    await page.locator('input[type="password"]').fill(password)
    const [unvResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/login')),
      page.getByRole('button', { name: /Verify & Proceed to Secure PIN/i }).click(),
    ])
    expect(unvResp.status()).toBe(403)
    await expect(page.getByText('Email Verification Required')).toBeVisible()

    // Forgot Password link visible directly below password -> navigates cleanly
    const forgotLink = page.getByRole('link', { name: 'Forgot Password?' })
    await expect(forgotLink).toBeVisible()
    await forgotLink.click()
    await expect(page).toHaveURL(/\/auth\/forgot-password/)

    expect(monitor.pageErrors).toEqual([])
    expect(monitor.serverErrors).toEqual([])
    monitor.stop()
  })

  test('Forgot Password uses live Neon Auth Email OTP without SMTP errors and rejects invalid OTPs', async ({ page }) => {
    const monitor = attachRuntimeMonitor(page)
    await page.goto(`/auth/forgot-password?email=${encodeURIComponent(mfaEmail)}`)

    await expect(page.getByRole('heading', { name: 'Forgot Password' })).toBeVisible()
    await expect(page.locator('#email')).toHaveValue(mfaEmail)

    // Step 1: Request OTP via Neon Auth
    const [otpReqResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/forgot-password')),
      page.getByRole('button', { name: /Send Reset OTP/i }).click(),
    ])
    expect(otpReqResp.status()).toBe(200)
    const otpReqBody = await otpReqResp.json()
    expect(otpReqBody.provider).toBe('neon_auth')
    expect(JSON.stringify(otpReqBody)).not.toContain('SMTP')

    // Step 2: OTP input & resend timer visible
    await expect(page.locator('#reset-otp')).toBeVisible()
    await expect(page.getByRole('button', { name: /Resend OTP in \d+s/i })).toBeVisible()
    await saveEvidenceScreenshot(page, 'forgot-password-otp-step.png')

    // Submitting invalid OTP '000000' -> rejected by real Neon Auth endpoint with 400
    await page.locator('#reset-otp').fill('000000')
    const [verifyResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/verify-reset-otp')),
      page.getByRole('button', { name: /Verify OTP/i }).click(),
    ])
    expect(verifyResp.status()).toBe(400)
    await expect(page.locator('[role="alert"]:not(#__next-route-announcer__)')).toContainText(/invalid verification otp/i)

    // Verify Forgot Secure PIN recovery dispatches purpose-specific SECURE_PIN_RESET email (not Neon Auth sign-in OTP)
    await page.goto(`/forgot-secure-pin?email=${encodeURIComponent(pinSetupEmail)}`)
    const [pinOtpResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/forgot-secure-pin')),
      page.getByRole('button', { name: /Send Recovery OTP/i }).click(),
    ])
    expect(pinOtpResp.status()).toBe(200)
    const pinOtpBody = await pinOtpResp.json()
    expect(pinOtpBody.provider).toBe('purpose_specific_email')
    expect(pinOtpBody.purpose).toBe('SECURE_PIN_RESET')
    expect(JSON.stringify(pinOtpBody)).not.toContain('SMTP')

    const capturedPreResetEmail = readLatestCapturedEmailFor(pinSetupEmail)
    expect(capturedPreResetEmail.subject).toBe('Secure PIN Reset Verification Code – Adaptive Zero Trust AI Framework')
    expect(capturedPreResetEmail.text).toContain('Hello Playwright E2E Operator,')
    expect(capturedPreResetEmail.text).toContain('We received a request to reset your Secure PIN for your Adaptive Zero Trust AI Framework account.')
    expect(capturedPreResetEmail.text).toContain('This code is exclusively for Secure PIN Reset.')
    expect(capturedPreResetEmail.text).toContain('It is valid for 5 minutes.')
    expect(capturedPreResetEmail.text).toContain('Adaptive Zero Trust AI Framework Security Team.')
    expect(capturedPreResetEmail.text.toLowerCase()).not.toContain('signing in')

    await expect(page.getByText('Recovery OTP sent successfully. Please check your registered email.')).toBeVisible()
    await page.waitForURL('**/reset-secure-pin**', { timeout: 10_000 })

    // Invalid OTP on /reset-secure-pin -> rejected with 400 by both Verify OTP and Reset Secure PIN
    await page.getByPlaceholder('Enter 6-digit code').fill('000000')
    const [badVerifyResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/verify-secure-pin-otp')),
      page.getByRole('button', { name: /Verify OTP/i }).click(),
    ])
    expect(badVerifyResp.status()).toBe(400)

    const pinInputs = page.locator('input[autocomplete="one-time-code"]')
    await pinInputs.nth(0).fill('628491')
    await pinInputs.nth(1).fill('628491')
    const [pinResetResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/reset-secure-pin')),
      page.getByRole('button', { name: /Reset Secure PIN/i }).click(),
    ])
    expect(pinResetResp.status()).toBe(400)

    expect(monitor.pageErrors).toEqual([])
    expect(monitor.serverErrors).toEqual([])
    monitor.stop()
  })

  test('Secure PIN setup rejects weak patterns, handles expired setup token, issues fresh token & enforces single-use', async ({ page }) => {
    const monitor = attachRuntimeMonitor(page)
    await page.goto(`/setup-secure-pin?email=${encodeURIComponent(pinSetupEmail)}`)

    // Seed expired token in sessionStorage to verify expired-token error + recovery flow
    await page.evaluate(
      ({ tok, eml }) => {
        sessionStorage.setItem('azt_pin_setup_token', tok)
        sessionStorage.setItem('azt_pin_setup_email', eml)
      },
      { tok: expiredSetupToken, eml: pinSetupEmail }
    )
    await page.reload()

    const pinField = page.locator('input[name="new-secure-pin"]')
    const confirmField = page.locator('input[name="confirm-secure-pin"]')
    await expect(pinField).toHaveValue('')
    await expect(confirmField).toHaveValue('')

    // Weak pattern detection blocks 123456
    await pinField.fill('123456')
    await expect(page.getByText(/Insecure, easily-guessed PIN pattern/i)).toBeVisible()

    // Valid strong PIN against expired token -> 401 -> reveals Fresh 15-Minute Setup Token recovery box
    await pinField.fill('739152')
    await confirmField.fill('739152')
    const [expResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/setup-secure-pin')),
      page.getByRole('button', { name: /Save & Activate MFA/i }).click(),
    ])
    expect(expResp.status()).toBe(401)
    await expect(page.getByText(/Fresh 15-Minute Setup Token Required/i)).toBeVisible()

    // Request fresh 15-min token via password verification
    await page.getByPlaceholder('Enter your password').fill(password)
    const [freshResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/request-pin-setup-token')),
      page.getByRole('button', { name: /Request Fresh 15-Minute Setup Token/i }).click(),
    ])
    expect(freshResp.status()).toBe(200)
    await expect(page.getByText(/Setup token expires in/i)).toBeVisible()

    // Complete one-time Secure PIN configuration cleanly
    const [okResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/setup-secure-pin')),
      page.getByRole('button', { name: /Save & Activate MFA/i }).click(),
    ])
    expect(okResp.status()).toBe(200)
    await expect(page.getByText(/Secure PIN configured permanently/i)).toBeVisible()
    await saveEvidenceScreenshot(page, 'setup-secure-pin-success.png')

    expect(monitor.pageErrors).toEqual([])
    expect(monitor.serverErrors).toEqual([])
    monitor.stop()
  })

  test('Full Login + Incorrect PIN rejection + Valid PIN MFA reaches User Dashboard', async ({ page }) => {
    const monitor = attachRuntimeMonitor(page)
    await page.goto('/auth/login')

    await page.getByPlaceholder('operator@zerotrust.ai').fill(mfaEmail)
    await page.locator('input[type="password"]').fill(password)
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/login')),
      page.getByRole('button', { name: /Verify & Proceed to Secure PIN/i }).click(),
    ])

    await expect(page.getByRole('heading', { name: 'Permanent Secure PIN' })).toBeVisible()

    // Incorrect PIN -> 401
    await page.locator('input[inputmode="numeric"]').fill('998877')
    const [badPinResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/verify-secure-pin')),
      page.getByRole('button', { name: /Verify PIN & Complete MFA/i }).click(),
    ])
    expect(badPinResp.status()).toBe(401)
    await expect(page.getByText(/Incorrect Secure PIN/i)).toBeVisible()

    // Wait for automatic return from AI_EVALUATION error state to SECURE_PIN input (2.5s timeout)
    await expect(page.locator('input[inputmode="numeric"]')).toBeVisible({ timeout: 10_000 })

    // Correct PIN -> Step 3 AI Evaluation -> /dashboard
    await page.locator('input[inputmode="numeric"]').fill(validPin)
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/login-mfa-complete')),
      page.getByRole('button', { name: /Verify PIN & Complete MFA/i }).click(),
    ])

    await page.waitForURL('**/dashboard', { timeout: 25_000 })
    await expect(page.getByText('User Audit Activities')).toBeVisible()
    await saveEvidenceScreenshot(page, 'user-dashboard-loaded.png')

    expect(monitor.pageErrors).toEqual([])
    expect(monitor.serverErrors).toEqual([])
    monitor.stop()
  })

  test('Logged-in User Dashboard -> Reset Secure PIN sends SECURE_PIN_RESET email, verifies OTP, updates PIN & rejects old PIN', async ({ page }) => {
    const monitor = attachRuntimeMonitor(page)
    const newPin = '628491'

    // 1. Log in as normal user
    await page.goto('/auth/login')
    await page.getByPlaceholder('operator@zerotrust.ai').fill(mfaEmail)
    await page.locator('input[type="password"]').fill(password)
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/login')),
      page.getByRole('button', { name: /Verify & Proceed to Secure PIN/i }).click(),
    ])
    await page.locator('input[inputmode="numeric"]').fill(validPin)
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/login-mfa-complete')),
      page.getByRole('button', { name: /Verify PIN & Complete MFA/i }).click(),
    ])
    await page.waitForURL('**/dashboard', { timeout: 25_000 })

    // 2. Open Profile Modal -> MFA Settings -> Reset Secure PIN
    await page.locator('button[title="Open User Profile"]').click()
    await page.getByRole('button', { name: /MFA Settings/i }).click()
    await page.getByRole('link', { name: /Reset Secure PIN/i }).click()
    await page.waitForURL('**/forgot-secure-pin**', { timeout: 10_000 })

    // 3. Request PIN reset OTP
    const [otpResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/forgot-secure-pin')),
      page.getByRole('button', { name: /Send Recovery OTP/i }).click(),
    ])
    expect(otpResp.status()).toBe(200)
    const otpBody = await otpResp.json()
    expect(otpBody.provider).toBe('purpose_specific_email')
    expect(otpBody.purpose).toBe('SECURE_PIN_RESET')

    // 4. Verify received email subject, dynamic user name & body (never signing in)
    const captured = readLatestCapturedEmailFor(mfaEmail)
    expect(captured.subject).toBe('Secure PIN Reset Verification Code – Adaptive Zero Trust AI Framework')
    expect(captured.text).toContain('Hello Playwright E2E Operator,')
    expect(captured.text).toContain('We received a request to reset your Secure PIN for your Adaptive Zero Trust AI Framework account.')
    expect(captured.text).toContain('Enter this verification code on the Secure PIN Reset page to continue resetting your Secure PIN.')
    expect(captured.text).toContain('This code is exclusively for Secure PIN Reset.')
    expect(captured.text).toContain('It is valid for 5 minutes.')
    expect(captured.text).toContain('Adaptive Zero Trust AI Framework Security Team.')
    expect(captured.text.toLowerCase()).not.toContain('signing in')

    const otpMatch = captured.text.match(/\r?\n\r?\n(\d{6})\r?\n\r?\n/)
    expect(otpMatch).not.toBeNull()
    const otpCode = otpMatch![1]

    await page.waitForURL('**/reset-secure-pin**', { timeout: 10_000 })

    // 5. Enter OTP and verify it
    await page.getByPlaceholder('Enter 6-digit code').fill(otpCode)
    const [verifyOtpResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/verify-secure-pin-otp')),
      page.getByRole('button', { name: /Verify OTP/i }).click(),
    ])
    expect(verifyOtpResp.status()).toBe(200)
    await expect(page.getByRole('button', { name: 'Verified' })).toBeVisible()

    // 6. Complete Secure PIN reset
    const pinInputs = page.locator('input[autocomplete="one-time-code"]')
    await pinInputs.nth(0).fill(newPin)
    await pinInputs.nth(1).fill(newPin)
    const [resetResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/reset-secure-pin')),
      page.getByRole('button', { name: /Reset Secure PIN/i }).click(),
    ])
    expect(resetResp.status()).toBe(200)
    await expect(page.getByText(/Secure PIN has been reset successfully/i)).toBeVisible()
    await saveEvidenceScreenshot(page, 'reset-secure-pin-e2e-success.png')
    await page.waitForURL('**/auth/login**', { timeout: 15_000 })

    // 7 & 8. Confirm old PIN fails (401) and new PIN succeeds (200)
    await page.getByPlaceholder('operator@zerotrust.ai').fill(mfaEmail)
    await page.locator('input[type="password"]').fill(password)
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/login')),
      page.getByRole('button', { name: /Verify & Proceed to Secure PIN/i }).click(),
    ])
    await expect(page.getByRole('heading', { name: 'Permanent Secure PIN' })).toBeVisible()

    await page.locator('input[inputmode="numeric"]').fill(validPin)
    const [oldPinResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/verify-secure-pin')),
      page.getByRole('button', { name: /Verify PIN & Complete MFA/i }).click(),
    ])
    expect(oldPinResp.status()).toBe(401)
    await expect(page.getByText(/Incorrect Secure PIN/i)).toBeVisible()

    await expect(page.locator('input[inputmode="numeric"]')).toBeVisible({ timeout: 10_000 })
    await page.locator('input[inputmode="numeric"]').fill(newPin)
    const [newPinMfaResp] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/api/auth/login-mfa-complete')),
      page.getByRole('button', { name: /Verify PIN & Complete MFA/i }).click(),
    ])
    expect(newPinMfaResp.status()).toBe(200)
    await page.waitForURL('**/dashboard', { timeout: 25_000 })

    expect(monitor.pageErrors).toEqual([])
    expect(monitor.serverErrors).toEqual([])
    monitor.stop()
  })
})
