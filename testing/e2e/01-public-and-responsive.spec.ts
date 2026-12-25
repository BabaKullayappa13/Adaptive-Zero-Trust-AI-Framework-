import { expect, test } from '@playwright/test'
import { attachRuntimeMonitor, saveEvidenceScreenshot } from './helpers'

const VIEWPORTS = [
  { name: 'desktop', width: 1440, height: 900 },
  { name: 'laptop', width: 1280, height: 800 },
  { name: 'tablet', width: 768, height: 1024 },
  { name: 'mobile', width: 390, height: 844 },
]

test.describe('Landing Page & Responsive Visual Parity', () => {
  for (const vp of VIEWPORTS) {
    test(`renders cleanly without overflow or console errors on ${vp.name} (${vp.width}x${vp.height})`, async ({ page }) => {
      await page.setViewportSize({ width: vp.width, height: vp.height })
      const monitor = attachRuntimeMonitor(page)

      const resp = await page.goto('/')
      expect(resp?.status()).toBe(200)

      await expect(page.getByText('ADAPTIVE ZERO TRUST AI', { exact: false })).toBeVisible()
      await expect(page.getByRole('heading', { level: 1 })).toContainText('Intelligent security')

      // Check zero horizontal overflow on all viewports
      const hasOverflow = await page.evaluate(() => {
        return document.documentElement.scrollWidth > document.documentElement.clientWidth + 2
      })
      expect(hasOverflow).toBe(false)

      // Check zero broken images
      const brokenImages = await page.evaluate(() => {
        return Array.from(document.querySelectorAll('img')).filter((img) => !img.complete || img.naturalWidth === 0).length
      })
      expect(brokenImages).toBe(0)

      if (vp.width >= 768) {
        const navSignIn = page.locator('header nav a.button-signin')
        const navGetStarted = page.locator('header nav a.button-primary')
        await expect(navSignIn).toBeVisible()
        await expect(navGetStarted).toBeVisible()

        const signInStyles = await navSignIn.evaluate((el) => {
          const cs = getComputedStyle(el)
          return {
            bg: cs.backgroundColor,
            color: cs.color,
            radius: cs.borderRadius,
            weight: cs.fontWeight,
            height: Math.round(el.getBoundingClientRect().height),
          }
        })
        const getStartedStyles = await navGetStarted.evaluate((el) => {
          const cs = getComputedStyle(el)
          return {
            bg: cs.backgroundColor,
            color: cs.color,
            radius: cs.borderRadius,
            weight: cs.fontWeight,
            height: Math.round(el.getBoundingClientRect().height),
          }
        })
        expect(signInStyles.bg).toBe(getStartedStyles.bg)
        expect(signInStyles.color).toBe(getStartedStyles.color)
        expect(signInStyles.radius).toBe(getStartedStyles.radius)
        expect(signInStyles.weight).toBe(getStartedStyles.weight)
        expect(Math.abs(signInStyles.height - getStartedStyles.height)).toBeLessThanOrEqual(4)

        // Hover parity check (wait 250ms for 0.18s CSS background-color transition to complete)
        await navSignIn.hover()
        await page.waitForTimeout(250)
        const signInHoverBg = await navSignIn.evaluate((el) => getComputedStyle(el).backgroundColor)
        await navGetStarted.hover()
        await page.waitForTimeout(250)
        const getStartedHoverBg = await navGetStarted.evaluate((el) => getComputedStyle(el).backgroundColor)
        expect(signInHoverBg).toBe(getStartedHoverBg)
      } else {
        const mobileSignIn = page.locator('header > div > a.button-signin')
        await expect(mobileSignIn).toBeVisible()
      }

      if (vp.name === 'desktop' || vp.name === 'mobile') {
        await saveEvidenceScreenshot(page, `landing-${vp.name}.png`)
      }

      expect(monitor.pageErrors).toEqual([])
      expect(monitor.consoleErrors).toEqual([])
      expect(monitor.serverErrors).toEqual([])
      monitor.stop()
    })
  }
})
