import { Slot } from '@radix-ui/react-slot'
import type { ComponentPropsWithoutRef, CSSProperties } from 'react'
import { cn } from '@/lib/utils'

export type RevealDirection = 'left' | 'right' | 'up'

type RevealProps = ComponentPropsWithoutRef<'div'> & {
  /** 用 asChild 把动效属性合并到已有的 Link / li / article / h1，不额外包一层。 */
  asChild?: boolean
  direction?: RevealDirection
  /** 显式延迟（毫秒）。给了 index 又没给 delay 时，按 index 顺序错峰。 */
  delay?: number
  /** 列表序号；按阅读顺序错峰，不左右摆动。 */
  index?: number
  /** 同一批元素的错峰步长，默认 55ms。 */
  step?: number
  /** 错峰上限，默认 420ms；列表再长也不把最后一屏拖到一秒后。 */
  maxDelay?: number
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
  step = 55,
  maxDelay = 420,
  className,
  style,
  ...props
}: RevealProps) {
  const Comp = asChild ? Slot : 'div'
  // 水漫式入场：按列表顺序自上而下、自左而右错峰，方向由页面声明。
  // 不再用奇偶左右摆动，否则同一行内容会互相抢注意力。
  const resolvedDelay =
    delay ?? (index === undefined ? 0 : Math.min(index * step, maxDelay))
  return (
    <Comp
      data-reveal={direction}
      className={cn('motion-reveal', className)}
      style={{ '--motion-delay': `${resolvedDelay}ms`, ...style } as CSSProperties}
      {...props}
    />
  )
}
