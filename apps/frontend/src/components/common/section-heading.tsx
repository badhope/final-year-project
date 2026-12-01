import type { ReactNode } from 'react'
import { cn } from '@/lib/utils'

interface Props {
  index: string
  eyebrow: string
  title: string
  description?: string
  action?: ReactNode
  /** 小动作（如“全部作品”）在手机上也贴到标题右侧，不另起一行。 */
  actionAside?: boolean
  className?: string
}

/**
 * 公开页模块标题。
 *
 * 不把编号做成装饰贴纸：编号是阅读顺序，眼睛先落在编号，再落到栏目名。
 * 标题区与内容区之间固定留一条分隔线，模块内部就不会重新黏成一锅。
 */
export function SectionHeading({
  index,
  eyebrow,
  title,
  description,
  action,
  actionAside = false,
  className,
}: Props) {
  return (
    <div
      className={cn(
        actionAside
          ? 'flex flex-row items-start justify-between gap-4 border-b border-border/75 pb-4'
          : 'flex flex-col gap-4 border-b border-border/75 pb-4 sm:flex-row sm:items-end sm:justify-between sm:gap-6',
        className,
      )}
    >
      <div className="flex min-w-0 items-start gap-3 sm:gap-4">
        <span className="mt-1 shrink-0 font-mono text-[11px] tabular-nums tracking-[0.14em] text-primary/75 sm:text-xs">
          {index}
        </span>
        <div className="min-w-0">
          <p className="text-[10px] font-medium uppercase tracking-[0.24em] text-primary sm:text-[11px]">
            {eyebrow}
          </p>
          <h2 className="mt-1.5 font-serif text-[1.7rem] leading-[1.12] tracking-[-0.03em] sm:text-[2.15rem]">
            {title}
          </h2>
          {description ? (
            <p className="mt-2 max-w-2xl text-[14px] leading-6 text-muted-foreground sm:text-[15px] sm:leading-7">
              {description}
            </p>
          ) : null}
        </div>
      </div>
      {action ? <div className="shrink-0 self-start sm:self-end">{action}</div> : null}
    </div>
  )
}
