import { useLayoutEffect } from 'react'
import { prefersReducedMotion } from '@/lib/motion'

/**
 * 页面级滚动入场。元素只写 data-reveal="left|right|up"，这里统一观察。
 * 所有可见状态只加一次，回滚不重播；prefers-reduced-motion 时直接全部显示。
 */
export function ScrollMotion() {
  useLayoutEffect(() => {
    if (typeof window === 'undefined') return
    const reduced = prefersReducedMotion()
    const revealAll = () => {
      document.querySelectorAll('.motion-reveal').forEach((el) => el.classList.add('is-visible'))
    }
    if (reduced || typeof IntersectionObserver === 'undefined') {
      revealAll()
      return
    }

    const observed = new WeakSet<Element>()
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (!entry.isIntersecting) continue
          entry.target.classList.add('is-visible')
          observer.unobserve(entry.target)
        }
      },
      { threshold: 0.16, rootMargin: '0px 0px -6% 0px' },
    )

    const scan = () => {
      document.querySelectorAll('.motion-reveal:not(.is-visible)').forEach((el) => {
        if (observed.has(el)) return
        observed.add(el)
        observer.observe(el)
      })
    }

    scan()
    const mutations = new MutationObserver(scan)
    mutations.observe(document.body, { childList: true, subtree: true })
    return () => {
      mutations.disconnect()
      observer.disconnect()
    }
  }, [])

  return null
}
