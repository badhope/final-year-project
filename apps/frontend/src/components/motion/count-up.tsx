import { useEffect, useRef, useState } from 'react'
import { prefersReducedMotion } from '@/lib/motion'

/**
 * 数字入场：进入视野后从 0 跳到目标值。
 * 读屏始终拿到最终值，动画层 aria-hidden，不跟着数字滚动重复报数。
 */
export function CountUp({
  value,
  duration = 900,
  className,
}: {
  value: number
  duration?: number
  className?: string
}) {
  const ref = useRef<HTMLSpanElement>(null)
  const [display, setDisplay] = useState(0)
  const target = Number.isFinite(value) ? Math.max(0, Math.round(value)) : 0

  useEffect(() => {
    const el = ref.current
    if (!el) return
    if (prefersReducedMotion() || typeof IntersectionObserver === 'undefined') {
      setDisplay(target)
      return
    }
    let frame = 0
    let started = 0
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting) return
        observer.disconnect()
        started = performance.now()
        const step = (now: number) => {
          const t = Math.min(1, (now - started) / duration)
          const eased = 1 - Math.pow(1 - t, 3)
          setDisplay(Math.round(target * eased))
          if (t < 1) frame = requestAnimationFrame(step)
        }
        frame = requestAnimationFrame(step)
      },
      { threshold: 0.35 },
    )
    observer.observe(el)
    return () => {
      observer.disconnect()
      cancelAnimationFrame(frame)
    }
  }, [target, duration])

  const formatted = display.toLocaleString('zh-CN')
  const final = target.toLocaleString('zh-CN')

  return (
    <span ref={ref} className={className}>
      <span className="sr-only">{final}</span>
      <span aria-hidden>{formatted}</span>
    </span>
  )
}
