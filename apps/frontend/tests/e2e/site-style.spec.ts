import { expect, test } from '@playwright/test'
import { primeCookieConsent } from './helpers'

test.beforeEach(async ({ page }) => {
  await primeCookieConsent(page)
})

const style = () => document.documentElement.dataset.palette

test('site style · a first visit is green, a choice is kept on return', async ({ page }) => {
  await page.goto('/catalog?lang=zh')
  expect(await page.evaluate(style)).toBe('jade')
  expect(await page.evaluate(() => localStorage.getItem('palette'))).toBeNull()
  await page.getByRole('button', { name: /^外观设置/ }).click()
  await page.getByRole('menuitem', { name: /素白/ }).click()
  await expect.poll(() => page.evaluate(style)).toBe('plain')
  await page.goto('/forum')
  expect(await page.evaluate(style)).toBe('plain')
})

test('site style · a stored plain style is honoured before the page starts', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('palette', 'plain'))
  await page.route('**/src/main.tsx*', (route) => route.abort())
  await page.goto('/', { waitUntil: 'domcontentloaded' })
  expect(await page.evaluate(style)).toBe('plain')
})

for (const [name, width] of [['desktop', 1280], ['phone', 390]] as const) {
  test(`site frame · every public page opens with one board and one title on ${name}`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 })
    for (const path of ['/', '/catalog', '/catalog?track=paper&kind=serious', '/search?q=E2E', '/forum', '/issues', '/explore', '/tags', '/guide', '/about', '/status', '/levels', '/login', '/register', '/forgot-password']) {
      await page.goto(path)
      await expect(page.getByRole('banner')).toHaveCount(1)
      await expect(page.locator('.masthead')).toHaveCount(1)
      await expect(page.getByRole('heading', { level: 1 })).toHaveCount(1)
      const overflow = await page.evaluate(() => [document.documentElement, ...document.querySelectorAll('main')].some((el) => { el.scrollLeft = 99; const moved = el.scrollLeft > 0; el.scrollLeft = 0; return moved }))
      expect(overflow, path).toBe(false)
    }
  })
}

test('site response · a scope answers before its list does, and the last tap wins', async ({ page }) => {
  await page.goto('/catalog?track=paper&kind=serious&lang=zh')
  await expect(page.locator('.result-count')).toContainText('篇')
  let release!: () => void
  const gate = new Promise<void>((resolve) => { release = resolve })
  await page.route((url) => url.pathname === '/api/catalog', async (route) => { await gate; await route.continue() })
  const scope = (name: RegExp) => page.getByRole('navigation', { name: '检索范围' }).getByRole('button', { name })
  await scope(/荒诞写作/).click()
  await expect(scope(/荒诞写作/)).toHaveAttribute('aria-pressed', 'true')
  await expect(page.locator('.result-list')).toHaveAttribute('aria-busy', 'true')
  await expect(page.locator('.result-count')).toHaveText('正在更新…')
  await scope(/自由创作/).click()
  await expect(scope(/自由创作/)).toHaveAttribute('aria-pressed', 'true')
  release()
  await expect(page.locator('.result-list')).toHaveAttribute('aria-busy', 'false')
  await expect(page).toHaveURL(/track=essay/)
})
