import type { ReactNode } from 'react'
import { Reveal } from '@/components/motion/reveal'

interface Props {
  title: string
  description?: string
  actions?: ReactNode
  /** cover：用于目录封面屏，标题和说明比普通内页大一档。 */
  size?: 'default' | 'cover'
  /** 页面内再分一层时用 2，避免同一页出现两个 h1。 */
  headingLevel?: 1 | 2
  /** 副文案的额外样式；窄屏需要收紧时用。 */
  descriptionClassName?: string
  /** 页头动作在手机上也贴右上角，不折到标题下方。 */
  actionsInline?: boolean
}

// 页面标题区，所有列表/详情页统一头部
// 窄屏 flex-col：标题在上，actions 在下左对齐；sm+ 横排右对齐
export function PageHeader({
  title,
  description,
  actions,
  size = 'default',
  headingLevel = 1,
  descriptionClassName,
  actionsInline = false,
}: Props) {
  const titleClass =
    size === 'cover'
      ? 'section-title text-[2.3rem] font-semibold leading-[1.08] tracking-[-0.04em] sm:text-[3.4rem]'
      : headingLevel === 2
        ? 'section-title text-[1.4rem] font-semibold tracking-tight sm:text-[1.7rem]'
        : 'section-title type-page font-semibold'
  const titleNode =
    headingLevel === 2 ? (
      <h2 className={titleClass}>
        <span className="page-title-typed">{title}</span>
      </h2>
    ) : (
      <h1 className={titleClass}>
        <span className="page-title-typed">{title}</span>
      </h1>
    )

  return (
    <div
      className={
        size === 'cover'
          ? 'mb-8 flex flex-col items-center gap-3 text-center'
          : actionsInline
            ? 'mb-7 flex flex-row items-start justify-between gap-3'
            : 'mb-7 flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between sm:gap-5'
      }
    >
      <div className={size === 'cover' ? 'mx-auto min-w-0' : 'min-w-0'}>
        {size !== 'cover' && headingLevel === 1 && (
          <span className="page-title-rule" aria-hidden="true" />
        )}
        {titleNode}
        {description && (
          <p
            className={`${
              size === 'cover'
                ? 'mx-auto mt-3 max-w-3xl text-[16px] leading-7 text-muted-foreground sm:text-[17px] sm:leading-8'
                : 'mt-2 max-w-3xl text-[15px] leading-7 text-muted-foreground sm:text-base sm:leading-7'
            }${descriptionClassName ? ` ${descriptionClassName}` : ''}`}
          >
            {description}
          </p>
        )}
      </div>
      {actions && (
        <Reveal direction="right" delay={90} className="flex items-center gap-2 sm:shrink-0">
          {actions}
        </Reveal>
      )}
    </div>
  )
}
