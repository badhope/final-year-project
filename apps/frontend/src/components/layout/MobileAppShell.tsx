import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { Link, Outlet, useLocation, useNavigate } from '@tanstack/react-router'
import { toast } from 'sonner'
import {
  Bell,
  ChevronDown,
  ChevronRight,
  LayoutGrid,
  LogOut,
  Menu,
  MessagesSquare,
  PenLine,
  Search,
  Wrench,
  X,
} from 'lucide-react'
import { useHomeOpening } from '@/hooks/use-home-opening'
import { usePublicReadAccess } from '@/hooks/use-public-access'
import { useLogout } from '@/hooks/api/use-auth'
import { filterNav } from '@/lib/nav'
import { groupLabel, navLabel, text, useLang } from '@/lib/i18n'
import { useUnreadCount } from '@/hooks/api/use-modules'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { AppearanceMenu } from '@/components/appearance-menu'
import { LanguageButton } from '@/components/language-button'
import { MastheadFrame } from '@/components/layout/masthead'
import { WriteMenu } from '@/components/layout/write-menu'
import { ModuleErrorBoundary } from '@/components/common/error-boundary'
import { PageTransition } from '@/components/common/page-transition'
import { CookieBanner } from '@/components/common/cookie-banner'
import { SearchOverlay } from '@/components/layout/search-overlay'
import { PageViewTracker } from '@/components/common/page-view-tracker'
import { MOBILE_MORE, MOBILE_MORE_GROUP_ORDER, MOBILE_PRIMARY } from './mobile-nav'
import { SiteFooter } from './site-footer'

export function MobileAppShell() {
  const lang = useLang()
  const { isAuthenticated, isAdmin, user, canRead } = usePublicReadAccess()
  const navigate = useNavigate()
  const location = useLocation()
  const opening = useHomeOpening()
  const logoutMut = useLogout()
  const { data: unread } = useUnreadCount({ enabled: isAuthenticated })
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [searchOpen, setSearchOpen] = useState(false)
  const [openGroups, setOpenGroups] = useState<Record<string, boolean>>({})

  const headerRef = useRef<HTMLElement>(null)
  const mainRef = useRef<HTMLElement>(null)
  const drawerRef = useRef<HTMLElement>(null)
  const scrollMemory = useRef(new Map<string, number>())
  const activeScrollKey = useRef(location.href)

  const primaryPaths = new Set(MOBILE_PRIMARY.map((item) => item.to))
  const moreItems = filterNav(MOBILE_MORE, {
    isAuthenticated,
    isAdmin,
    roles: user?.roles ?? [],
  }).filter((item) => item.search || !primaryPaths.has(item.to))

  // 认证页（登录/注册/找回密码/验证邮箱）不展示抽屉与搜索入口。
  const isAuthPage = [
    '/login',
    '/register',
    '/forgot-password',
    '/reset-password',
    '/verify-email',
    '/restore-account',
    '/auth/oidc/callback',
  ].some((p) => location.pathname.startsWith(p))

  // 资源详情页自带底部固定操作栏（z-40），要给正文留出避让空间。
  const hasOwnBottomBar = /^\/catalog\/\d+/.test(location.pathname)

  // 抽屉打开时：锁背景滚动、把焦点关进抽屉、Esc 关闭、关闭后回到触发按钮。
  // aria-modal 只告诉读屏“后面是背景”，键盘 Tab 仍会跑到 main 里的 Cookie 条
  // 和正文；所以这里用 inert 真正把 header/main 从交互树里摘掉。
  useEffect(() => {
    if (!drawerOpen) return
    const drawer = drawerRef.current
    const header = headerRef.current
    const main = mainRef.current
    if (!drawer) return

    const previousFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null
    const openHref = window.location.href
    const previousOverflow = document.body.style.overflow
    const focusables = () =>
      Array.from(
        drawer.querySelectorAll<HTMLElement>(
          'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
        ),
      ).filter((el) => el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden')

    document.body.style.overflow = 'hidden'
    header?.setAttribute('inert', '')
    main?.setAttribute('inert', '')

    const focusFrame = requestAnimationFrame(() => {
      const target =
        drawer.querySelector<HTMLElement>('[data-drawer-initial-focus]') ?? focusables()[0]
      target?.focus({ preventScroll: true })
    })

    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.preventDefault()
        setDrawerOpen(false)
        return
      }
      if (event.key !== 'Tab') return
      const items = focusables()
      if (items.length === 0) {
        event.preventDefault()
        return
      }
      const first = items[0]!
      const last = items[items.length - 1]!
      const active = document.activeElement
      if (!drawer.contains(active)) {
        event.preventDefault()
        ;(event.shiftKey ? last : first).focus()
        return
      }
      if (event.shiftKey && active === first) {
        event.preventDefault()
        last.focus()
      } else if (!event.shiftKey && active === last) {
        event.preventDefault()
        first.focus()
      }
    }
    document.addEventListener('keydown', onKey)

    return () => {
      cancelAnimationFrame(focusFrame)
      document.removeEventListener('keydown', onKey)
      document.body.style.overflow = previousOverflow
      header?.removeAttribute('inert')
      main?.removeAttribute('inert')
      // 点链接换页时不要在页面已经切走后把焦点硬塞回旧元素；
      // 只有仍停在同一页、且焦点没有被新弹窗接管时才恢复。
      const active = document.activeElement
      const focusTakenOver = active instanceof HTMLElement && active !== document.body && !drawer.contains(active)
      if (window.location.href === openHref && !focusTakenOver && previousFocus?.isConnected && previousFocus.getClientRects().length > 0) {
        previousFocus.focus({ preventScroll: true })
      }
    }
  }, [drawerOpen])

  useEffect(() => {
    setDrawerOpen(false)
  }, [location.pathname])

  // 手机端滚动发生在这条 main 里，路由切换时浏览器不会自动回到页首：
  // 从长页点进另一页会落在那页的中段。记住每个地址的阅读位置，新页面从
  // 顶部开始，返回已读过的页面时回到原处。
  useEffect(() => {
    const el = mainRef.current
    if (!el) return
    const save = () => scrollMemory.current.set(activeScrollKey.current, el.scrollTop)
    el.addEventListener('scroll', save, { passive: true })
    return () => el.removeEventListener('scroll', save)
  }, [])

  useLayoutEffect(() => {
    const el = mainRef.current
    if (!el) return
    activeScrollKey.current = location.href
    const target = scrollMemory.current.get(location.href) ?? 0
    let stopped = false
    let raf = 0
    const stop = () => { stopped = true }
    // 路由自己的滚动恢复会先按旧位置写入、页面数据再长高；这里在首屏
    // 加载的 1 秒内守住目标位置，用户一碰屏幕就立刻让出控制权。
    el.addEventListener('touchstart', stop, { passive: true, once: true })
    el.addEventListener('wheel', stop, { passive: true, once: true })
    const startedAt = performance.now()
    const apply = () => {
      if (stopped) return
      el.scrollTop = target
      if (performance.now() - startedAt < 1000) raf = requestAnimationFrame(apply)
    }
    raf = requestAnimationFrame(apply)
    return () => {
      stopped = true
      cancelAnimationFrame(raf)
      el.removeEventListener('touchstart', stop)
      el.removeEventListener('wheel', stop)
    }
  }, [location.href])

  const currentGroup = moreItems.find((item) => item.to === location.pathname)?.group
  useEffect(() => {
    if (!drawerOpen || !currentGroup) return
    setOpenGroups((groups) => (groups[currentGroup] ? groups : { ...groups, [currentGroup]: true }))
  }, [drawerOpen, currentGroup])

  if (location.pathname === '/' && !canRead) return <Outlet />

  const isActive = (to: string) => {
    if (to === '/') return location.pathname === '/'
    // 合集、发现、标签和书单都在“作品”下面，抽屉里只高亮作品这一项。
    if (to === '/catalog') {
      return ['/catalog', '/issues', '/explore', '/tags'].some(
        (path) => location.pathname === path || location.pathname.startsWith(`${path}/`),
      )
    }
    return location.pathname === to || location.pathname.startsWith(`${to}/`)
  }

  // 手机端只有一条壳：没有底部固定栏，主入口全部收进抽屉。
  return (
    <div className="flex h-[100dvh] flex-col overflow-hidden bg-background">
      {!opening && <header ref={headerRef} className="site-bar board shrink-0">
        <div className="site-bar-in">
          <span className="flex min-w-0 items-center"><span id="mobile-reader-slot" /><Link to="/" id="mobile-brand-link" className="site-brand" aria-label={lang === 'en' ? 'Rubbish home' : 'Rubbish 首页'}>
            <span className="wordmark">Rubbish</span>
          </Link></span>
          <div className="site-tools">
            {isAuthPage ? <LanguageButton /> : canRead && (isAuthenticated ? <WriteMenu /> : <Link to="/submissions/new" className="site-submit">{lang === 'en' ? 'Submit' : '投稿'}</Link>)}
            {canRead && !isAuthPage && (
              <Button
                variant="ghost"
                size="icon"
                className="site-search h-11 w-11 shrink-0"
                onClick={() => setSearchOpen(true)}
                aria-label={text('搜索', lang)}
              >
                <Search className="size-5" />
              </Button>
            )}
            {!isAuthenticated && !isAuthPage && (
              <Button asChild size="sm" className="h-9 px-3">
                <Link to="/login" reloadDocument>{text('登录', lang)}</Link>
              </Button>
            )}
            {!isAuthPage && <Button
              variant="ghost"
              size="icon"
              className="relative h-11 w-11 shrink-0"
              onClick={() => setDrawerOpen(true)}
              aria-label={text('打开导航', lang)}
              aria-expanded={drawerOpen}
              aria-controls="mobile-navigation-drawer"
            >
              <Menu className="size-5" />
              {isAuthenticated && unread?.unread ? <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-[var(--pad)]" aria-hidden="true" /> : null}
            </Button>}
          </div>
        </div>
      </header>}

      <main ref={mainRef} data-scroll-restoration-id="mobile-content"
        className={cn(
          'relative min-h-0 min-w-0 flex-1 overflow-y-auto overflow-x-hidden [overflow-anchor:none]',
          hasOwnBottomBar && 'pb-[calc(3.5rem+env(safe-area-inset-bottom))]',
        )}
      >
        {(canRead || isAuthPage) && <CookieBanner />}
        <MastheadFrame className={isAuthPage ? undefined : 'site-page'}>
          <ModuleErrorBoundary name="页面" resetKeys={[location.pathname]}>
            <PageTransition>
              <Outlet />
            </PageTransition>
          </ModuleErrorBoundary>
        </MastheadFrame>
        {!isAuthPage && !opening && <SiteFooter compact />}
      </main>

      {/* 移动端主导航：从菜单按钮那一侧展开。主入口、写作动作与次级功能都在这里，页面底部不再放栏。 */}
      <div
        className={cn(
          'fixed inset-0 z-[60] md:hidden',
          drawerOpen ? 'visible pointer-events-auto' : 'invisible pointer-events-none',
        )}
        aria-hidden={!drawerOpen}
      >
        <button
          type="button"
          aria-label={text('关闭导航', lang)}
          className={cn(
            'absolute inset-0 bg-black/45 transition-opacity duration-200',
            drawerOpen ? 'opacity-100' : 'opacity-0',
          )}
          onClick={() => setDrawerOpen(false)}
        />
        <aside
          ref={drawerRef}
          id="mobile-navigation-drawer"
          role="dialog"
          aria-modal="true"
          aria-label={text('全部导航', lang)}
          className={cn(
            'absolute inset-y-0 right-0 flex w-[88vw] max-w-[360px] flex-col border-l bg-background transition-transform duration-200 ease-out will-change-transform',
            drawerOpen ? 'translate-x-0' : 'translate-x-full',
          )}
        >
          <div className="flex h-16 items-center justify-between border-b px-5">
            <div>
              <p className="text-base font-semibold tracking-tight">{text('导航', lang)}</p>
              <p className="mt-0.5 text-[11px] text-muted-foreground">{text('页面不动，选完直接过去', lang)}</p>
            </div>
            <Button
              variant="ghost"
              size="icon"
              onClick={() => setDrawerOpen(false)}
              aria-label={text('关闭导航', lang)}
              data-drawer-initial-focus
            >
              <X className="h-4 w-4" />
            </Button>
          </div>

          {/* pb-28 给底部固定区留位：不加的话最后一个分组会被「全部功能 / 登录」压住，看起来像没写完。 */}
          <div className="flex-1 overflow-y-auto px-4 pb-28 pt-4">
            <div className="mb-3 flex items-center gap-3 border-b pb-3">
              <LanguageButton /><AppearanceMenu align="start" />
              <button onClick={() => { setDrawerOpen(false); setSearchOpen(true) }} aria-label={text('搜索', lang)}><Search className="size-5" /></button>
              {isAuthenticated && (
                <Link
                  to="/me"
                  search={{ notifications: true }}
                  aria-label={unread?.unread ? `通知，${unread.unread} 条未读` : text('通知', lang)}
                  onClick={() => setDrawerOpen(false)}
                >
                  <Bell className="size-5" />
                </Link>
              )}
            </div>
            <nav aria-label="主导航" className="space-y-1">
              {MOBILE_PRIMARY.map((item) => {
                const Icon = item.icon
                const active = isActive(item.to)
                return (
                  <Link
                    key={item.to}
                    to={item.to}
                    onClick={() => setDrawerOpen(false)}
                    data-active={active ? 'true' : 'false'}
                    aria-current={active ? 'page' : undefined}
                    className={cn(
                      'flex min-h-[52px] items-center gap-3 rounded-xl px-3 text-[15px] font-medium transition-colors',
                      active
                        ? 'bg-accent text-accent-foreground'
                        : 'text-foreground hover:bg-accent/60',
                    )}
                  >
                    <Icon className="h-[18px] w-[18px] shrink-0 text-primary" />
                    <span className="truncate">{navLabel(item.to, item.label, lang)}</span>
                    {item.to === '/me' && (unread?.unread ?? 0) > 0 ? (
                      <span className="ml-auto rounded-full bg-destructive/10 px-2 py-0.5 font-mono text-[11px] text-destructive">
                        {unread?.unread}
                      </span>
                    ) : null}
                  </Link>
                )
              })}
            </nav>

            <section className="mt-5 rounded-lg border border-border/80 bg-muted/25 p-3">
              <p className="px-1 text-[10px] font-medium text-muted-foreground">
                {text('写点什么', lang)}
              </p>
              <div className="mt-2 grid gap-1">
                <Link
                  to="/submissions/new"
                  onClick={() => setDrawerOpen(false)}
                  className="flex min-h-[52px] items-center gap-3 rounded-xl px-2 transition-colors hover:bg-background"
                >
                  <PenLine className="h-[18px] w-[18px] shrink-0 text-primary" />
                  <span className="min-w-0 flex-1">
                    <span className="block text-[14px] font-medium">{text('写作品', lang)}</span>
                    <span className="mt-0.5 block text-[11px] text-muted-foreground">{text('长文、随笔、小说', lang)}</span>
                  </span>
                  <ChevronRight className="h-4 w-4 shrink-0 text-muted-foreground" />
                </Link>
                <Link
                  to="/forum"
                  search={{ compose: 1 }}
                  onClick={() => setDrawerOpen(false)}
                  className="flex min-h-[52px] items-center gap-3 rounded-xl px-2 transition-colors hover:bg-background"
                >
                  <MessagesSquare className="h-[18px] w-[18px] shrink-0 text-primary" />
                  <span className="min-w-0 flex-1">
                    <span className="block text-[14px] font-medium">{text('发主题帖', lang)}</span>
                    <span className="mt-0.5 block text-[11px] text-muted-foreground">{text('问题、半句话、找人组队', lang)}</span>
                  </span>
                  <ChevronRight className="h-4 w-4 shrink-0 text-muted-foreground" />
                </Link>
              </div>
            </section>

            {/* 工具库此前只藏在「浏览」折叠组里，手机上要滚两屏才看见。 */}
            <Link
              to="/toolbox"
              onClick={() => setDrawerOpen(false)}
              className="mt-3 flex min-h-[56px] items-center gap-3 rounded-lg border border-border/80 bg-muted/25 px-3 transition-colors hover:bg-background"
            >
              <Wrench className="h-[18px] w-[18px] shrink-0 text-primary" />
              <span className="min-w-0 flex-1">
                <span className="block text-[14px] font-medium">{text('工具库', lang)}</span>
                <span className="mt-0.5 block text-[11px] text-muted-foreground">
                  {text('找文献、写作、数据、课程', lang)}
                </span>
              </span>
              <ChevronRight className="h-4 w-4 shrink-0 text-muted-foreground" />
            </Link>

            <div className="mt-4">
              {MOBILE_MORE_GROUP_ORDER.map((group) => {
                const items = moreItems.filter((item) => item.group === group)
                if (items.length === 0) return null
                const open = Boolean(openGroups[group])
                return (
                  <section key={group} className="border-b last:border-b-0">
                    <button
                      type="button"
                      onClick={() =>
                        setOpenGroups((current) => ({ ...current, [group]: !current[group] }))
                      }
                      aria-expanded={open}
                      className="flex min-h-[48px] w-full items-center justify-between gap-3 py-2 text-left"
                    >
                      <span className="flex items-center gap-2 text-[13px] font-medium text-muted-foreground">
                        {groupLabel(group, lang)}
                        <span className="rounded-full border px-1.5 py-0.5 font-mono text-[10px] font-normal text-muted-foreground/80">
                          {items.length}
                        </span>
                      </span>
                      <ChevronDown
                        className={cn(
                          'h-4 w-4 text-muted-foreground transition-transform',
                          open && 'rotate-180',
                        )}
                      />
                    </button>
                    {open ? (
                      <div className="pb-3">
                        {items.map((item) => {
                          const Icon = item.icon
                          const active = location.pathname === item.to
                          return (
                            <Link
                              key={`${item.to}-${item.label}`}
                              to={item.to}
                              search={item.search}
                              onClick={() => setDrawerOpen(false)}
                              data-active={active ? 'true' : 'false'}
                              className={cn(
                                'flex min-h-[46px] items-center gap-3 rounded-lg px-3 py-2 text-[14px] transition-colors',
                                active
                                  ? 'bg-accent text-accent-foreground'
                                  : 'text-muted-foreground hover:bg-accent/60 hover:text-foreground',
                              )}
                            >
                              <Icon className="h-4 w-4 shrink-0" />
                              <span className="truncate">{navLabel(item.to, item.label, lang)}</span>
                            </Link>
                          )
                        })}
                      </div>
                    ) : null}
                  </section>
                )
              })}
            </div>
          </div>

          <div className="border-t px-4 pb-[calc(1rem+env(safe-area-inset-bottom))] pt-4">
            <Link
              to="/more"
              onClick={() => setDrawerOpen(false)}
              className="mb-3 flex min-h-[44px] items-center justify-center gap-1.5 rounded-lg border border-dashed text-[13px] text-muted-foreground transition-colors hover:border-primary/40 hover:text-foreground"
            >
              <LayoutGrid className="h-3.5 w-3.5" />
              {text('全部功能', lang)}
            </Link>
            {isAuthenticated ? (
              <Button
                variant="outline"
                className="w-full text-muted-foreground"
                disabled={logoutMut.isPending}
                onClick={() => {
                  setDrawerOpen(false)
                  void logoutMut.mutateAsync().then(
                    () => {
                      toast.success('已退出登录')
                      void navigate({ to: '/' })
                    },
                    () => toast.error('退出没成功，过一会儿再试'),
                  )
                }}
              >
                <LogOut className="mr-2 h-4 w-4" />
                {text('退出登录', lang)}
              </Button>
            ) : (
              <Button className="w-full" asChild>
                <Link to="/login" onClick={() => setDrawerOpen(false)}>
                  {text('登录 / 注册', lang)}
                </Link>
              </Button>
            )}
          </div>
        </aside>
      </div>
      <SearchOverlay open={searchOpen} onOpenChange={setSearchOpen} />
      {/* 手机端此前没有任何访问打点：tracker 只挂在桌面壳上。
          统计与「最近打开」都靠它，这里补上，口径与桌面一致。 */}
      <PageViewTracker />
    </div>
  )
}
