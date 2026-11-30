import { useEffect, useRef, useState } from 'react'
import { cn } from '@/lib/utils'
import { prefersReducedMotion } from '@/lib/motion'

/**
 * 打字机式小标题。
 * 全量文本用 sr-only 给读屏，视觉层留一个同尺寸的透明占位，避免逐字出现时推挤旁边元素。
 */
export function TypewriterText({
  text,
  className,
  speed = 52,
  delay = 0,
}: {
  text: string
  className?: string
  speed?: number
  delay?: number
}) {
  const ref = useRef<HTMLSpanElement>(null)
  const [count, setCount] = useState(0)
  const [started, setStarted] = useState(false)

  useEffect(() => {
    const el = ref.current
    if (!el) return
    if (prefersReducedMotion() || typeof IntersectionObserver === 'undefined') {
      setCount(text.length)
      return
    }
    let timer = 0
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting) return
        observer.disconnect()
        timer = window.setTimeout(() => {
          setStarted(true)
          let i = 0
          const step = () => {
            i += 1
            setCount(i)
            if (i < text.length) timer = window.setTimeout(step, speed)
          }
          step()
        }, delay)
      },
      { threshold: 0.2 },
    )
    observer.observe(el)
    return () => {
      observer.disconnect()
      window.clearTimeout(timer)
    }
  }, [text, speed, delay])

  const done = count >= text.length

  return (
    <span ref={ref} className={cn('relative inline-block align-baseline', className)}>
      <span className="sr-only">{text}</span>
      <span aria-hidden className="invisible">
        {text}
      </span>
      <span aria-hidden className="absolute inset-0 whitespace-pre">
        {text.slice(0, count)}
        {!done && started ? <span className="typewriter-caret" /> : null}
      </span>
    </span>
  )
}
