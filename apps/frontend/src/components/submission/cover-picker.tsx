import { Check, Image as ImageIcon, Sparkles } from 'lucide-react'
import { Label } from '@/components/ui/label'
import {
  COVER_LIBRARY,
  recommendedCovers,
  type CoverOption,
} from '@/lib/cover-library'

/**
 * 作者选封面：推荐当前学科 3 张，另可在折叠区浏览全部 30 张。
 * value 为空表示“交给发布时按学科自动配图”；非 /covers/ 的值视为
 * 作者历史上传的自定义封面，保留不动，除非主动改选。
 */
export function CoverPicker({
  value,
  discipline,
  onChange,
}: {
  value: string
  discipline: string
  onChange: (value: string) => void
}) {
  const isLibrary = value.startsWith('/covers/')
  const isCustom = Boolean(value) && !isLibrary
  const recommended = recommendedCovers(discipline)
  const selected = COVER_LIBRARY.find((cover) => cover.path === value)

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
