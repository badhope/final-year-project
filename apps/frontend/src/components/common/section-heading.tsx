import type { ReactNode } from 'react'
import { cn } from '@/lib/utils'

/** The heading of one sheet: what this group is, and at most one way onward. */
export function SectionHeading({ title, description, action, className }: {
  title: string
  description?: string
  action?: ReactNode
  className?: string
}) {
  return (
    <div className={cn('sheet-head', className)}>
      <h2>{title}</h2>
      {action}
      {description ? <p>{description}</p> : null}
    </div>
  )
}
