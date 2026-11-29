import type { ReactNode } from 'react'
import { Link, useNavigate } from '@tanstack/react-router'
import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  CheckCircle2,
  Clock3,
  FileText,
  PenLine,
} from 'lucide-react'
import type { MeWorkStats } from '@/hooks/api/use-modules'
import type { NotificationResponse, SubmissionStatus } from '@/lib/types'
import {
  useMarkRead,
  useMySubmissions,
  useNotifications,
  useReadingHistory,
} from '@/hooks/api/use-modules'
import { Button } from '@/components/ui/button'
import { notificationDestination } from '@/lib/notification-link'
import { shortDate } from './format'
import { MeAppeals } from './me-appeals'
import { ForumCreditCard } from './forum-credit-card'
import { MeCreator } from './me-creator'

function SectionHeading({
  kicker,
  title,
  action,
}: {
  kicker: string
  title: string
  action?: ReactNode
}) {
  return (
    <div className="mb-3 flex items-end justify-between gap-3">
      <div>
        <p className="text-[10px] uppercase tracking-[0.24em] text-muted-foreground">{kicker}</p>
        <h2 className="mt-1 font-serif text-xl tracking-tight">{title}</h2>
      </div>
      {action}
    </div>
  )
}

const WORK_STATS: Array<{
  key: keyof Pick<MeWorkStats, 'draft' | 'under_review' | 'revision' | 'published'>
  label: string
  hint: string
  icon: typeof FileText
  status?: SubmissionStatus
}> = [
  { key: 'draft', label: '草稿', hint: '发文向导里存着', icon: FileText },
  { key: 'under_review', label: '审核中', hint: '含初筛、互评、重交', icon: Clock3, status: 'under_review' },
  { key: 'revision', label: '待修改', hint: '含大改、小改、返修', icon: PenLine, status: 'rework_requested' },
  { key: 'published', label: '已公开', hint: '已进入内容库', icon: CheckCircle2, status: 'accepted' },
]

const STATUS_LABEL: Record<string, string> = {
  pending: '待回应',
  under_review: '互评中',
  major_revision: '待大改',
  minor_revision: '待小改',
  rework_requested: '待修改',
  resubmitted: '已重交',
  accepted: '已公开',
  approved: '已公开',
  rejected: '未通过',
  withdrawn: '已撤回',
}

const REVISION_STATUSES = new Set(['major_revision', 'minor_revision', 'rework_requested'])

function WorkStatCard({ item, value }: { item: (typeof WORK_STATS)[number]; value: number }) {
  const Icon = item.icon
  const inner = (
    <>
      <span className="flex items-center gap-2 text-xs text-muted-foreground">
        <Icon className="h-3.5 w-3.5" />
        {item.label}
      </span>
      <span className="mt-2 block font-serif text-2xl leading-none tracking-tight">{value}</span>
      <span className="mt-1 block text-[11px] text-muted-foreground">{item.hint}</span>
    </>
  )
  const cls =
    'group block border-r border-b p-4 transition-colors last:border-r-0 hover:bg-primary/[0.03] sm:border-b-0'
  if (item.key === 'draft') {
    return (
      <Link to="/submissions/new" className={cls}>
        {inner}
      </Link>
    )
  }
  return (
    <Link to="/submissions" search={item.status ? { status: item.status } : undefined} className={cls}>
      {inner}
    </Link>
  )
}

/** 同一标题、同一天的多条通知合成一行，避免个人中心出现“看起来重复”的通知。 */
function groupNotifications(items: NotificationResponse[]) {
  const groups = new Map<string, { item: NotificationResponse; count: number }>()
  for (const item of items) {
    const key = `${item.title}|${shortDate(item.created_at)}`
    const existing = groups.get(key)
    if (existing) existing.count += 1
    else groups.set(key, { item, count: 1 })
  }
  return Array.from(groups.values())
}

function progressText(percent: number | null | undefined, completed: boolean) {
  if (completed) return '已读完'
  if (percent == null || percent <= 0) return '刚开始'
  return `读到 ${Math.round(percent)}%`
}

export function MeOverview({
  onOpenNotifications,
  highlightAppealId,
  workStats,
  unreadCount,
}: {
  onOpenNotifications: () => void
  highlightAppealId?: number
  workStats?: MeWorkStats
  unreadCount?: number | null
}) {
  const notifications = useNotifications(1, 4)
  const latestNotifications = notifications.data?.data ?? []
  const recentWorks = useMySubmissions(undefined, 1, 4)
  const history = useReadingHistory(1, 3)
  const markOne = useMarkRead()
  const navigate = useNavigate()

  const openNotification = (item: NotificationResponse) => {
    const destination = notificationDestination(item)
    if (!item.is_read) markOne.mutate(item.id)
    if (!destination) {
      onOpenNotifications()
      return
    }
    void navigate({
      to: destination.to,
      params: destination.params,
      search: destination.search,
    } as never)
  }

  const stats = workStats ?? { total: 0, draft: 0, under_review: 0, revision: 0, published: 0 }
  const grouped = groupNotifications(latestNotifications).slice(0, 3)
  const works = recentWorks.data?.data ?? []
  const nextWork =
    works.find((work) => REVISION_STATUSES.has(work.status)) ??
    works.find((work) => !['accepted', 'approved', 'rejected', 'withdrawn'].includes(work.status)) ??
    works[0]
  const nextTitle = nextWork?.title ?? (stats.draft > 0 ? `你有 ${stats.draft} 份草稿` : '还没有开始写')
  const nextHint = nextWork
    ? `${STATUS_LABEL[nextWork.status] ?? nextWork.status}${
        nextWork.latest_version ? ` · v${nextWork.latest_version}` : ''
      } · ${shortDate(nextWork.submitted_at)}`
    : stats.draft > 0
      ? '从上次停下的地方接着写，草稿不会因为换设备消失。'
      : '先写一篇，或者去论坛聊两句，都算开始。'
  const nextAction = nextWork ? '接着处理' : stats.draft > 0 ? '继续写' : '开始写'

  return (
    <div className="space-y-8">
      <section className="grid gap-4 lg:grid-cols-12">
        <div className="rounded-xl border bg-card/70 p-4 lg:col-span-7">
          <SectionHeading
            kicker="CONTINUE"
            title="继续写"
            action={
              <Button variant="ghost" size="sm" asChild>
                <Link to="/submissions">
                  全部作品
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </Button>
            }
          />
          <Link
            to={nextWork ? '/submissions' : '/submissions/new'}
            search={nextWork ? { submission: nextWork.id } : undefined}
            className="group flex min-w-0 items-start gap-3 rounded-lg border bg-background/70 p-4 transition-colors hover:border-primary/40"
          >
            <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary">
              <PenLine className="h-4 w-4" />
            </span>
            <span className="min-w-0 flex-1">
              <span className="block truncate font-serif text-lg leading-snug tracking-tight group-hover:text-primary">
                {nextTitle}
              </span>
              <span className="mt-1 block text-[11px] leading-5 text-muted-foreground">{nextHint}</span>
            </span>
            <span className="inline-flex shrink-0 items-center gap-1 text-xs font-medium text-primary">
              {nextAction}
              <ArrowRight className="h-3.5 w-3.5" />
            </span>
          </Link>
          <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-muted-foreground">
            <span>草稿 {stats.draft}</span>
            <span>待修改 {stats.revision}</span>
            <span>审核中 {stats.under_review}</span>
            <Link to="/submissions/new" className="text-primary hover:underline">
              写新作品
            </Link>
          </div>
        </div>

        <div className="space-y-4 lg:col-span-5">
          <section className="rounded-xl border bg-card/70 p-4">
            <div className="flex items-end justify-between gap-3">
              <div>
                <p className="text-[10px] uppercase tracking-[0.24em] text-muted-foreground">READING</p>
                <h2 className="mt-1 font-serif text-lg tracking-tight">最近在读</h2>
              </div>
              <Link
                to="/me"
                search={{ tab: 'library', section: 'history' }}
                className="text-[11px] text-muted-foreground hover:text-primary"
              >
                全部
              </Link>
            </div>
            {history.isLoading ? (
              <p className="py-4 text-xs text-muted-foreground">加载中…</p>
            ) : (history.data?.data.length ?? 0) === 0 ? (
              <p className="py-4 text-xs leading-5 text-muted-foreground">
                还没有阅读记录。打开一篇作品读几段，这里就会出现「继续阅读」。
              </p>
            ) : (
              <div className="mt-2 divide-y">
                {history.data?.data.map((item) => (
                  <Link
                    key={item.resource_id}
                    to="/catalog/$resourceId"
                    params={{ resourceId: String(item.resource_id) }}
                    className="group flex min-w-0 items-start gap-2.5 py-2.5"
                  >
                    <BookOpen className="mt-0.5 h-3.5 w-3.5 shrink-0 text-muted-foreground" />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-[13px] font-medium group-hover:text-primary">
                        {item.title || `作品 #${item.resource_id}`}
                      </span>
                      <span className="mt-0.5 block text-[10px] text-muted-foreground">
                        {progressText(item.progress_percent, item.completed)}
                        {' · '}
                        {shortDate(item.last_read_at || item.viewed_at)}
                      </span>
                    </span>
                    <ArrowRight className="mt-1 h-3.5 w-3.5 shrink-0 text-muted-foreground/50 group-hover:text-primary" />
                  </Link>
                ))}
              </div>
            )}
          </section>

          <section className="rounded-xl border bg-card/70 p-4">
            <div className="flex items-end justify-between gap-3">
              <div>
                <p className="text-[10px] uppercase tracking-[0.24em] text-muted-foreground">NOTICES</p>
                <h2 className="mt-1 flex items-center gap-2 font-serif text-lg tracking-tight">
                  通知
                  {unreadCount ? (
                    <span className="rounded-full bg-primary px-1.5 py-0.5 font-mono text-[10px] leading-none text-primary-foreground">
                      {unreadCount > 99 ? '99+' : unreadCount}
                    </span>
                  ) : null}
                </h2>
              </div>
              <button
                type="button"
                onClick={onOpenNotifications}
                className="text-[11px] text-muted-foreground hover:text-primary"
              >
                打开通知
              </button>
            </div>
            {notifications.isLoading ? (
              <p className="py-4 text-xs text-muted-foreground">加载中…</p>
            ) : grouped.length === 0 ? (
              <p className="py-4 text-xs leading-5 text-muted-foreground">还没有通知。</p>
            ) : (
              <div className="mt-1 divide-y">
                {grouped.map(({ item, count }) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => openNotification(item)}
                    className="flex w-full min-w-0 items-start gap-2 py-2.5 text-left transition-colors hover:text-primary"
                  >
                    <span
                      aria-hidden
                      className={`mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full ${item.is_read ? 'bg-transparent' : 'bg-primary'}`}
                    />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-[13px]">{item.title}</span>
                      <span className="mt-0.5 block truncate text-[10px] text-muted-foreground">
                        {shortDate(item.created_at)}
                        {count > 1 ? ` · 同标题 ${count} 条` : ''}
                      </span>
                    </span>
                   <ArrowUpRight className="mt-1 h-3.5 w-3.5 shrink-0 text-muted-foreground" />
                  </button>
                ))}
              </div>
            )}
          </section>
        </div>
      </section>

      <section>
        <SectionHeading
          kicker="WRITING"
          title="创作进度"
          action={
            <Button variant="ghost" size="sm" asChild>
              <Link to="/submissions">
                看作品台
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </Button>
          }
        />
        <div className="grid grid-cols-2 border-y sm:grid-cols-4">
          {WORK_STATS.map((item) => (
            <WorkStatCard key={item.key} item={item} value={stats[item.key]} />
          ))}
        </div>
      </section>

      <section>
        <SectionHeading
          kicker="RECENT"
          title="最近作品"
          action={
            <Button variant="ghost" size="sm" asChild>
              <Link to="/submissions">查看进度</Link>
            </Button>
          }
        />
        {recentWorks.isLoading ? (
          <p className="border-y py-5 text-sm text-muted-foreground">加载中…</p>
        ) : recentWorks.isError ? (
          <p className="border-y py-5 text-sm text-muted-foreground">
            作品没加载出来。
            <button
              type="button"
              className="ml-2 text-primary underline-offset-2 hover:underline"
              onClick={() => void recentWorks.refetch()}
            >
              重试
            </button>
          </p>
        ) : works.length === 0 ? (
          <div className="flex flex-wrap items-center justify-between gap-3 border-y py-5">
            <p className="text-sm text-muted-foreground">
              还没有投过稿。先写一篇，或者去主题论坛聊两句。
            </p>
            <Button size="sm" asChild>
              <Link to="/submissions/new">
                <PenLine className="h-3.5 w-3.5" />
                开始写
              </Link>
            </Button>
          </div>
        ) : (
          <div className="divide-y border-y">
            {works.map((work) => (
              <Link
                key={work.id}
                to="/submissions"
                search={{ submission: work.id }}
                className="group flex min-w-0 items-center gap-3 py-3.5 transition-colors hover:text-primary"
              >
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-sm font-medium">{work.title}</span>
                  <span className="mt-0.5 block text-[11px] text-muted-foreground">
                    {STATUS_LABEL[work.status] ?? work.status}
                    {work.latest_version ? ` · v${work.latest_version}` : ''}
                    {' · '}
                    {shortDate(work.submitted_at)}
                  </span>
                </span>
                <ArrowRight className="h-3.5 w-3.5 shrink-0 text-muted-foreground group-hover:text-primary" />
              </Link>
            ))}
          </div>
        )}
      </section>

      <details className="group rounded-xl border bg-card/40">
        <summary className="flex cursor-pointer list-none items-center justify-between gap-3 px-4 py-3 text-sm">
          <span>
            <span className="block font-medium">创作数据</span>
            <span className="mt-0.5 block text-[11px] text-muted-foreground">
              阅读、下载、收藏、评论与近 30 天页面访问
            </span>
          </span>
          <span className="inline-flex items-center gap-1 text-[11px] text-muted-foreground group-open:hidden">
            展开
            <ArrowRight className="h-3 w-3" />
          </span>
          <span className="hidden text-[11px] text-muted-foreground group-open:inline">收起</span>
        </summary>
        <div className="border-t px-4 py-5">
          <MeCreator />
        </div>
      </details>

      <section>
        <SectionHeading
          kicker="STANDING"
          title="社区信用"
          action={
            <Button variant="ghost" size="sm" asChild>
              <Link to="/guide" search={{ tab: 'policies' }}>
                看边界
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </Button>
          }
        />
        <ForumCreditCard />
      </section>

      <MeAppeals highlightAppealId={highlightAppealId} />
    </div>
  )
}
