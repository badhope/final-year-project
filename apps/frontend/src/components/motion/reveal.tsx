import { Slot } from '@radix-ui/react-slot'
import type { ComponentPropsWithoutRef, CSSProperties } from 'react'
import { cn } from '@/lib/utils'

export type RevealDirection = 'left' | 'right' | 'up'

type RevealProps = ComponentPropsWithoutRef<'div'> & {
  /** 用 asChild 把动效属性合并到已有的 Link / li / article / h1，不额外包一层。 */
  asChild?: boolean
  direction?: RevealDirection
  /** 显式延迟（毫秒）。给了 index 又没给 delay 时，按奇偶自动错峰。 */
  delay?: number
  /** 列表序号；偶左奇右，避免每个页面重复写 index % 2 的三元表达式。 */
  index?: number
  /** 奇偶错峰的步长，默认 60ms。 */
  step?: number
}

/**
 * 滚动入场的统一入口。
 * 页面只声明方向和顺序，位移、延迟、减少动效由 CSS 与 ScrollMotion 统一处理。
 */
export function Reveal({
  asChild = false,
  direction = 'up',
  delay,
  index,
  step = 60,
  className,
  style,
  ...props
}: RevealProps) {
  const Comp = asChild ? Slot : 'div'
  const resolvedDirection = index === undefined ? direction : index % 2 === 0 ? 'left' : 'right'
  const resolvedDelay = delay ?? (index === undefined ? 0 : (index % 2) * step)
  return (
    <Comp
      data-reveal={resolvedDirection}
      className={cn('motion-reveal', className)}
      style={{ '--motion-delay': `${resolvedDelay}ms`, ...style } as CSSProperties}
      {...props}
    />
  )
}
