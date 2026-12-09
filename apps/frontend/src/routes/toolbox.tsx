import { useDeferredValue, useMemo, useState } from 'react'
import { createFileRoute, Link } from '@tanstack/react-router'
import { useQuery } from '@tanstack/react-query'
import { ArrowRight, ExternalLink, Search, Wrench } from 'lucide-react'

import { api } from '@/lib/api'
import { useLang } from '@/lib/i18n'
import { Masthead } from '@/components/layout/masthead'
import { Input } from '@/components/ui/input'

interface ToolboxItem {
  id: number
  slug: string
  name: string
  url: string
  category: string
  summary: string
  caveat: string
  tags: string | null
  sort_order: number
}

interface ToolboxResponse {
  items: ToolboxItem[]
  categories: { key: string; label: string; count: number }[]
}

/** 英文界面下的分类名；条目正文仍是中文（与站内其他内容一致）。 */
const CATEGORY_LABELS_EN: Record<string, string> = {
  finder: 'Finders',
  tool: 'Writing tools',
  data: 'Data',
  course: 'Courses',
}

export const Route = createFileRoute('/toolbox')({
  component: ToolboxPage,
})

function ToolboxPage() {
  const lang = useLang()
  const [category, setCategory] = useState<string>('')
  const [keyword, setKeyword] = useState('')
  const query = useDeferredValue(keyword.trim())

  const { data, isLoading } = useQuery({
    queryKey: ['toolbox', category, query],
    queryFn: async () =>
      (
        await api.get<ToolboxResponse>('/toolbox', {
          params: { category: category || undefined, q: query || undefined },
        })
      ).data,
    staleTime: 5 * 60_000,
  })

  const total = useMemo(
    () => (data?.categories ?? []).reduce((sum, c) => sum + c.count, 0),
    [data],
  )

  return (
    <div className="mx-auto w-full max-w-4xl space-y-6">
      <Masthead
        title="工具库"
        note="站点自己认账的一份清单：查文献从哪儿进、写作用什么、数据去哪儿取、课听谁的。每条都写了代价——不写代价的推荐不算推荐。"
      />

      <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap gap-1.5">
          {[
            { key: '', label: lang === 'en' ? 'All' : '全部', count: total },
            ...(data?.categories ?? []).map((c) => ({
              ...c,
              label: lang === 'en' ? (CATEGORY_LABELS_EN[c.key] ?? c.label) : c.label,
            })),
          ].map((tab) => {
            const active = category === tab.key
            return (
              <button
                key={tab.key || 'all'}
                type="button"
                onClick={() => setCategory(tab.key)}
                className={
                  active
                    ? 'rounded-full border border-emerald-700/40 bg-emerald-700/10 px-3 py-1 text-xs font-medium text-emerald-900'
                    : 'rounded-full border px-3 py-1 text-xs text-muted-foreground hover:border-emerald-700/30 hover:text-foreground'
                }
              >
                {tab.label}
                <span className="ml-1 opacity-60">{tab.count}</span>
              </button>
            )
          })}
        </div>

        <div className="relative sm:w-64">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground" />
          <Input
            value={keyword}
            onChange={(e) => setKeyword(e.target.value)}
            placeholder="搜名字、用途或标签"
            className="h-9 pl-8 text-sm"
            aria-label="搜索工具"
          />
        </div>
      </div>

      {isLoading ? (
        <p className="py-16 text-center text-sm text-muted-foreground">正在翻抽屉……</p>
      ) : !data?.items.length ? (
        <p className="py-16 text-center text-sm text-muted-foreground">
          没找到。换个词，或者去论坛里问一句。
        </p>
      ) : (
        <ul className="grid gap-3 sm:grid-cols-2">
          {data.items.map((item) => (
            <li
              key={item.id}
              className="group rounded-lg border bg-white/70 p-4 transition-colors hover:border-emerald-700/30"
            >
              <div className="mb-1.5 flex items-start justify-between gap-2">
                <a
                  href={item.url}
                  target="_blank"
                  rel="nofollow ugc noopener noreferrer"
                  className="inline-flex items-center gap-1 font-medium text-foreground underline-offset-4 hover:text-emerald-800 hover:underline"
                >
                  {item.name}
                  <ExternalLink className="h-3 w-3 opacity-50" />
                </a>
                <span className="shrink-0 rounded bg-muted px-1.5 py-0.5 text-[11px] text-muted-foreground">
                  {(data.categories.find((c) => c.key === item.category) ?? { label: '其他' }).label}
                </span>
              </div>

              <p className="text-sm leading-relaxed text-foreground/80">{item.summary}</p>

              <p className="mt-2 text-xs leading-relaxed text-amber-900/70">
                <span className="mr-1 font-medium">{lang === 'en' ? 'Cost' : '代价'}</span>
                {item.caveat}
              </p>

              {item.tags ? (
                <div className="mt-2 flex flex-wrap gap-1">
                  {item.tags
                    .split(',')
                    .filter(Boolean)
                    .map((tag) => (
                      <span
                        key={tag}
                        className="rounded-full bg-emerald-700/5 px-2 py-0.5 text-[11px] text-emerald-900/70"
                      >
                        {tag}
                      </span>
                    ))}
                </div>
              ) : null}
            </li>
          ))}
        </ul>
      )}

      <div className="mt-10 rounded-lg border border-dashed p-5 text-sm">
        <p className="flex items-center gap-2 font-medium">
          <Wrench className="h-4 w-4 text-emerald-800" />
          这里只放入口
        </p>
        <p className="mt-1 text-muted-foreground">
          怎么用、踩过什么坑、有没有更好的替代——这些写在论坛的「资源与工具」里，谁都能回一句。
        </p>
        <Link
          to="/forum"
          search={{ board: 'tools', sort: 'useful' }}
          className="mt-3 inline-flex items-center gap-1 text-emerald-800 hover:underline"
        >
          去「资源与工具」看大家在用什么
          <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </div>
    </div>
  )
}
