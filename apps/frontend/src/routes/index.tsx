import { useMemo, useState } from 'react'
import { createFileRoute, Link, useNavigate } from '@tanstack/react-router'
import { useQuery } from '@tanstack/react-query'
import { Search } from 'lucide-react'
import { api } from '@/lib/api'
import { useAuth } from '@/hooks/use-auth'
import { usePublicReadAccess } from '@/hooks/use-public-access'
import { useEditorialPicks, useResources } from '@/hooks/api/use-modules'
import { useFirstLines } from '@/hooks/api/use-first-lines'
import { FirstLinesIndex } from '@/components/discovery/first-lines-index'
import { CatalogQuery, RowPlaceholders, scopeSearch, type Scope } from '@/components/catalog/catalog-query'
import { CatalogIndexRow } from './catalog/-catalog-index-row'
import { ErrorState } from '@/components/common/state'
import { FigureHero, useTodaysFigures } from '@/components/figures/figure-hero'
import { FigureShelf } from '@/components/figures/figure-shelf'
import { navLabel, text, useLang } from '@/lib/i18n'
import { AnnouncementChip, AnnouncementDialog, useAnnouncementPortal } from '@/components/common/announcement-dialog'
import { AppearanceMenu } from '@/components/appearance-menu'
import { PublicAboutMenu } from '@/components/layout/public-about-menu'
import { GuestCover } from '@/components/layout/guest-cover'
import { SearchOverlay } from '@/components/layout/search-overlay'
import { LanguageButton } from '@/components/language-button'
import { WriteMenu } from '@/components/layout/write-menu'
import { BrandMark } from '@/components/common/brand-mark'
import { Button } from '@/components/ui/button'

export const Route = createFileRoute('/')({
  component: HomePage,
})

interface HomeTopic {
  id: number
  title: string
  board_name: string | null
  paper_id?: number | null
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
        <BrandMark decorative className="h-12 w-12 motion-safe:animate-pulse" />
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
  const navigate = useNavigate()
  const [scope, setScope] = useState<Scope>('all')
  const [recentOpen, setRecentOpen] = useState(false)
  const research = useResources({ track: 'paper', paper_kind: 'serious', sort: 'created_at', order: 'desc', page_size: 4 })
  const recent = useResources({ sort: 'created_at', order: 'desc', page_size: 24 })
  const works = useMemo(() => recent.data?.data ?? [], [recent.data])
  const figures = useTodaysFigures(works, recent.isLoading)
  const absurdQ = useResources({ track: 'paper', paper_kind: 'absurd', sort: 'created_at', order: 'desc', page_size: 4 })
  const absurd = absurdQ.data?.data ?? []
  const firstLinesQ = useFirstLines(8)
  const openings = firstLinesQ.data?.data.filter((item) => item.content_track === 'essay').slice(0, 3) ?? []
  function searchWorks(q: string, next: Scope) {
    void navigate({ to: '/catalog', search: { q: q || undefined, ...scopeSearch(next) } })
  }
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
  const topics: HomeTopic[] = forumQ.data?.data ?? []

  return (
    <div className="locator-home figure-home bg-background text-foreground">
      {notice.announcement && (
        <AnnouncementDialog
          announcement={notice.announcement}
          open={notice.open}
          onOpenChange={notice.onOpenChange}
        />
      )}

      <header className="figure-header on-ground hidden md:block" data-family={figures.family}>
        <div className="mx-auto flex w-full max-w-[1280px] items-center justify-between gap-3 px-5 py-3 sm:px-8">
          <Link to="/" aria-label="Rubbish 首页" className="flex min-w-0 items-center gap-2">
            <BrandMark decorative className="h-6 w-6" />
            <span className="flex flex-col leading-none">
              <span className="wordmark hidden sm:inline">Rubbish</span>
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
              <WriteMenu />
            ) : (
              <>
                <Button asChild variant="ghost" size="sm" className="px-2 sm:hidden">
                  <Link to="/login" search={{ redirect: '/' }} reloadDocument>
                    登录
                  </Link>
                </Button>
                <div className="hidden items-center gap-1.5 sm:flex">
                  <Link to="/submissions/new" className="locator-submit">{lang === 'en' ? 'Submit' : '投稿'}</Link>
                  <Button asChild variant="ghost" size="sm">
                    <Link to="/login" search={{ redirect: '/' }} reloadDocument>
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

      <main>
        <FigureHero figures={figures}>
          <CatalogQuery scope={scope} onSearch={searchWorks} onScope={(next, q) => { setScope(next); if (q) searchWorks(q, next) }} onRecentChange={setRecentOpen} />
        </FigureHero>
        <div className="locator-page locator-entry">
        {!recentOpen && <div className="locator-columns">
          <section><h2>{lang === 'en' ? 'Newest research on the site' : '最近公开的研究'}</h2>
            {research.isLoading ? <RowPlaceholders /> : research.isError ? <ErrorState message="研究列表没加载出来" onRetry={() => void research.refetch()} />
              : research.data?.data.length ? research.data.data.map((item) => <CatalogIndexRow resource={item} key={item.id} />)
              : <p className="locator-missing">{lang === 'en' ? 'No public research yet.' : '暂时还没有公开的研究。'}</p>}
          </section>
          {topics.length > 0 && <aside className="locator-topics"><h2>{lang === 'en' ? 'In discussion' : '正在讨论'}</h2>{topics.slice(0, 3).map((topic) =>
            <Link to="/forum/$topicId" params={{ topicId: String(topic.id) }} key={topic.id}><span className="locator-id">{String(topic.id).padStart(4, '0')}</span><span data-i18n-skip>{topic.title}</span></Link>)}</aside>}
        </div>}
        {absurd.length > 0 && <section className="figure-section"><h2>{lang === 'en' ? 'New absurd writing' : '最近的荒诞写作'}</h2>
          <FigureShelf works={absurd} /></section>}
        {openings.length > 0 && <section className="locator-below">
          <FirstLinesIndex items={openings} from={publicViewer ? null : 'home'} variant={publicViewer ? 'cover' : 'home'}
            totalWorks={firstLinesQ.data?.total_works ?? 0} showsOpenings={firstLinesQ.data?.shows_openings ?? false}
            threadCount={forumQ.data?.meta?.total ?? topics.length} />
        </section>}
        {picks.length > 0 && <section className="locator-below"><h2>{lang === 'en' ? 'Editorial picks' : '编辑精选'}</h2>
          {picks.map((item) => <CatalogIndexRow resource={item} key={item.id} />)}</section>}
        </div>
      </main>
      <SearchOverlay open={searchOpen} onOpenChange={setSearchOpen} />
    </div>
  )
}
