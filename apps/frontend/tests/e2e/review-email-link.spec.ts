import { expect, test } from '@playwright/test'
import { ADMIN, dismissOnboarding, primeCookieConsent } from './helpers'

test('从旧提醒邮件进入互评工作台并在登录后保留原链接', async ({ page }) => {
  await primeCookieConsent(page)
  await page.goto('/review/assignments?status=accepted')
  const toLogin = page.getByRole('link', { name: '去登录', exact: true })
  const username = page.getByLabel('用户名或邮箱')
  await expect(toLogin.or(username)).toBeVisible()
  if (await toLogin.isVisible()) await toLogin.click()
  await username.fill(ADMIN.username)
  await page.getByLabel('密码', { exact: true }).fill(ADMIN.password)
  await page.getByRole('button', { name: '登录', exact: true }).click()
  // 旧链接 /review/assignments 现在会被前端路由映射回 /review?tab=assignments，
  // status 等原始参数继续带过去，所以断言仍是 /review 的页签形式。
  await expect(page).toHaveURL((url) => url.pathname.replace(/\/$/, '') === '/review'
    && url.searchParams.get('tab') === 'assignments' && url.searchParams.get('status') === 'accepted')
  await dismissOnboarding(page)
  await expect(page.getByRole('heading', { name: '互评工作台' })).toBeVisible()
  // The original digest has no query parameters. Already signed-in recipients go straight to the list.
  await page.goto('/review/assignments')
  await expect(page.getByRole('heading', { name: '互评工作台' })).toBeVisible()
  await expect(page).toHaveURL((url) => url.searchParams.get('tab') === 'assignments')
})
