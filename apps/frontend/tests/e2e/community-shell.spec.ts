import { expect, test } from '@playwright/test'

import { ADMIN, loginViaUi, primeCookieConsent } from './helpers'

const publicRoutes = [
  ['/guide', '指南'],
  ['/about', '关于'],
  ['/privacy', '隐私'],
] as const

test.describe('匿名访问与公开阅读', () => {
  test.beforeEach(async ({ page }) => {
    await primeCookieConsent(page)
    await page.addInitScript(() => { document.cookie = 'rubbish_region=restricted; path=/' })
  })

  test('首页对匿名访问直接展示公开内容', async ({ page }) => {
    await page.goto('/')
    await expect(page.getByRole('searchbox', { name: '检索作品' })).toBeVisible()
    await expect(page.getByRole('link', { name: '登录', exact: true })).toBeVisible()
    await expect(page.getByText('仅对注册用户开放')).toHaveCount(0)
  })

  test('受限会话恢复失败后仍可公开阅读并从页头登录', async ({ page }) => {
    await page.addInitScript(() => {
      if (!sessionStorage.getItem('rubbish-auth')) {
        sessionStorage.setItem('rubbish-auth', JSON.stringify({ state: { token: 'old-session' }, version: 0 }))
      }
    })
    let probes = 0
    await page.route('**/api/auth/me', (route) => {
      probes++
      return route.fulfill({ status: 403, json: { detail: 'region_restricted' } })
    })

    await page.goto('/?lang=en')
    await expect(page.getByTestId('problem-dialog')).toHaveCount(0)
    await expect(page.locator('body')).toBeVisible()
    await page.getByRole('link', { name: 'Sign in', exact: true }).click()
    await expect(page.locator('#username')).toBeEditable()
    expect(probes).toBeGreaterThan(0)
  })

  for (const [path, label, field] of [
    ['/login', '登录', '#username'],
    ['/register', '注册', '#email'],
  ] as const) {
    test(`旧封面的脚本停止响应时仍能进入${label}`, async ({ page }) => {
      await page.goto('/')
      const entry = page.getByRole('link', { name: label, exact: true })
      await expect(entry).toBeVisible()

      let oldDocument = true
      await page.route('**/*', (route) => {
        const request = route.request()
        if (request.isNavigationRequest()) oldDocument = false
        // Hold lazy imports from the already-open cover. A new document can load its own assets.
        if (oldDocument && request.resourceType() === 'script') return
        return route.continue()
      })
      await entry.click()
      await expect(page).toHaveURL((url) => url.pathname === path && (path !== '/login' || url.searchParams.get('redirect') === '/'))
      await expect(page.locator(field)).toBeEditable()
    })
  }

  for (const [path, heading] of [
    ['/forum', '主题论坛'],
    ['/catalog', '作品'],
  ] as const) {
    test(`${path} 对匿名访问保持公开`, async ({ page }) => {
      await page.goto(path)
      await expect(page).toHaveURL(new RegExp(`${path}$`))
      await expect(page.getByRole('heading', { name: heading, exact: true }).first()).toBeVisible()
      await expect(page.getByText('仅对注册用户开放')).toHaveCount(0)
    })
  }

  for (const [path, label] of publicRoutes) {
    test(`${label}页可匿名访问`, async ({ page }) => {
      const response = await page.goto(path)
      expect(response?.status() ?? 0).toBeLessThan(400)
      await expect(page.locator('body')).toBeVisible()
      await expect(page.getByText('仅对注册用户开放')).toHaveCount(0)
    })
  }
})

test.describe('登录后的社区壳', () => {
  test.beforeEach(async ({ page }) => {
    await loginViaUi(page, ADMIN)
  })

  test('桌面主导航保留完整入口', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 })
    await page.goto('/forum')
    const nav = page.getByRole('navigation', { name: '主导航' })
    for (const label of ['首页', '作品', '合集', '主题论坛', '我的']) {
      await expect(nav.getByText(label, { exact: true })).toBeVisible()
    }
  })

  test('移动端不再渲染底部固定导航，主入口收进左侧抽屉', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 })
    await page.goto('/forum')
    await expect(page.locator('.mobile-tab')).toHaveCount(0)

    await page.getByRole('button', { name: '打开导航' }).click()
    const nav = page.getByRole('navigation', { name: '主导航' })
    await expect(nav).toBeVisible()
    for (const label of ['首页', '作品', '合集', '论坛', '我的']) {
      await expect(nav.getByText(label, { exact: true })).toBeVisible()
    }
  })
})


test.describe('1.20.30 作品与合集', () => {
  test.beforeEach(async ({ page }) => {
    await primeCookieConsent(page)
  })

  test('合集页把卷拆平，只按合集编号顺序列出', async ({ page }) => {
    await page.goto('/issues')
    await expect(page.getByRole('heading', { name: '合集', exact: true })).toBeVisible()
    await expect(page.getByRole('tab', { name: /站方合集/ })).toHaveAttribute('aria-selected', 'true')
    await expect(page.getByRole('tab', { name: /读者书单/ })).toBeVisible()
    await expect(page.getByText(/站方按主题编的 \d+ 条阅读线/)).toBeVisible()
  })

  test('合集详情给出编号、说明与第一篇入口', async ({ page }) => {
    await page.goto('/collections/1/01')
    await expect(page.getByRole('heading', { name: '从这里读起', exact: true })).toBeVisible()
    await expect(page.getByText('合集 01', { exact: true })).toBeVisible()
    await expect(page.getByText('这一组还没有公开作品')).toBeVisible()
  })

  test('旧书单入口直接落到读者书单页签', async ({ page }) => {
    await page.goto('/library')
    await expect(page).toHaveURL(/\/issues\?tab=reader/)
    await expect(page.getByRole('tab', { name: /读者书单/ })).toHaveAttribute('aria-selected', 'true')
  })

  test('作品页手机筛选收进弹层', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 })
    await page.goto('/catalog?track=paper')
    await expect(page.getByRole('button', { name: '打开筛选' })).toBeVisible()
    await expect(page.getByRole('button', { name: '按最近更新排序' })).toBeVisible()
    await page.getByRole('button', { name: '打开筛选' }).click()
    await expect(page.getByRole('heading', { name: '筛选作品' })).toBeVisible()
    await page.getByRole('button', { name: '看结果' }).click()
    await expect(page.getByRole('heading', { name: '筛选作品' })).toHaveCount(0)
  })
})

test.describe('1.20.32 论坛、我的、动态与公开页', () => {
  test('论坛桌面是左侧分区栏，默认按最新排，主题行收紧', async ({ page }) => {
    await loginViaUi(page, ADMIN)
    const token = await page.evaluate(() => {
      const raw = sessionStorage.getItem('rubbish-auth')
      return raw ? (JSON.parse(raw) as { state?: { token?: string } }).state?.token : null
    })
    const backend = process.env.E2E_BACKEND_URL ?? 'http://localhost:8000'
    const board = await page.request.post(`${backend}/api/forum/admin/boards`, {
      headers: { Authorization: `Bearer ${token}` },
      data: { slug: 'writing', name: '写作讨论', description: '写法与材料', sort_order: 0 },
    })
    expect([201, 409]).toContain(board.status())
    for (let index = 0; index < 12; index += 1) {
      const res = await page.request.post(`${backend}/api/forum/topics`, {
        headers: { Authorization: `Bearer ${token}` },
        data: {
          title: `版面收紧验收 ${String(index + 1).padStart(2, '0')}`,
          body: '一行摘要，用来确认主题列表不靠大卡片撑高度。',
          board_slug: 'writing',
        },
      })
      expect(res.status()).toBe(201)
    }

    await page.getByRole('button', { name: '账号菜单' }).click()
    await page.getByRole('menuitem', { name: '退出登录' }).click()
    await page.waitForURL(/\/login/)
    await page.setViewportSize({ width: 1280, height: 900 })
    await page.goto('/forum')

    await expect(page.getByRole('heading', { name: '主题论坛', exact: true }).first()).toBeVisible()
    await expect(page.getByRole('navigation', { name: '论坛分区' })).toBeVisible()
    await expect(page.getByRole('button', { name: /全部分区/ })).toBeVisible()
    await expect(page.getByRole('tab', { name: '最新' })).toHaveAttribute('aria-selected', 'true')
    await expect(page.getByRole('tab', { name: '活跃' })).toBeVisible()
    await expect(page.getByText('社区热榜')).toHaveCount(0)
    const rowMetrics = await page.locator('article').evaluateAll((nodes) =>
      nodes.map((node) => {
        const rect = node.getBoundingClientRect()
        return {
          top: Math.round(rect.top),
          height: Math.round(rect.height),
          bottom: Math.round(rect.bottom),
          inView: rect.top >= 0 && rect.bottom <= window.innerHeight,
        }
      }),
    )
    const rowsInView = rowMetrics.filter((row) => row.inView).length
    expect(rowsInView).toBeGreaterThanOrEqual(10)

    const rail = page.getByRole('navigation', { name: '论坛分区' })
    const box = await rail.boundingBox()
    expect(box?.width ?? 0).toBeGreaterThan(180)
  })

  test('论坛手机分区先收起，展开后可切到后面的根分区', async ({ page }) => {
    await loginViaUi(page, ADMIN)
    const token = await page.evaluate(() => {
      const raw = sessionStorage.getItem('rubbish-auth')
      return raw ? (JSON.parse(raw) as { state?: { token?: string } }).state?.token : null
    })
    expect(token).toBeTruthy()
    const backend = process.env.E2E_BACKEND_URL ?? 'http://localhost:8000'
    for (const [index, [slug, name]] of [
      ['writing', '写作讨论'],
      ['admissions', '招生与导师'],
      ['help', '求助与反馈'],
      ['teams', '组队与协作'],
      ['notice', '站务公告'],
    ].entries()) {
      const res = await page.request.post(`${backend}/api/forum/admin/boards`, {
        headers: { Authorization: `Bearer ${token}` },
        data: { slug, name, description: `${name}分区`, sort_order: index },
      })
      expect([201, 409]).toContain(res.status())
    }

    await page.setViewportSize({ width: 390, height: 844 })
    await page.goto('/forum')
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
    await expect(page.getByRole('button', { name: '更多', exact: true })).toBeVisible()
    await page.getByRole('button', { name: '更多', exact: true }).click()
    await expect(page.getByRole('button', { name: '收起', exact: true })).toBeVisible()

    await page.getByRole('button', { name: /招生与导师/ }).click()
    await expect(page).toHaveURL(/category=admissions/)
  })

  test('我的只有四个页签，通知从右侧打开且 Esc 可关', async ({ page }) => {
    await loginViaUi(page, ADMIN)
    await page.goto('/me')

    const tabs = page.getByRole('navigation', { name: '我的功能' })
    for (const label of ['创作', '收藏', '经验', '设置']) {
      await expect(tabs.getByRole('button', { name: label, exact: true })).toBeVisible()
    }
    await expect(tabs.getByRole('button', { name: '继续写', exact: true })).toHaveCount(0)

    await page.getByRole('button', { name: '看通知', exact: true }).click()
    const dialog = page.getByRole('dialog')
    await expect(dialog).toBeVisible()
    await expect(dialog.getByRole('heading', { name: '通知', exact: true })).toBeVisible()
    const drawer = await dialog.boundingBox()
    expect(drawer?.width ?? 0).toBeLessThanOrEqual(440)
    await page.keyboard.press('Escape')
    await expect(dialog).toHaveCount(0)

    await tabs.getByRole('button', { name: '设置', exact: true }).click()
    await expect(page).toHaveURL(/tab=settings/)
  })

  test('动态桌面是三栏，手机换成热读/讨论/作者页签', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 900 })
    await page.goto('/explore')
    for (const title of ['热读', '正在讨论', '活跃作者']) {
      await expect(page.getByRole('heading', { name: title, exact: true }).first()).toBeVisible()
    }

    await page.setViewportSize({ width: 390, height: 844 })
    await page.reload()
    const tabs = page.getByRole('tablist', { name: '动态分类' })
    await expect(tabs.getByRole('tab', { name: '热读' })).toHaveAttribute('aria-selected', 'true')
    await tabs.getByRole('tab', { name: '讨论' }).click()
    await expect(page).toHaveURL(/tab=topics/)
  })

  test('指南折成三步，搜索给命中原因且不混排', async ({ page }) => {
    await page.goto('/guide')
    await expect(page.getByRole('heading', { name: '指南', exact: true })).toBeVisible()
    for (const title of ['读什么', '怎么写', '怎么聊']) {
      await expect(page.getByRole('heading', { name: title, exact: true })).toBeVisible()
    }
    await expect(page.getByText('先走一遍')).toHaveCount(0)

    await page.route('**/api/search?**', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          resources: [
            {
              id: 901,
              title: '火星写作练习',
              short_title: '火星写作练习',
              excerpt: '把一段材料写成能读下去的短文。',
              author_name: 'e2e',
              discipline: 'writing',
              cover_image: null,
              reads: 3,
              downloads: 1,
              comments: 0,
              bookmarks: 0,
              published_at: '2026-11-29T00:00:00Z',
            },
          ],
          topics: [],
          people: [],
          tags: [],
          meta: {
            query: '火星',
            kind: 'all',
            page: 1,
            page_size: 6,
            totals: { resources: 1, topics: 0, people: 0, tags: 0 },
          },
        }),
      })
    })
    await page.goto('/search?q=火星')
    await expect(page.getByRole('tab', { name: /全部/ })).toBeVisible()
    await expect(page.getByRole('tab', { name: /作品/ })).toBeVisible()
    await expect(page.getByRole('tab', { name: /主题帖/ })).toBeVisible()
    await expect(page.getByRole('tab', { name: /成员/ })).toBeVisible()
    await expect(page.getByRole('tab', { name: /标签/ })).toBeVisible()
    await expect(page.getByText('标题命中', { exact: true })).toBeVisible()
  })

  test('Header 搜索是轻量层，最近搜索能带着关键词进结果页', async ({ page }) => {
    await page.goto('/')
    await page.locator('header button[aria-label="搜索"]').filter({ visible: true }).click()
    const dialog = page.getByRole('dialog')
    await expect(dialog).toBeVisible()
    await expect(dialog.getByText('最近搜索', { exact: true })).toBeVisible()

    const input = dialog.getByPlaceholder('搜作品、主题帖、成员或标签…')
    await input.fill('写作')
    await input.press('Enter')
    await expect(page).toHaveURL(/\/search\?q=/)

    await page.locator('header button[aria-label="搜索"]').filter({ visible: true }).click()
    await expect(page.getByRole('dialog').getByRole('button', { name: /写作/ })).toBeVisible()
  })

  test('标签、状态、无障碍与隐私页都能匿名打开', async ({ page }) => {
    for (const path of ['/tags', '/status', '/accessibility', '/privacy', '/about']) {
      await page.goto(path)
      await expect(page.locator('body')).toBeVisible()
      await expect(page.getByText('页面不存在')).toHaveCount(0)
    }
    await page.goto('/status')
    await expect(page.getByText('站点服务', { exact: true })).toBeVisible()
    await expect(page.getByText('数据库连通', { exact: true })).toBeVisible()
    await expect(page.getByText('限流存储', { exact: true })).toBeVisible()
  })

  test('作者主页作品超过预览上限时能进入全部作品', async ({ page }) => {
    await page.route('**/api/users/rubbish_ai_admin/public', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          user: {
            id: 1,
            username: 'rubbish_ai_admin',
            display_name: 'Rubbish 站方',
            avatar_url: null,
            banner_url: null,
            accent_color: '#2f5d46',
            bio: '站方账号',
            affiliation: null,
            department: null,
            academic_title: null,
            research_interests: null,
            subject_disciplines: [],
            location: null,
            website: null,
            google_scholar: null,
            orcid: null,
            contact_email: null,
            created_at: null,
          },
          is_owner: false,
          following: false,
          stats: {
            works: 251,
            forum_topics: 5,
            forum_replies: 1,
            followers: 0,
            following: 0,
            badges: 5,
          },
          works: [
            {
              id: 278,
              title: '高敏感依恋模型',
              type: 'paper',
              cover_image: null,
              published_at: '2026-11-29T00:00:00Z',
              authors: ['第一作者大润发杀鱼工'],
              discipline: 'psychology',
            },
          ],
          topics: [],
          badges: [],
        }),
      })
    })
    await page.goto('/u/rubbish_ai_admin')
    const more = page.getByRole('link', { name: /还有 250 篇，查看全部/ })
    await expect(more).toBeVisible()
    await more.click()
    await expect(page).toHaveURL(/\/catalog\?owner=rubbish_ai_admin/)
    await expect(
      page.getByRole('heading', { name: '@rubbish_ai_admin 的作品' }),
    ).toBeVisible()
    await expect(page.getByText('只看 @rubbish_ai_admin 名下公开的作品')).toBeVisible()
  })
})
