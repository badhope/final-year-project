import { useEffect } from 'react'
import { createFileRoute, Link, useLocation, useNavigate } from '@tanstack/react-router'
import {
  ArrowLeft,
  ArrowRight,
  Bell,
  BellPlus,
  BellRing,
  BookOpen,
  CalendarDays,
  Loader2,
  Pencil,
  UserRound,
} from 'lucide-react'
import { toast } from 'sonner'
import { getAuthState } from '@/lib/auth'
import { useReadingList, useSubscribeSeries, useUnsubscribeSeries } from '@/hooks/api/use-modules'
import { typeLabel } from '@/lib/resource-labels'
import { extractError } from '@/lib/utils'
import { EmptyState, ErrorState, LoadingSkeleton } from '@/components/common/state'
import { Masthead } from '@/components/layout/masthead'
import { Button } from '@/components/ui/button'
import { seriesTheme } from '@/lib/cover-theme'

export const Route = createFileRoute('/series/$listId')({
  component: SeriesPage,
})

function SeriesPage() {
  const { listId } = Route.useParams()
  const id = Number(listId)
  const navigate = useNavigate()
  const location = useLocation()
  const auth = getAuthState()
  const subscribe = useSubscribeSeries()
  const unsubscribe = useUnsubscribeSeries()
  const { data, isLoading, isError, error, refetch } = useReadingList(id)
  const status = (error as { response?: { status?: number } } | null)?.response?.status
  const isPrivate = Boolean(data && data.is_owner === false && data.visibility !== 'public')
  // Masthead 通过 portal 渲染到页面顶部，变量挂在组件根 div 上读不到；
  // 所以挂 documentElement，离开时清掉，和后端一页一主题的做法一致。
  const theme = seriesTheme(data?.name ?? '')
  useEffect(() => {
    const root = document.documentElement
    root.classList.add('series-theme')
    root.style.setProperty('--theme-soft', theme.soft)
    root.style.setProperty('--theme-base', theme.base)
    root.style.setProperty('--theme-ink', theme.ink)
    root.style.setProperty('--theme-on-board', theme.onBoard)
    return () => {
      root.classList.remove('series-theme')
      root.style.removeProperty('--theme-soft')
      root.style.removeProperty('--theme-base')
      root.style.removeProperty('--theme-ink')
      root.style.removeProperty('--theme-on-board')
    }
  }, [theme.soft, theme.base, theme.ink, theme.onBoard])

  useEffect(() => {
    if (isPrivate) {
      void navigate({ to: '/login', search: { redirect: location.pathname } })
    }
  }, [isPrivate, navigate, location.pathname])

  useEffect(() => {
    if (isError && !auth.isAuthenticated && (status === 401 || status === 403)) {
      void navigate({ to: '/login', search: { redirect: location.pathname } })
    }
  }, [isError, auth.isAuthenticated, status, navigate, location.pathname])

  if (isLoading) return <div className="mx-auto max-w-5xl px-4 py-8"><LoadingSkeleton rows={6} /></div>
  if (isError || !data) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-8">
        <ErrorState message="这个系列暂时打不开" onRetry={() => void refetch()} />
      </div>
    )
  }

  const ownerName = data.owner_display_name || data.owner_username || '作者'
  const firstItem = data.items[0]
  const isOwner = data.is_owner === true
  const isSubscribed = data.is_subscribed === true
  const subscriberCount = data.subscriber_count ?? 0
  const subscriptionPending = subscribe.isPending || unsubscribe.isPending

  const toggleSubscription = async () => {
    try {
      if (isSubscribed) {
        await unsubscribe.mutateAsync(data.id)
        toast.success('已取消订阅，这个系列更新时不再通知你')
      } else {
        await subscribe.mutateAsync(data.id)
        toast.success('已订阅，这个系列有新作品时会通知你')
      }
    } catch (err) {
      toast.error(extractError(err, '订阅操作失败，可稍后重试'))
    }
  }

  return (
    <div className="mx-auto w-full max-w-5xl px-4 pb-6 sm:px-6 sm:pb-8">
      <Masthead
        title={data.name}
        note={
          data.description ||
          '作者把相关的作品编在一起，按顺序读会看到一条更完整的线索。'
        }
        back={
          data.owner_username ? (
            <Link
              to="/u/$username"
              params={{ username: data.owner_username }}
              className="masthead-back"
            >
              <ArrowLeft className="mr-1.5 h-3.5 w-3.5" />
              回到 {ownerName}
            </Link>
          ) : (
            <Link to="/catalog" className="masthead-back">
              <ArrowLeft className="mr-1.5 h-3.5 w-3.5" />
              回到作品
            </Link>
          )
        }
        actions={
          <>
            {firstItem ? (
              <Button
                asChild
                className="w-full bg-primary text-primary-foreground hover:bg-primary/90 sm:w-auto"
              >
                <Link to="/catalog/$resourceId" params={{ resourceId: String(firstItem.resource_id) }}>
                  从第一篇开始
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
            ) : null}
            {!isOwner ? (
              auth.isAuthenticated ? (
                <Button
                  type="button"
                  variant="outline"
                  disabled={subscriptionPending}
                  title={isSubscribed ? '点击取消订阅' : '有新作品时通知我'}
                  className="w-full border-primary/25 bg-transparent text-primary hover:bg-primary/10 sm:w-auto"
                  onClick={() => void toggleSubscription()}
                >
                  {subscriptionPending ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : isSubscribed ? (
                    <BellRing className="h-3.5 w-3.5" />
                  ) : (
                    <BellPlus className="h-3.5 w-3.5" />
                  )}
                  {isSubscribed ? '已订阅 · 取消' : '订阅更新'}
                </Button>
              ) : (
                <Button
                  asChild
                  variant="outline"
                  className="w-full border-primary/25 bg-transparent text-primary hover:bg-primary/10 sm:w-auto"
                >
                  <Link to="/login" search={{ redirect: location.pathname }}>
                    <BellPlus className="h-3.5 w-3.5" />
                    登录后订阅
                  </Link>
                </Button>
              )
            ) : null}
            {isOwner ? (
              <Button
                asChild
                variant="outline"
                className="w-full border-primary/25 bg-transparent text-primary hover:bg-primary/10 sm:w-auto"
              >
                <Link to="/library/$listId" params={{ listId: String(data.id) }}>
                  <Pencil className="h-3.5 w-3.5" />
                  管理这个系列
                </Link>
              </Button>
            ) : null}
          </>
        }
      >
        <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 text-[12px] text-muted-foreground">
          {data.owner_username ? (
            <Link
              to="/u/$username"
              params={{ username: data.owner_username }}
              className="inline-flex items-center gap-1.5 hover:text-foreground"
            >
              <span className="flex h-6 w-6 items-center justify-center rounded-full bg-primary/15 text-[11px] text-primary">
                {ownerName.slice(0, 1)}
              </span>
              {ownerName}
            </Link>
          ) : null}
          <span className="inline-flex items-center gap-1">
            <BookOpen className="h-3.5 w-3.5" />
            {data.items.length} 篇
          </span>
          <span className="inline-flex items-center gap-1">
            <CalendarDays className="h-3.5 w-3.5" />
            更新于 {new Date(data.updated_at).toLocaleDateString('zh-CN')}
          </span>
          <span className="inline-flex items-center gap-1">
            <Bell className="h-3.5 w-3.5" />
            {subscriberCount} 人订阅
          </span>
          <span>
            {isOwner
              ? '公开系列；读者订阅后，新增公开作品会收到一次更新通知。'
              : '公开系列；订阅后新增作品会通知你，随时可以取消。'}
          </span>
        </div>
      </Masthead>

      <div className="mt-8 grid gap-8 lg:grid-cols-[minmax(0,1fr)_240px]">
        <section>
          <div className="flex items-end justify-between gap-3 border-b pb-3">
            <div>
              <h2 className="text-lg font-semibold tracking-tight">目录</h2>
              <p className="mt-1 text-[11px] text-muted-foreground">
                按作者编排的顺序阅读；单篇也可以独立打开。
              </p>
            </div>
            <span className="text-[11px] text-muted-foreground">{data.items.length} 篇</span>
          </div>

          {data.items.length === 0 ? (
            <div className="mt-4">
              <EmptyState
                title="这个系列还没有公开作品"
                description={isOwner ? '把已经公开的作品加进来，读者就能顺着读。' : '作者还在整理，过几天再来看看。'}
                action={isOwner ? <Button size="sm" asChild><Link to="/library/$listId" params={{ listId: String(data.id) }}>去添加作品</Link></Button> : undefined}
              />
            </div>
          ) : (
            <ol className="divide-y">
              {data.items.map((item, index) => (
                <li key={item.id}>
                  <Link
                    to="/catalog/$resourceId"
                    params={{ resourceId: String(item.resource_id) }}
                    className="group grid grid-cols-[28px_minmax(0,1fr)_auto] items-start gap-3 py-4 transition-colors hover:bg-muted/20"
                  >
                    <span className="pt-0.5 font-mono text-[11px] tabular-nums text-muted-foreground">
                      {String(index + 1).padStart(2, '0')}
                    </span>
                    <span className="min-w-0">
                      <span className="line-clamp-2 text-[15px] font-medium leading-snug group-hover:text-primary sm:text-[16px]">
                        {item.resource.title}
                      </span>
                      <span className="mt-1 flex flex-wrap items-center gap-x-2 text-[11px] text-muted-foreground">
                        <span>{item.resource.authors.join('、') || '佚名'}</span>
                        <span aria-hidden>·</span>
                        <span>{typeLabel(item.resource.type)}</span>
                        <span aria-hidden>·</span>
                        <span>{item.resource.year}</span>
                      </span>
                    </span>
                    <ArrowRight className="mt-0.5 h-4 w-4 text-muted-foreground/50 group-hover:text-primary" />
                  </Link>
                </li>
              ))}
            </ol>
          )}
        </section>

        <aside className="space-y-6 lg:border-l lg:pl-6">
          <section>
            <h3 className="text-[12px] font-semibold tracking-wide">怎么读这个系列</h3>
            <p className="mt-2 text-[11px] leading-6 text-muted-foreground">
              从第一篇开始，按顺序读；每篇都能单独打开。系列只做编排，不改变作品本身的引用和版本。
            </p>
          </section>
          <section className="border-t pt-4">
            <h3 className="text-[12px] font-semibold tracking-wide">
              {isOwner ? '系列订阅' : '订阅情况'}
            </h3>
            <p className="mt-2 text-[11px] leading-6 text-muted-foreground">
              <b className="font-mono text-[16px] text-foreground">{subscriberCount}</b> 人订阅这个系列。
              {isOwner
                ? '新增公开作品时会向订阅者发一次站内通知。'
                : '订阅只收系列更新，不每天打扰，也不发邮件。'}
            </p>
          </section>
          {data.owner_username ? (
            <section className="border-t pt-4">
              <h3 className="text-[12px] font-semibold tracking-wide">关于作者</h3>
              <Link
                to="/u/$username"
                params={{ username: data.owner_username }}
                className="mt-2 flex items-center gap-2 text-[12px] text-muted-foreground hover:text-primary"
              >
                <span className="flex h-8 w-8 items-center justify-center rounded-full bg-primary/10 text-primary">
                  <UserRound className="h-4 w-4" />
                </span>
                <span>
                  <b className="block font-medium text-foreground">{ownerName}</b>
                  <span className="text-[10px]">看作者的全部作品</span>
                </span>
              </Link>
            </section>
          ) : null}
        </aside>
      </div>
    </div>
  )
}
