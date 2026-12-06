import type { ReactNode, ElementType, CSSProperties } from 'react'
import { cn } from '@/lib/utils'

/**
 * 分节入场：只挂统一的 motion-reveal 标记，由 ScrollMotion 按视口顺序
 * 从上往下揭示。动画不依赖 React 状态，也不把正文藏到 opacity:0；
 * 关闭动效或禁用 JS 时内容仍然可读。
 */
export function RevealSection({
  as = 'section',
  className,
  children,
  delay = 0,
  style,
  id,
}: {
  as?: ElementType
  className?: string
  children?: ReactNode
  delay?: number
  style?: CSSProperties
  id?: string
}) {
  const Comp = as
  return (
    <Comp
      id={id}
      className={cn('motion-reveal', className)}
      data-reveal="up"
      style={{ ...style, '--motion-delay': `${delay}ms` } as CSSProperties}
    >
      {children}
    </Comp>
  )
}
