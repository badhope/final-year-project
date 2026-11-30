import type { CSSProperties } from 'react'

/** 统一判断减少动效；jsdom 里可能没有 matchMedia，不能直接调用。 */
export function prefersReducedMotion(): boolean {
  return (
    typeof window !== 'undefined' &&
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  )
}

/** 只给 .motion-reveal 用，避免 inline transitionDelay 把 hover 的颜色过渡也拖慢。 */
export function motionDelay(ms: number): CSSProperties {
  return { '--motion-delay': `${ms}ms` } as CSSProperties
}
