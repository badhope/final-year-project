import { useEffect, useState } from 'react'
import { Link, Outlet, useLocation, useNavigate } from '@tanstack/react-router'
import { toast } from 'sonner'
import { Bell, ChevronDown, ChevronRight, LogOut, Menu, MessagesSquare, PenLine, Search, X } from 'lucide-react'
import { usePublicReadAccess } from '@/hooks/use-public-access'
import { useLogout } from '@/hooks/api/use-auth'
import { filterNav } from '@/lib/nav'
import { groupLabel, navLabel, text, useLang } from '@/lib/i18n'
import { useUnreadCount } from '@/hooks/api/use-modules'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { AppearanceMenu } from '@/components/appearance-menu'
import { LanguageButton } from '@/components/language-button'
import { BrandMark } from '@/components/common/brand-mark'
import { isQuietRoute } from '@/lib/quiet-route'
import { WriteMenu } from '@/components/layout/write-menu'
import { AmbientBackdrop } from '@/components/common/ambient-backdrop'
import { ModuleErrorBoundary } from '@/components/common/error-boundary'
import { PageTransition } from '@/components/common/page-transition'
import { CookieBanner } from '@/components/common/cookie-banner'
import { SearchOverlay } from '@/components/layout/search-overlay'
import { MOBILE_MORE, MOBILE_MORE_GROUP_ORDER, MOBILE_PRIMARY } from './mobile-nav'
import { SiteFooter } from './site-footer'

export function MobileAppShell() {
  const lang = useLang()
  const { isAuthenticated, isAdmin, user, canRead } = usePublicReadAccess()
  const navigate = useNavigate()
  const location = useLocation()
  const logoutMut = useLogout()
  const { data: unread } = useUnreadCount({ enabled: isAuthenticated })
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [searchOpen, setSearchOpen] = useState(false)
  const [openGroups, setOpenGroups] = useState<Record<string, boolean>>({})

  const primaryPaths = new Set(MOBILE_PRIMARY.map((item) => item.to))
  // 公开页是“一屏一块纸”的阅读节奏：滚动停在纸面之间，而不是停在缝隙里。
  const publicFlowPaths = new Set(['/', '/catalog', '/issues', '/tags', '/explore', '/guide', '/forum'])
  const quiet = isQuietRoute(location.pathname)
  const isPublicFlow = !quiet && publicFlowPaths.has(location.pathname)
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

  // 抽屉打开时锁住背景滚动；换页、Esc 都把它关掉。
  useEffect(() => {
    if (!drawerOpen) return
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setDrawerOpen(false)
    }
    document.addEventListener('keydown', onKey)
    const previous = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.removeEventListener('keydown', onKey)
      document.body.style.overflow = previous
    }
  }, [drawerOpen])

  useEffect(() => {
    setDrawerOpen(false)
  }, [location.pathname])

  const currentGroup = moreItems.find((item) => item.to === location.pathname)?.group
  useEffect(() => {
    if (!drawerOpen || !currentGroup) return
    setOpenGroups((groups) => (groups[currentGroup] ? groups : { ...groups, [currentGroup]: true }))
  }, [drawerOpen, currentGroup])

  if (location.pathname === '/' && !canRead) return <Outlet />

  // 认证页：不套业务外壳，只保留返回首页的品牌入口
  if (isAuthPage) {
    return (
      <div className="relative min-h-screen bg-background">
        <Link
          to="/"
          aria-label="返回 Rubbish 首页"
          className="fixed left-5 top-4 z-10 inline-flex items-center gap-2 text-sm font-semibold tracking-tight text-foreground transition-colors hover:text-primary"
        >
          <BrandMark className="h-5 w-5 text-primary" />
          <span>Rubbish</span>
          <span className="text-[11px] font-normal text-muted-foreground">返回首页</span>
        </Link>
        <div className="fixed right-4 top-3 z-10">
          <LanguageButton />
        </div>
        <CookieBanner />
        <ModuleErrorBoundary name="页面" resetKeys={[location.pathname]}>
          <PageTransition>
            <Outlet />
          </PageTransition>
        </ModuleErrorBoundary>
      </div>
    )
  }

  const isActive = (to: string) => {
    if (to === '/') return location.pathname === '/'
    // 合集、发现、标签和书单都在“作品”下面，抽屉里只高亮作品这一项。
    if (to === '/catalog') {
      return ['/catalog', '/issues', '/explore', '/tags', '/library'].some(
        (path) => location.pathname === path || location.pathname.startsWith(`${path}/`),
      )
    }
    return location.pathname === to || location.pathname.startsWith(`${to}/`)
  }

  // 手机端只有一条壳：没有底部固定栏，主入口全部收进左侧抽屉。
  return (
    <div className="flex h-[100dvh] flex-col overflow-hidden bg-background">
      {!quiet && <AmbientBackdrop />}
      <header data-quiet={quiet || undefined} className="app-header-rule sticky top-0 z-20 flex h-14 items-center justify-between border-b bg-background/95 px-5 backdrop-blur relative sm:px-6 supports-[backdrop-filter]:bg-background/60">
        <div className="flex min-w-0 items-center gap-1">
          <Button
            variant="ghost"
            size="icon"
            className="-ml-2 h-9 w-9 shrink-0"
            onClick={() => setDrawerOpen(true)}
            aria-label="打开导航"
            aria-expanded={drawerOpen}
          >
            <Menu className="h-5 w-5" />
          </Button>
          <span id="mobile-reader-slot" /><Link to="/" id="mobile-brand-link" className="flex min-w-0 items-center gap-2 font-semibold tracking-tight">
            <BrandMark className="h-5 w-5 shrink-0" />
            <span className="wordmark truncate">Rubbish</span>
          </Link>
        </div>
        <div className="flex items-center gap-1.5">
          {canRead && (isAuthenticated ? <WriteMenu /> : <Link to="/submissions/new" className="locator-submit">{lang === 'en' ? 'Submit' : '投稿'}</Link>)}
          {!isAuthenticated && (
            <Button asChild size="sm" className="h-8 px-3 text-xs">
              <Link to="/login" reloadDocument>登录</Link>
            </Button>
          )}
          {!quiet && isAuthenticated && (
            <Button variant="ghost" size="icon" className="relative h-8 w-8" asChild>
              <Link
                to="/me"
                search={{ notifications: true }}
                aria-label={unread?.unread ? `通知，${unread.unread} 条未读` : '通知'}
              >
                <Bell className="h-4 w-4" />
                {unread?.unread ? (
                  <span className="pointer-events-none absolute -right-0.5 -top-0.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-primary px-1 font-mono text-[9px] font-semibold leading-none text-primary-foreground">
                    {unread.unread > 99 ? '99+' : unread.unread}
                  </span>
                ) : null}
              </Link>
            </Button>
          )}
          {!quiet && <><Button
            variant="ghost"
            size="icon"
            className="h-8 w-8"
            onClick={() => setSearchOpen(true)}
            aria-label={text('搜索', lang)}
          >
            <Search className="h-4 w-4" />
          </Button>
          <LanguageButton />
          <AppearanceMenu /></>}
        </div>
      </header>

      <main data-scroll-restoration-id="mobile-content"
        className={cn(
          'relative z-10 min-h-0 min-w-0 flex-1 overflow-y-auto overflow-x-hidden',
          isPublicFlow && 'public-scroll-snap',
          hasOwnBottomBar
            ? 'pb-[calc(7.5rem+env(safe-area-inset-bottom))]'
            : 'pb-[calc(1.5rem+env(safe-area-inset-bottom))]',
        )}
      >
        <div className={cn('mx-auto w-full max-w-screen-sm overflow-x-clip pb-6', quiet ? 'px-4 pt-3' : 'px-5 sm:px-6 pt-4')}>
          {canRead && <CookieBanner />}
          <ModuleErrorBoundary name="页面" resetKeys={[location.pathname]}>
            <PageTransition>
              <Outlet />
            </PageTransition>
          </ModuleErrorBoundary>
          {!isAuthPage ? (
            <div className="-mx-5 mt-8 sm:-mx-6">
              <SiteFooter compact />
            </div>
          ) : null}
        </div>
      </main>

      {/* 移动端主导航：从左侧展开。主入口、写作动作与次级功能都在这里，页面底部不再放栏。 */}
      <div
        className={cn(
          'fixed inset-0 z-[60] md:hidden',
          drawerOpen ? 'visible pointer-events-auto' : 'invisible pointer-events-none',
        )}
        aria-hidden={!drawerOpen}
      >
        <button
          type="button"
          aria-label="关闭导航"
          className={cn(
            'absolute inset-0 bg-black/45 transition-opacity duration-200',
            drawerOpen ? 'opacity-100' : 'opacity-0',
          )}
          onClick={() => setDrawerOpen(false)}
        />
        <aside
          role="dialog"
          aria-modal="true"
          aria-label="全部导航"
          className={cn(
            'absolute inset-y-0 left-0 flex w-[88vw] max-w-[360px] flex-col border-r bg-background shadow-2xl transition-transform duration-200 ease-out will-change-transform',
            drawerOpen ? 'translate-x-0' : '-translate-x-2',
          )}
        >
          <div className="flex h-16 items-center justify-between border-b px-5">
            <div>
              <p className="text-base font-semibold tracking-tight">导航</p>
              <p className="mt-0.5 text-[11px] text-muted-foreground">页面不动，选完直接过去</p>
            </div>
            <Button variant="ghost" size="icon" onClick={() => setDrawerOpen(false)} aria-label="关闭导航">
              <X className="h-4 w-4" />
            </Button>
          </div>

          <div className="flex-1 overflow-y-auto px-4 py-4">
            {quiet && <div className="mb-3 flex items-center gap-3 border-b pb-3">
              <LanguageButton /><AppearanceMenu />
              <button onClick={() => { setDrawerOpen(false); setSearchOpen(true) }} aria-label={text('搜索', lang)}><Search className="size-5" /></button>
              {isAuthenticated && <Link to="/me" search={{ notifications: true }} aria-label={text('通知', lang)}><Bell className="size-5" /></Link>}
            </div>}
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

            <section className="mt-5 rounded-2xl border border-border/80 bg-muted/25 p-3">
              <p className="px-1 text-[10px] font-medium uppercase tracking-[0.22em] text-muted-foreground">
                写点什么
              </p>
              <div className="mt-2 grid gap-1">
                <Link
                  to="/submissions/new"
                  onClick={() => setDrawerOpen(false)}
                  className="flex min-h-[52px] items-center gap-3 rounded-xl px-2 transition-colors hover:bg-background"
                >
                  <PenLine className="h-[18px] w-[18px] shrink-0 text-primary" />
                  <span className="min-w-0 flex-1">
                    <span className="block text-[14px] font-medium">写作品</span>
                    <span className="mt-0.5 block text-[11px] text-muted-foreground">长文、随笔、小说</span>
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
                    <span className="block text-[14px] font-medium">发主题帖</span>
                    <span className="mt-0.5 block text-[11px] text-muted-foreground">问题、半句话、找人组队</span>
                  </span>
                  <ChevronRight className="h-4 w-4 shrink-0 text-muted-foreground" />
                </Link>
              </div>
            </section>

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
                退出登录
              </Button>
            ) : (
              <Button className="w-full" asChild>
                <Link to="/login" onClick={() => setDrawerOpen(false)}>
                  登录 / 注册
                </Link>
              </Button>
            )}
          </div>
        </aside>
      </div>
      <SearchOverlay open={searchOpen} onOpenChange={setSearchOpen} />
    </div>
  )
}
