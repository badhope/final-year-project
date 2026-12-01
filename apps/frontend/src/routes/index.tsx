import { useState } from 'react'
import { createFileRoute, Link } from '@tanstack/react-router'
import { useQuery } from '@tanstack/react-query'
import {
  ArrowRight,
  ChevronRight,
  LogIn,
  PenLine,
  Search,
} from 'lucide-react'
import { api } from '@/lib/api'
import { useAuth } from '@/hooks/use-auth'
import { usePublicReadAccess } from '@/hooks/use-public-access'
import { useEditorialPicks } from '@/hooks/api/use-modules'
import { useFirstLines } from '@/hooks/api/use-first-lines'
import { FirstLinesIndex } from '@/components/discovery/first-lines-index'
import { formatAuthors } from '@/lib/utils'
import { readAccessRegion } from '@/lib/access'
import { navLabel, text, useLang } from '@/lib/i18n'
import { AnnouncementChip, AnnouncementDialog, useAnnouncementPortal } from '@/components/common/announcement-dialog'
import { AppearanceMenu } from '@/components/appearance-menu'
import { PublicAboutMenu } from '@/components/layout/public-about-menu'
import { SearchOverlay } from '@/components/layout/search-overlay'
import { LanguageButton } from '@/components/language-button'
import { WriteMenu } from '@/components/layout/write-menu'
import { ArticleCover } from '@/components/common/article-cover'
import { SectionHeading } from '@/components/common/section-heading'
import { BrandMark } from '@/components/common/brand-mark'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { CountUp } from '@/components/motion/count-up'
import { TypewriterText } from '@/components/motion/typewriter-text'
import { Reveal } from '@/components/motion/reveal'

export const Route = createFileRoute('/')({
  component: HomePage,
})

interface HomeTopic {
  id: number
  title: string
  board_name: string | null
  reply_count: number
  last_reply_at: string | null
  created_at: string
  author: { display_name?: string | null; username: string } | null
}

const PRIMARY_NAV = [
  ['/', '首页'],
  ['/catalog', '作品'],
  ['/issues', '合集'],
  ['/forum', '主题论坛'],
  ['/me', '我的'],
] as const

function displayTitle(resource: { short_title?: string | null; title: string }): string {
  return resource.short_title?.trim() || resource.title
}

function displayDate(iso: string | null | undefined): string {
  if (!iso) return ''
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return ''
  return new Intl.DateTimeFormat('zh-CN', { month: 'short', day: 'numeric' }).format(d)
}

const SITE_QQ_GROUP = '1084870548'

function GuestCover() {
  const overseas = readAccessRegion() === 'overseas'
  const lang = useLang()
  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden bg-background px-5 py-16">
      <div className="absolute right-3 top-3 z-20">
        <LanguageButton />
      </div>
      <div className="pointer-events-none absolute inset-0 opacity-70" aria-hidden>
        <div className="absolute -left-24 top-16 h-56 w-56 rounded-full border border-border/60" />
        <div className="absolute -right-20 bottom-10 h-64 w-64 rounded-full border border-dashed border-border/70" />
      </div>

      <main className="relative z-10 flex w-full max-w-md flex-col items-center text-center">
        <Link to="/" aria-label="Rubbish 首页" className="transition-opacity hover:opacity-80">
          <BrandMark decorative className="h-24 w-24 sm:h-28 sm:w-28" />
        </Link>
        <p className="mt-7 text-[10px] uppercase tracking-[0.34em] text-primary">
          Rubbish
        </p>
        <h1
          className={
            lang === 'en'
              ? 'mt-3 font-serif text-[1.5rem] leading-[1.2] tracking-tight sm:text-[2.15rem]'
              : 'mt-3 font-serif text-4xl leading-none tracking-tight sm:text-5xl'
          }
        >
          {overseas ? (
            lang === 'en' ? (
              <>
                <span className="block">Writing and the Forum</span>
                <span className="block">Open to readers</span>
                <span className="block">outside mainland China</span>
              </>
            ) : (
              <>
                <span className="block">文章与主题论坛</span>
                <span className="block">对境外读者开放</span>
              </>
            )
          ) : (
            lang === 'en' ? 'Members only' : '仅对注册用户开放'
          )}
        </h1>
        <p className="mt-4 text-sm leading-7 text-muted-foreground">
          {overseas
            ? '无需注册即可阅读文章和主题论坛；写作、回复与账号功能需要邀请注册。'
            : '登录后可以阅读、写作，并参与站内讨论。'}
        </p>

        {overseas ? (
          <div className="mt-7 grid w-full gap-3 sm:grid-cols-2">
            <Button asChild size="lg" className="h-11 w-full px-6">
              <Link to="/catalog">
                读文章
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
            <Button asChild size="lg" variant="outline" className="h-11 w-full px-6">
              <Link to="/forum">
                逛主题论坛
                <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
          </div>
        ) : null}

        <div className="mt-7 flex w-full flex-wrap items-center justify-center gap-3">
          {/* An open cover can outlive a deployment. Load the current document for account entry. */}
          <Button asChild size={overseas ? 'default' : 'lg'} variant={overseas ? 'ghost' : 'default'} className={overseas ? 'h-9 px-4' : 'h-11 min-w-32 px-6'}>
            <Link to="/login" reloadDocument>
              <LogIn className="h-4 w-4" />
              登录
            </Link>
          </Button>
          <Button asChild size={overseas ? 'default' : 'lg'} variant="outline" className={overseas ? 'h-9 px-4' : 'h-11 min-w-32 px-6'}>
            <Link to="/register" reloadDocument>
              注册
              <ArrowRight className="h-4 w-4" />
            </Link>
          </Button>
        </div>

        <div className="mt-10 w-full border-t border-border/70 pt-6">
          <p className="text-xs leading-6 text-muted-foreground">
            没有账号，或访问不了？加入读者群完成认证。
          </p>
          <p className="mt-2 font-mono text-lg font-semibold tracking-[0.08em] text-foreground">
            QQ 群 {SITE_QQ_GROUP}
          </p>
        </div>
      </main>
    </div>
  )
}

function HomePage() {
  const { isAuthenticated, capabilities, canRead, wallKnown } = usePublicReadAccess()

  if (isAuthenticated) return <MemberHome />
  if (!wallKnown && capabilities.isLoading) return <HomeOpening />
  if (!canRead) return <GuestCover />
  return <MemberHome publicViewer />
}

function HomeOpening() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-background" aria-busy="true">
      <div className="flex flex-col items-center gap-4 text-muted-foreground">
        <BrandMark decorative className="h-12 w-12 animate-pulse" />
        <span className="text-xs tracking-[0.24em] uppercase">Rubbish</span>
      </div>
    </div>
  )
}

function MemberHome({ publicViewer = false }: { publicViewer?: boolean }) {
  const [searchOpen, setSearchOpen] = useState(false)
  const lang = useLang()
  const { isAuthenticated } = useAuth()
  const notice = useAnnouncementPortal()
  const editorialQuery = useEditorialPicks(4)
  const firstLinesQ = useFirstLines(3)
  const forumQ = useQuery({
    queryKey: ['home', 'forum-latest'],
    queryFn: async () =>
      (
        await api.get('/forum/topics', {
          params: { page: 1, page_size: 4, sort: 'latest' },
        })
      ).data,
  })

  // 编辑精选只在真的有精选时出现；没有精选的日子不摆一个“正在整理”的空架子。
  const picks = editorialQuery.data?.data ?? []
  const featured = picks[0]
  const sidePicks = picks.slice(1, 4)
  const topics: HomeTopic[] = forumQ.data?.data ?? []

  return (
    <div className="min-h-screen bg-background text-foreground">
      {notice.announcement && (
        <AnnouncementDialog
          announcement={notice.announcement}
          open={notice.open}
          onOpenChange={notice.onOpenChange}
        />
      )}

      <header className="sticky top-0 z-40 hidden border-b border-border/70 bg-background/90 backdrop-blur md:block">
        <div className="mx-auto flex w-full max-w-[1280px] items-center justify-between gap-3 px-5 py-3 sm:px-8">
          <Link to="/" aria-label="Rubbish 首页" className="flex min-w-0 items-center gap-2">
            <BrandMark decorative className="h-6 w-6" />
            <span className="flex flex-col leading-none">
              <span className="hidden font-serif text-base font-semibold tracking-tight sm:inline">Rubbish</span>
              <span className="mt-0.5 hidden text-[9px] tracking-[0.18em] text-muted-foreground lg:block">
                公开写作与讨论
              </span>
            </span>
          </Link>

          <nav className="hidden items-center gap-3 text-sm md:flex" aria-label="主导航">
            {PRIMARY_NAV.map(([to, label]) => (
              <Link key={to} to={to} className="text-muted-foreground transition-colors hover:text-foreground">
                {navLabel(to, label, lang)}
              </Link>
            ))}
          </nav>

          <div className="flex items-center gap-1.5">
            <Button
              variant="ghost"
              size="icon"
              className="h-8 w-8"
              onClick={() => setSearchOpen(true)}
              aria-label={text('搜索', lang)}
            >
              <Search className="h-4 w-4" />
            </Button>
            <span className="hidden sm:inline-flex">
              <AnnouncementChip
                announcement={notice.announcement}
                seen={notice.seen}
                onOpen={() => notice.setOpen(true)}
              />
            </span>
            <LanguageButton />
            <AppearanceMenu />
            <PublicAboutMenu />
            {isAuthenticated ? (
              <WriteMenu className="hidden sm:inline-flex" />
            ) : (
              <>
                <Button asChild variant="ghost" size="sm" className="px-2 sm:hidden">
                  <Link to="/login" reloadDocument>
                    登录
                  </Link>
                </Button>
                <div className="hidden items-center gap-1.5 sm:flex">
                  <Button asChild variant="ghost" size="sm">
                    <Link to="/login" reloadDocument>
                      登录
                    </Link>
                  </Button>
                  <Button asChild size="sm">
                    <Link to="/register" reloadDocument>
                      注册
                    </Link>
                  </Button>
                </div>
              </>
            )}
          </div>
        </div>
      </header>

      <div className="overflow-x-clip">
        {/* 刊头：先让标题和核心口号站住，再往下展开“读—选—聊”。 */}
        <section className="relative overflow-hidden border-b border-border/70">
          <div className="pointer-events-none absolute inset-0 opacity-60" aria-hidden>
            <div className="absolute -left-28 top-20 h-64 w-64 rounded-full border border-border/60" />
            <div className="absolute -right-24 -bottom-10 h-72 w-72 rounded-full border border-dashed border-border/70" />
            <div className="absolute right-[18%] top-10 hidden h-32 w-32 rounded-full bg-primary/[0.035] lg:block" />
          </div>
          <div className="home-masthead-inner relative mx-auto w-full max-w-[1280px] px-5 pt-7 pb-10 sm:px-8 sm:pt-11 sm:pb-14 lg:pt-14 lg:pb-16">
            <div className="hidden items-center justify-between gap-4 border-b border-border/60 pb-3 text-[10px] uppercase tracking-[0.28em] text-primary sm:flex">
              <span className="inline-flex min-w-0 items-center gap-2">
                <BrandMark decorative className="h-4 w-4 shrink-0" />
                <span className="truncate"><TypewriterText text="公开写作与讨论社区" speed={46} /></span>
              </span>
              <span className="hidden shrink-0 tracking-[0.18em] text-muted-foreground sm:inline">
                {firstLinesQ.data?.total_works ? (
                  <span className="inline-flex items-center gap-1">
                    桌上 <CountUp value={firstLinesQ.data.total_works} /> 篇
                  </span>
                ) : '一张公开的桌子'}
              </span>
            </div>

            <Reveal asChild direction="left">
              <h1 className="mt-5 font-serif text-[3.75rem] leading-[0.82] tracking-[-0.055em] sm:mt-7 sm:text-[6rem] lg:mt-8 lg:text-[8.5rem]">
                Rubbish
              </h1>
            </Reveal>

            <div className="mt-6 flex flex-wrap items-center gap-4 border-t border-border/60 pt-5 sm:mt-8 sm:flex-nowrap sm:items-end sm:justify-between lg:mt-9">
              <Reveal asChild delay={90}>
                <p className="min-w-0 max-w-3xl text-balance font-serif text-[1.18rem] leading-[1.55] text-foreground sm:text-[1.6rem] lg:text-[1.95rem]">
                  长文在作品，半句话在主题论坛。
                </p>
              </Reveal>
              <Reveal direction="right" delay={160} className="flex shrink-0 flex-wrap items-center gap-3 sm:justify-end">
                <Button asChild size="sm" className="h-10 px-4 sm:h-11 sm:px-5">
                  <Link to="/submissions/new">
                    <PenLine className="h-4 w-4" />
                    {publicViewer ? '登录后开写' : '我也写一篇'}
                  </Link>
                </Button>
                <Link to="/catalog" className="inline-flex min-h-10 items-center gap-1 text-sm text-muted-foreground transition-colors hover:text-primary">
                  先读几篇 <ChevronRight className="h-4 w-4" />
                </Link>
              </Reveal>
            </div>
          </div>
        </section>

        {/* 模块从刊头之后才开始：标题、读、选、聊各有自己的边界。 */}
        <div className="mx-auto w-full max-w-[1280px] px-5 py-8 sm:px-8 sm:py-10 lg:py-12">
          <div className="public-flow space-y-5 sm:space-y-7">
            <section className="public-module p-5 sm:p-7 lg:p-8">
              {firstLinesQ.isLoading ? (
                <div className="space-y-6" aria-busy="true" aria-label="首句索引加载中">
                  <Skeleton className="h-8 w-2/3" />
                  {[0, 1, 2].map((i) => (
                    <Skeleton key={i} className="h-20 w-full" />
                  ))}
                </div>
              ) : (
                <FirstLinesIndex
                  items={firstLinesQ.data?.data ?? []}
                  from={publicViewer ? null : 'home'}
                  variant={publicViewer ? 'cover' : 'home'}
                  totalWorks={firstLinesQ.data?.total_works ?? 0}
                  showsOpenings={firstLinesQ.data?.shows_openings ?? false}
                  threadCount={forumQ.data?.meta?.total ?? topics.length}
                />
              )}
            </section>

            {featured ? (
              <section className="public-module p-5 sm:p-7 lg:p-8">
                <SectionHeading
                  index="02"
                  eyebrow="编辑精选"
                  title="编辑挑的"
                  action={
                    <Link
                      to="/catalog"
                      className="inline-flex min-h-9 items-center gap-1 text-[13px] text-muted-foreground transition-colors hover:text-primary"
                    >
                      全部作品 <ChevronRight className="h-4 w-4" />
                    </Link>
                  }
                />
                <div className="mt-7 grid gap-7 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,0.75fr)] lg:gap-10">
                  <Reveal asChild direction="left">
                    <Link
                      to="/catalog/$resourceId"
                      params={{ resourceId: String(featured.id) }}
                      className="group grid gap-5 sm:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)] sm:items-center"
                    >
                      <ArticleCover resource={featured} aspect="aspect-[4/3]" showDiscipline={false} />
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2 text-[11px] uppercase tracking-[0.14em] text-muted-foreground">
                          <span>{featured.discipline || '跨领域'}</span>
                          <span aria-hidden>·</span>
                          <span>{displayDate(featured.created_at)}</span>
                        </div>
                        <h3 className="mt-3 font-serif text-[1.75rem] leading-[1.25] tracking-[-0.02em] group-hover:text-primary sm:text-[2rem]">
                          {displayTitle(featured)}
                        </h3>
                        {featured.editor_note ? (
                          <p className="mt-3 border-l-2 border-primary/40 pl-3 text-[14px] leading-7 text-muted-foreground">
                            {featured.editor_note}
                          </p>
                        ) : null}
                        <p className="mt-3 line-clamp-3 text-[15px] leading-7 text-muted-foreground">
                          {featured.abstract}
                        </p>
                        <p className="mt-4 text-[13px] text-foreground/70">{formatAuthors(featured.authors, 3)}</p>
                      </div>
                    </Link>
                  </Reveal>
                  {sidePicks.length > 0 ? (
                    <div className="divide-y border-t lg:border-l lg:border-t-0 lg:pl-8">
                      {sidePicks.map((item, index) => (
                        <Reveal asChild key={item.id} direction="right" delay={80 + index * 80}>
                          <Link
                            to="/catalog/$resourceId"
                            params={{ resourceId: String(item.id) }}
                            className="group flex gap-3 py-5 first:pt-0 last:pb-0 lg:first:pt-0"
                          >
                            <ArticleCover resource={item} aspect="aspect-square" showDiscipline={false} className="w-16 shrink-0" />
                            <span className="min-w-0">
                              <span className="block text-[16px] font-semibold leading-6 group-hover:text-primary">
                                {displayTitle(item)}
                              </span>
                              <span className="mt-1.5 line-clamp-1 text-[12.5px] leading-5 text-muted-foreground">
                                {item.discipline || '跨领域'} · {item.editor_note || '站内精选'}
                              </span>
                            </span>
                          </Link>
                        </Reveal>
                      ))}
                    </div>
                  ) : null}
                </div>
              </section>
            ) : null}

            <section className="public-module p-5 sm:p-7 lg:p-8">
              <SectionHeading
                index="03"
                eyebrow="主题论坛"
                title="正在发生的讨论"
                action={
                  <Link
                    to="/forum"
                    className="inline-flex min-h-9 items-center gap-1 text-[13px] text-muted-foreground transition-colors hover:text-primary"
                  >
                    去主题论坛 <ChevronRight className="h-4 w-4" />
                  </Link>
                }
              />
              {forumQ.isLoading ? (
                <div className="mt-5 space-y-2">{[0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-14 w-full" />)}</div>
              ) : topics.length > 0 ? (
                <div className="mt-2 divide-y">
                  {topics.map((topic, index) => (
                    <Reveal asChild key={topic.id} direction={index % 2 === 0 ? 'left' : 'right'} delay={index * 75}>
                      <Link
                        to="/forum/$topicId"
                        params={{ topicId: String(topic.id) }}
                        className="group flex items-start justify-between gap-4 rounded-lg px-2 py-4 transition-colors hover:bg-muted/40"
                      >
                        <span className="min-w-0">
                          <span className="block text-[15px] font-semibold leading-6 group-hover:text-primary">{topic.title}</span>
                          <span className="mt-1.5 block text-[12px] leading-5 text-muted-foreground">
                            {topic.board_name || '讨论'} · {topic.author?.display_name || topic.author?.username || '匿名'} · {displayDate(topic.last_reply_at || topic.created_at)}
                          </span>
                        </span>
                        <span className="shrink-0 pt-0.5 font-mono text-[12px] text-muted-foreground"><CountUp value={topic.reply_count} /> 回复</span>
                      </Link>
                    </Reveal>
                  ))}
                </div>
              ) : (
                <p className="mt-5 border-y border-dashed py-8 text-[14px] leading-6 text-muted-foreground">
                  主题论坛还空着。下面的问题，正好可以拿去开场。
                </p>
              )}

              <Reveal className="mt-5 flex flex-col gap-3 border-t pt-5 sm:flex-row sm:items-end sm:justify-between">
                <div className="min-w-0">
                  <p className="text-[10px] uppercase tracking-[0.28em] text-primary"><TypewriterText text="本周写什么" speed={65} /></p>
                  <p className="mt-1.5 font-serif text-lg leading-snug sm:text-xl">你最近一次推翻重写，是因为什么？</p>
                </div>
                <Link
                  to="/forum"
                  search={{ compose: 1 }}
                  className="inline-flex shrink-0 items-center gap-1 text-[13px] text-muted-foreground transition-colors hover:text-primary"
                >
                  去回应 <ArrowRight className="h-4 w-4" />
                </Link>
              </Reveal>
            </section>
          </div>
        </div>
      </div>

      <footer className="border-t border-border/70 bg-background">
        <div className="mx-auto grid w-full max-w-[1280px] gap-8 px-5 py-9 text-sm sm:px-8 md:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)_minmax(0,1fr)]">
          <div>
            <div className="flex items-center gap-2.5">
              <BrandMark decorative className="h-7 w-7" />
              <span className="font-serif text-xl font-semibold">Rubbish</span>
            </div>
            <p className="mt-2 max-w-md text-xs leading-6 text-muted-foreground">
              Rubbish 是一张公开的桌面：可读，可写，可聊。它不做学术评价，也不出具职称、学分、学历或公开证明；站内编号只用于定位。
            </p>
          </div>
          <div>
            <p className="mb-2 text-[10px] uppercase tracking-[0.2em] text-muted-foreground">走走</p>
            <ul className="space-y-1.5">
              <li><Link to="/catalog" className="hover:text-primary">作品</Link></li>
              <li><Link to="/issues" className="hover:text-primary">合集</Link></li>
              <li><Link to="/explore" className="hover:text-primary">动态</Link></li>
              <li><Link to="/forum" className="hover:text-primary">主题论坛</Link></li>
              <li><Link to="/search" className="hover:text-primary">站内搜索</Link></li>
              <li><Link to="/tags" className="hover:text-primary">标签与归档</Link></li>
              <li><Link to="/issues" search={{ tab: 'reader' }} className="hover:text-primary">读者书单</Link></li>
              <li><Link to="/guide" search={{ tab: 'start' }} className="hover:text-primary">指南</Link></li>
            </ul>
          </div>
          <div>
            <p className="mb-2 text-[10px] uppercase tracking-[0.2em] text-muted-foreground">规则与联系</p>
            <ul className="space-y-1.5">
              <li><Link to="/guide" search={{ tab: 'policies' }} className="hover:text-primary">边界与处理</Link></li>
              <li><Link to="/privacy" className="hover:text-primary">隐私政策</Link></li>
              <li><Link to="/status" className="hover:text-primary">站点状态</Link></li>
              <li><Link to="/accessibility" className="hover:text-primary">可访问性说明</Link></li>
              <li><Link to="/about" className="hover:text-primary">关于此处</Link></li>
              <li>
                <a href="mailto:info@rubbishasci.cn" className="break-all hover:text-primary">
                  info@rubbishasci.cn
                </a>
              </li>
            </ul>
          </div>
        </div>
        <div className="border-t border-border/70">
          <div className="mx-auto flex w-full max-w-[1280px] flex-wrap items-center justify-between gap-2 px-5 py-3 text-xs text-muted-foreground sm:px-8">
            <span>© {new Date().getFullYear()} Rubbish · 公开写作与讨论</span>
            <span>认真写。允许荒诞。把话留在公开处。</span>
          </div>
        </div>
      </footer>
      <SearchOverlay open={searchOpen} onOpenChange={setSearchOpen} />
    </div>
  )
}
