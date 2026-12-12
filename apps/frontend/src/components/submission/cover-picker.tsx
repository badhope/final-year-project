import { Check, Image as ImageIcon, Sparkles } from 'lucide-react'
import { useState } from 'react'
import { Label } from '@/components/ui/label'
import {
  COVER_LIBRARY,
  COVER_TOPICS,
  coverSlugForDiscipline,
  recommendedCovers,
} from '@/lib/cover-library'

/**
 * 封面合集选择器。
 *
 * 图库按主题分成 10 个合集，而不是把 60 张图铺成一个长列表：
 * 作者先选合集，再在 6 张里选一张，找图是“逛合集”而不是“翻仓库”。
 * 大预览默认收起，只保留一条当前选择；想看标题压图效果时再展开。
 * value 为空表示“交给发布时按学科自动配图”；非 /covers/ 的值视为
 * 作者历史上传的自定义封面，保留不动，除非主动改选。
 */
export function CoverPicker({
  value,
  discipline,
  title = '',
  abstract = '',
  meta = '',
  opacity = 0.9,
  onChange,
  onOpacityChange,
}: {
  value: string
  discipline: string
  /** 作品标题；用于卡片预览，让作者看到真正的标题长度。 */
  title?: string
  /** 摘要首段；用于卡片预览的正文层次。 */
  abstract?: string
  /** 标题下的一行元信息，例如「学科 · 第一作者」。 */
  meta?: string
  /** 图片不透明度，0.55–1；默认 0.9。 */
  opacity?: number
  onChange: (value: string) => void
  onOpacityChange?: (value: number) => void
}) {
  const isLibrary = value.startsWith('/covers/')
  const isCustom = Boolean(value) && !isLibrary
  const recommended = recommendedCovers(discipline)
  const selected = COVER_LIBRARY.find((cover) => cover.path === value)
  const recommendedSlug = coverSlugForDiscipline(discipline)
  const [activeSlug, setActiveSlug] = useState(selected?.slug ?? recommendedSlug)
  const activeTopic = COVER_TOPICS.find((item) => item.slug === activeSlug)
  const activeCovers = COVER_LIBRARY.filter((cover) => cover.slug === activeSlug)
  const previewCover = isLibrary || isCustom
    ? value
    : (recommended[0]?.path ?? COVER_LIBRARY[0]?.path ?? '')
  const shownOpacity = Math.min(1, Math.max(0.55, opacity))
  const previewTitle = title.trim() || '你的作品标题'
  const previewAbstract = abstract.trim() || '摘要会出现在标题下方，便于读者判断要不要打开。'
  const previewMeta = meta.trim() || (discipline ? `${discipline} · 发表前预览` : '发表前预览')

  return (
    <div className="space-y-3 rounded-lg border p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <Label className="flex items-center gap-1.5">
            <ImageIcon className="h-4 w-4" />
            封面
          </Label>
          <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
            按主题合集选图，也可以留给发布时按学科自动配图。封面会出现在目录列表、作品架和首页最新研究。
          </p>
        </div>
        <button
          type="button"
          onClick={() => onChange('')}
          aria-pressed={!value}
          className={[
            'inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs transition-colors',
            !value
              ? 'border-primary bg-primary/10 font-medium text-primary'
              : 'border-border text-muted-foreground hover:border-primary/40 hover:text-foreground',
          ].join(' ')}
        >
          <Sparkles className="h-3.5 w-3.5" />
          自动配图
        </button>
      </div>

      {/* 当前选择只占一条，不占首屏；标题压图效果需要时再展开。 */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-md border bg-muted/20 px-3 py-2 text-xs">
        <span className="min-w-0 text-muted-foreground">
          {!value
            ? `当前：自动配图（${recommended[0]?.topic ?? '按学科'}合集优先）`
            : isCustom
              ? '当前：作者上传的自定义封面'
              : `当前：${selected?.topic ?? '图库'} · 图 ${selected?.index ?? 1}`}
        </span>
        {isCustom ? (
          <button
            type="button"
            onClick={() => onChange('')}
            className="font-medium text-primary underline-offset-2 hover:underline"
          >
            改用自动配图
          </button>
        ) : value ? (
          <button
            type="button"
            onClick={() => onChange('')}
            className="font-medium text-primary underline-offset-2 hover:underline"
          >
            取消选择
          </button>
        ) : null}
      </div>

      <div className="flex flex-wrap gap-1.5" aria-label="封面主题合集">
        {COVER_TOPICS.map((item) => {
          const isActive = item.slug === activeSlug
          const isRecommended = item.slug === recommendedSlug
          return (
            <button
              key={item.slug}
              type="button"
              onClick={() => setActiveSlug(item.slug)}
              aria-pressed={isActive}
              className={[
                'shrink-0 rounded-full border px-2.5 py-1 text-xs transition-colors',
                isActive
                  ? 'border-primary bg-primary/10 font-medium text-primary'
                  : 'border-border text-muted-foreground hover:border-primary/40 hover:text-foreground',
              ].join(' ')}
            >
              {item.topic}
              {isRecommended ? ' · 推荐' : ''}
            </button>
          )
        })}
      </div>

      <div>
        <div className="mb-2 flex items-center justify-between gap-2">
          <p className="text-xs font-medium">{activeTopic?.topic ?? '图库'}合集</p>
          <p className="text-[11px] text-muted-foreground">6 张 · 点击即选</p>
        </div>
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
          {activeCovers.map((cover) => (
            <CoverButton
              key={cover.path}
              cover={cover}
              selected={value === cover.path}
              onSelect={() => onChange(cover.path)}
            />
          ))}
        </div>
      </div>

      {isCustom && (
        <div className="rounded-md border bg-muted/30 px-3 py-2 text-xs text-muted-foreground">
          当前是自定义封面，保持不变；选择上方任意图库图会替换它。
        </div>
      )}

      {(isLibrary || !value) && (
        <details className="rounded-md border bg-card">
          <summary className="cursor-pointer px-3 py-2 text-xs font-medium text-muted-foreground hover:text-foreground">
            查看列表卡片效果与图片明暗
          </summary>
          <div className="border-t p-3">
            <div className="overflow-hidden rounded-lg border bg-[#091a13] text-white shadow-sm">
              <div className="relative isolate min-h-[168px]">
                {previewCover ? (
                  <img
                    src={previewCover}
                    alt="封面预览"
                    className="absolute inset-0 h-full w-full object-cover"
                    style={{ opacity: shownOpacity }}
                  />
                ) : null}
                <div
                  aria-hidden
                  className="absolute inset-0"
                  style={{
                    background:
                      'linear-gradient(to top, rgba(2,14,9,.96) 0%, rgba(2,14,9,.84) 42%, rgba(2,14,9,.18) 78%, rgba(2,14,9,.02) 100%)',
                  }}
                />
                <div className="relative z-10 flex min-h-[168px] flex-col justify-end px-3 pb-3 pt-10">
                  <div
                    className="line-clamp-3 text-lg font-semibold leading-snug tracking-[.005em]"
                    style={{
                      fontFamily: 'var(--font-serif)',
                      textShadow: '0 1px 2px rgba(0,0,0,.75), 0 0 18px rgba(0,0,0,.35)',
                    }}
                  >
                    {previewTitle}
                  </div>
                  <p className="mt-1.5 line-clamp-2 border-l border-white/40 pl-2.5 text-xs leading-relaxed text-white/90 [text-shadow:0_1px_2px_rgba(0,0,0,.7)]">
                    {previewAbstract}
                  </p>
                  <p className="mt-1.5 text-[11px] leading-snug text-white/75 [text-shadow:0_1px_2px_rgba(0,0,0,.6)]">
                    {previewMeta}
                  </p>
                </div>
              </div>
            </div>
            {onOpacityChange ? (
              <div className="mt-3">
                <div className="flex items-center justify-between gap-3 text-xs text-muted-foreground">
                  <label htmlFor="cover-opacity">图片不透明度</label>
                  <span className="tabular-nums text-foreground">
                    {Math.round(shownOpacity * 100)}%
                  </span>
                </div>
                <input
                  id="cover-opacity"
                  type="range"
                  min={55}
                  max={100}
                  step={1}
                  value={Math.round(shownOpacity * 100)}
                  aria-label="封面图不透明度"
                  onChange={(event) => onOpacityChange(Number(event.target.value) / 100)}
                  className="mt-2 h-1.5 w-full cursor-pointer accent-emerald-500"
                />
                <p className="mt-1 text-[11px] leading-relaxed text-muted-foreground">
                  只作用于列表卡片，文章页大图仍是原图。
                </p>
              </div>
            ) : null}
          </div>
        </details>
      )}
    </div>
  )
}

function CoverButton({
  cover,
  selected,
  onSelect,
}: {
  cover: (typeof COVER_LIBRARY)[number]
  selected: boolean
  onSelect: () => void
}) {
  return (
    <button
      type="button"
      onClick={onSelect}
      aria-pressed={selected}
      title={`${cover.topic} · 图 ${cover.index}`}
      className={[
        'group relative overflow-hidden rounded-md border bg-card text-left transition-colors',
        selected
          ? 'border-primary ring-2 ring-primary/30'
          : 'border-border hover:border-primary/50',
      ].join(' ')}
    >
      <img
        src={cover.path}
        alt={`${cover.topic}封面 ${cover.index}`}
        loading="lazy"
        className="aspect-[16/9] w-full object-cover transition-transform duration-300 group-hover:scale-[1.02]"
      />
      <div className="flex items-center justify-between px-1.5 py-1 text-[10px] text-muted-foreground">
        <span className="truncate">{cover.topic}</span>
        <span>图 {cover.index}</span>
      </div>
      {selected && (
        <span className="absolute right-1 top-1 inline-flex h-4 w-4 items-center justify-center rounded-full bg-primary text-primary-foreground shadow">
          <Check className="h-3 w-3" />
        </span>
      )}
    </button>
  )
}
