import { Link } from '@tanstack/react-router'
import type { ResourceStats } from '@/lib/types'
import { SectionHeading } from '@/components/common/section-heading'

/**
 * 这里有什么：用一条堆叠条和一组可点击的横条，回答“站里到底有什么”。
 *
 * 这不是运营仪表盘。它只展示公开目录的构成，并把每个数字变成筛选入口；
 * 读者不需要先理解“轨道 / 类别 / 话题”三套词，再开始找作品。
 */
export function ContentSpectrum({ stats }: { stats?: ResourceStats }) {
  if (!stats) return null

  const serious = stats.by_paper_kind?.serious ?? 0
  const absurd = stats.by_paper_kind?.absurd ?? 0
  const essay = stats.by_track?.essay ?? 0
  const total = serious + absurd + essay
  if (total <= 0) return null

  const segments = [
    { key: 'serious', label: '实证研究', count: serious, color: 'bg-primary', to: { kind: 'serious' as const } },
    { key: 'absurd', label: '荒诞写作', count: absurd, color: 'bg-absurd', to: { kind: 'absurd' as const } },
    { key: 'essay', label: '自由创作', count: essay, color: 'bg-amber-500', to: { track: 'essay' as const } },
  ].filter((segment) => segment.count > 0)

  const disciplines = Object.entries(stats.by_discipline ?? {})
    .filter(([name]) => name && name !== '未分类')
    .sort((a, b) => b[1] - a[1])
    .slice(0, 8)
  const maxDiscipline = disciplines[0]?.[1] ?? 1

  return (
    <section>
      <SectionHeading
        index="02"
        eyebrow="内容地图"
        title="这里有什么"
        description="先看这里有什么，再决定从哪进。"
        action={<p className="font-mono text-[2rem] leading-none tabular-nums text-foreground sm:text-[2.6rem]">{total}<span className="ml-2 text-sm font-normal text-muted-foreground">篇</span></p>}
      />

      <div className="mt-7 grid gap-8 lg:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)] lg:gap-12">
        <div>
          <div className="flex h-3 overflow-hidden rounded-full bg-muted" aria-label="内容构成">
            {segments.map((segment) => (
              <span
                key={segment.key}
                className={segment.color}
                style={{ width: `${(segment.count / total) * 100}%` }}
                title={`${segment.label} ${segment.count} 篇`}
              />
            ))}
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-3 lg:grid-cols-1">
            {segments.map((segment) => (
              <Link
                key={segment.key}
                to="/catalog"
                search={segment.to}
                className="flex items-center justify-between gap-3 border-b border-border/60 pb-3 text-[14px] text-muted-foreground transition-colors hover:text-primary"
              >
                <span className="inline-flex items-center gap-2">
                  <span aria-hidden className={`h-2.5 w-2.5 rounded-sm ${segment.color}`} />
                  <span>{segment.label}</span>
                </span>
                <span className="font-mono text-[15px] tabular-nums text-foreground">{segment.count}</span>
              </Link>
            ))}
          </div>
        </div>

        {disciplines.length > 0 ? (
          <div className="grid gap-x-10 gap-y-1 sm:grid-cols-2 lg:grid-cols-2">
            {disciplines.map(([name, count]) => (
              <Link
                key={name}
                to="/catalog"
                search={{ track: 'paper', discipline: name }}
                className="group grid grid-cols-[minmax(0,7.5rem)_minmax(0,1fr)_2.25rem] items-center gap-3 rounded-md py-2 text-[14px] transition-colors hover:bg-muted/50"
              >
                <span className="truncate text-muted-foreground transition-colors group-hover:text-foreground">
                  {name}
                </span>
                <span className="h-2 overflow-hidden rounded-full bg-muted">
                  <span
                    className="block h-full rounded-full bg-primary/70 transition-all group-hover:bg-primary"
                    style={{ width: `${Math.max((count / maxDiscipline) * 100, 4)}%` }}
                  />
                </span>
                <span className="text-right font-mono text-[13px] tabular-nums text-muted-foreground">
                  {count}
                </span>
              </Link>
            ))}
          </div>
        ) : null}
      </div>
    </section>
  )
}
