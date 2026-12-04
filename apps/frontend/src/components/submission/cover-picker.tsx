import { Check, Image as ImageIcon, Sparkles } from 'lucide-react'
import { Label } from '@/components/ui/label'
import {
  COVER_LIBRARY,
  recommendedCovers,
  type CoverOption,
} from '@/lib/cover-library'

/**
 * 作者选封面：推荐当前学科 6 张，另可在折叠区浏览全部 60 张。
 * value 为空表示“交给发布时按学科自动配图”；非 /covers/ 的值视为
 * 作者历史上传的自定义封面，保留不动，除非主动改选。
 *
 * 发表前的卡片预览和 opacity 滑杆放在同一个块里：作者选完图就能看到
 * 标题压在图上是什么效果，并自己调图片明暗。滑杆只改列表卡片的图片
 * 不透明度，不改标题、摘要和文章页大图。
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
  const previewCover = isLibrary
    ? value
    : (recommended[0]?.path ?? COVER_LIBRARY[0]?.path ?? '')
  const shownOpacity = Math.min(1, Math.max(0.55, opacity))
  const previewTitle = title.trim() || '你的作品标题'
  const previewAbstract = abstract.trim() || '摘要会出现在标题下方，便于读者判断要不要打开。'
  const previewMeta = meta.trim() || (discipline ? `${discipline} · 发表前预览` : '发表前预览')
  const previewMode = !value
    ? '按学科自动配图 · 示意'
    : isCustom
      ? '自定义封面 · 此处用图库示意'
      : '发表后列表卡片预览'

  return (
    <div className="space-y-3 rounded-lg border p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <Label className="flex items-center gap-1.5">
            <ImageIcon className="h-4 w-4" />
            封面
          </Label>
          <p className="mt-1 text-xs text-muted-foreground">
            从站内图库选一张，或留给发布时按学科自动配图。封面会出现在目录列表、作品架和首页最新研究。
          </p>
        </div>
        {selected && (
          <span className="rounded-full bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary">
            已选：{selected.topic} · {selected.index}
          </span>
        )}
      </div>

      <div className="overflow-hidden rounded-xl border bg-[#091a13] text-white shadow-sm">
        <div className="relative isolate min-h-[280px] overflow-hidden">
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
          <span className="absolute left-3 top-3 z-10 rounded bg-black/30 px-2 py-0.5 text-[11px] text-white/90 backdrop-blur-sm">
            {previewMode}
          </span>
          <div className="relative z-10 flex min-h-[280px] flex-col justify-end px-[18px] pb-4 pt-[58px]">
            <div
              className="line-clamp-3 text-[22px] font-semibold leading-[1.34] tracking-[.005em]"
              style={{
                fontFamily: 'var(--font-serif)',
                textShadow: '0 1px 2px rgba(0,0,0,.75), 0 0 18px rgba(0,0,0,.35)',
              }}
            >
              {previewTitle}
            </div>
            <p className="mt-2 line-clamp-2 border-l border-white/40 pl-3 text-[13.5px] leading-[1.55] text-white/90 [text-shadow:0_1px_2px_rgba(0,0,0,.7)]">
              {previewAbstract}
            </p>
            <p className="mt-2.5 text-[12px] leading-[1.45] text-white/75 [text-shadow:0_1px_2px_rgba(0,0,0,.6)]">
              {previewMeta}
            </p>
          </div>
        </div>

        {onOpacityChange ? (
          <div className="border-t border-white/10 bg-[#0c2118] px-3 py-3">
            <div className="flex items-center justify-between gap-3 text-xs text-white/85">
              <label htmlFor="cover-opacity">图片不透明度</label>
              <span className="tabular-nums text-white">{Math.round(shownOpacity * 100)}%</span>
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
              className="mt-2 h-1.5 w-full cursor-pointer accent-emerald-400"
            />
            <p className="mt-1.5 text-[11px] leading-relaxed text-white/55">
              调低后图片更透明、标题更清楚；调高后图片更实。只作用于列表卡片，文章页大图仍是原图。
            </p>
          </div>
        ) : null}
      </div>

      {isCustom && (
        <div className="rounded-md border border-border bg-muted/30 px-3 py-2 text-xs text-muted-foreground">
          当前封面是作者上传的自定义图，保持不变；选择下方任意图库图会替换它。
          <button
            type="button"
            onClick={() => onChange('')}
            className="ml-2 font-medium text-primary underline-offset-2 hover:underline"
          >
            改用自动配图
          </button>
        </div>
      )}

      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        <button
          type="button"
          onClick={() => onChange('')}
          aria-pressed={!value}
          className={[
            'flex min-h-[92px] flex-col items-center justify-center gap-1 rounded-md border px-2 py-3 text-center text-xs transition-colors',
            !value
              ? 'border-primary bg-primary/5 text-primary'
              : 'border-border bg-card text-muted-foreground hover:bg-muted/40',
          ].join(' ')}
        >
          <Sparkles className="h-4 w-4" />
          <span className="font-medium">自动配图</span>
          <span className="text-[11px] text-muted-foreground">按学科选择</span>
        </button>
        {recommended.map((cover) => (
          <CoverButton
            key={cover.path}
            cover={cover}
            selected={value === cover.path}
            onSelect={() => onChange(cover.path)}
          />
        ))}
      </div>

      <details className="group">
        <summary className="cursor-pointer select-none text-xs font-medium text-muted-foreground hover:text-foreground">
          浏览全部图库（{COVER_LIBRARY.length} 张）
        </summary>
        <div className="mt-2 grid grid-cols-3 gap-2 sm:grid-cols-5">
          {COVER_LIBRARY.map((cover) => (
            <CoverButton
              key={cover.path}
              cover={cover}
              selected={value === cover.path}
              onSelect={() => onChange(cover.path)}
              compact
            />
          ))}
        </div>
      </details>
    </div>
  )
}

function CoverButton({
  cover,
  selected,
  onSelect,
  compact = false,
}: {
  cover: CoverOption
  selected: boolean
  onSelect: () => void
  compact?: boolean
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
        className={[
          'w-full object-cover transition-transform duration-300 group-hover:scale-[1.02]',
          compact ? 'aspect-[16/9]' : 'aspect-[16/10]',
        ].join(' ')}
      />
      {!compact && (
        <div className="flex items-center justify-between px-2 py-1.5 text-[11px] text-muted-foreground">
          <span>{cover.topic}</span>
          <span>图 {cover.index}</span>
        </div>
      )}
      {selected && (
        <span className="absolute right-1.5 top-1.5 inline-flex h-5 w-5 items-center justify-center rounded-full bg-primary text-primary-foreground shadow">
          <Check className="h-3.5 w-3.5" />
        </span>
      )}
    </button>
  )
}
