import { useState } from 'react'
import { createFileRoute, Link } from '@tanstack/react-router'
import { useQuery } from '@tanstack/react-query'
import { Eye, Flame, MessageSquare, ThumbsUp } from 'lucide-react'

import { api } from '@/lib/api'

type HotWindow = '24h' | '7d'

interface HotItem {
  rank: number
  topic_id: number
  title: string
  kind: string
  reply_count: number
  agree_count: number
  view_count: number
  score: number
  age_hours: number
  last_activity_at: string
}

interface HotResponse {
  window: HotWindow
  generated_at: string
  items: HotItem[]
}

function ago(hours: number): string {
  if (hours < 1) return '刚刚'
  if (hours < 24) return `${Math.round(hours)} 小时前`
  return `${Math.round(hours / 24)} 天前`
}

const RANK_STYLES = ['bg-rose-500 text-white', 'bg-orange-500 text-white', 'bg-amber-500 text-white']

export const Route = createFileRoute('/hot')({
  component: HotPage,
})

function HotPage() {
  const [window, setWindow] = useState<HotWindow>('7d')
  const { data, isLoading } = useQuery({
    queryKey: ['hot', window],
    queryFn: async () => (await api.get<HotResponse>(`/explore/hot?window=${window}&limit=20`)).data,
    staleTime: 60_000,
  })

  return (
    <>
      <div className="masthead">
        <div className="masthead-in">
          <div className="masthead-row">
            <div>
              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                <Flame className="h-4 w-4" />
                热榜
              </div>
              <h1 className="mt-2 text-3xl font-semibold">这阵子在烧什么</h1>
              <p className="mt-2 max-w-2xl text-sm text-muted-foreground">
                按回帖、赞同与浏览加权，再按小时衰减。只有窗口里有新动静的帖子才进榜——新站内容少，榜短是正常的。
              </p>
            </div>
          </div>
        </div>
      </div>

      <div className="mx-auto max-w-3xl px-4 pb-12 pt-8">
      <div className="mb-6 inline-flex rounded-full border p-1">
        {(['24h', '7d'] as const).map((value) => (
          <button
            key={value}
            type="button"
            onClick={() => setWindow(value)}
            className={`rounded-full px-4 py-1.5 text-sm transition ${
              window === value ? 'bg-foreground text-background' : 'text-muted-foreground hover:text-foreground'
            }`}
          >
            {value === '24h' ? '24 小时' : '7 天'}
          </button>
        ))}
      </div>

      {isLoading ? (
        <p className="text-sm text-muted-foreground">加载中…</p>
      ) : data && data.items.length === 0 ? (
        <div className="rounded-xl border border-dashed p-10 text-center text-muted-foreground">
          这个窗口里还没有动静。去论坛开个题，下一版就有你了。
        </div>
      ) : (
        <ol className="space-y-3">
          {data?.items.map((item) => (
            <li key={item.topic_id}>
              <Link
                to="/forum/$topicId"
                params={{ topicId: String(item.topic_id) }}
                className="flex gap-4 rounded-xl border p-4 transition hover:bg-muted/50"
              >
                <span
                  className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-sm font-semibold ${
                    RANK_STYLES[item.rank - 1] ?? 'bg-muted text-foreground'
                  }`}
                >
                  {item.rank}
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block font-medium leading-snug">{item.title}</span>
                  <span className="mt-2 flex flex-wrap items-center gap-4 text-xs text-muted-foreground">
                    {item.kind === 'question' && (
                      <span className="rounded bg-sky-100 px-1.5 py-0.5 text-sky-700">提问</span>
                    )}
                    {item.age_hours <= 6 && (
                      <span className="rounded bg-amber-100 px-1.5 py-0.5 text-amber-700">新动静</span>
                    )}
                    <span className="inline-flex items-center gap-1">
                      <MessageSquare className="h-3.5 w-3.5" />
                      {item.reply_count}
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <ThumbsUp className="h-3.5 w-3.5" />
                      {item.agree_count}
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <Eye className="h-3.5 w-3.5" />
                      {item.view_count}
                    </span>
                    <span>{ago(item.age_hours)}</span>
                  </span>
                  <span
                    className="mt-3 block h-1 overflow-hidden rounded-full bg-muted"
                    aria-hidden="true"
                  >
                    <span
                      className="block h-full rounded-full bg-foreground/25"
                      style={{ width: `${Math.max(6, item.score)}%` }}
                    />
                  </span>
                </span>
              </Link>
            </li>
          ))}
        </ol>
      )}
      </div>
    </>
  )
}
