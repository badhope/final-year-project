import type { ReactNode } from 'react'
import { Masthead, useNestedPage } from '@/components/layout/masthead'

interface Props {
  title: string
  description?: string
  actions?: ReactNode
  /** A row above the title that leads to neighbouring pages. */
  back?: ReactNode
  /** Page tabs, drawn on the edge of the board. Only the first heading of a page has them. */
  tabs?: ReactNode
  /** 页面内再分一层时用 2，避免同一页出现两个 h1。 */
  headingLevel?: 1 | 2
}

/**
 * 全站统一的页面标题。一级标题进入顶部的板面；页面内部（后台子页、工作台面板）
 * 再用时，自动降为分节标题，所以一个页面永远只有一块标题板。
 */
export function PageHeader({ title, description, actions, back, tabs, headingLevel = 1 }: Props) {
  const nested = useNestedPage()
  if (headingLevel === 1 && !nested) {
    return <Masthead title={title} note={description} actions={actions} back={back}>{tabs}</Masthead>
  }
  return (
    <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between sm:gap-6">
      <div className="min-w-0">
        <h2 className="text-[22px] font-bold leading-snug tracking-[-0.02em]">{title}</h2>
        {description && <p className="mt-1 max-w-3xl text-sm leading-6 text-muted-foreground">{description}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2 sm:shrink-0">{actions}</div>}
    </div>
  )
}
