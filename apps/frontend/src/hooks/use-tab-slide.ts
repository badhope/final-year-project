import { useLayoutEffect, useRef } from 'react'

const ACTIVE = '[aria-pressed=true], [aria-selected=true], [data-active=true]'
/** Where each row of tabs last stood, so the cut-out can travel even when the page behind it is replaced. */
const last = new Map<string, { x: number; w: number }>()

/**
 * The open tab is a cut-out that slides to the tab just pressed. The tab itself changes at once;
 * the slide is a CSS transition, so pressing another one mid-way simply turns it round.
 */
export function useTabSlide<T extends HTMLElement>(name: string) {
  const ref = useRef<T>(null)
  useLayoutEffect(() => {
    const row = ref.current
    const tab = row?.querySelector<HTMLElement>(ACTIVE)
    if (!row) return
    const place = (to: { x: number; w: number }) => {
      row.style.setProperty('--tab-x', `${to.x}px`)
      row.style.setProperty('--tab-w', `${to.w}px`)
    }
    const next = tab ? { x: tab.offsetLeft, w: tab.offsetWidth } : { x: 0, w: 0 }
    const before = last.get(name)
    const moved = !before || before.x !== next.x || before.w !== next.w
    if (row.dataset.slide !== 'on') {
      row.dataset.slide = 'still'
      place(before?.w ? before : next)
      void row.offsetWidth
      row.dataset.slide = 'on'
    }
    place(next)
    last.set(name, next)
    if (moved && tab && row.scrollWidth > row.clientWidth) {
      row.scrollTo({ left: next.x + next.w / 2 - row.clientWidth / 2, behavior: before && !window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'smooth' : 'instant' })
    }
  })
  useLayoutEffect(() => {
    const row = ref.current
    if (!row || typeof ResizeObserver === 'undefined') return
    // Counts arrive and fonts load after the first paint; follow them without a slide.
    const observer = new ResizeObserver(() => {
      const tab = row.querySelector<HTMLElement>(ACTIVE)
      if (!tab) return
      row.style.setProperty('--tab-x', `${tab.offsetLeft}px`)
      row.style.setProperty('--tab-w', `${tab.offsetWidth}px`)
      last.set(name, { x: tab.offsetLeft, w: tab.offsetWidth })
    })
    for (const child of row.children) observer.observe(child)
    return () => observer.disconnect()
  }, [name])
  return ref
}
