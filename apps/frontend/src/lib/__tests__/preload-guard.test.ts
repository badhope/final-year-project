import { describe, expect, it } from 'vitest'
import { PRELOAD_WINDOW_MS, decidePreloadReload } from '../preload-guard'

describe('decidePreloadReload', () => {
  it('第一次遇到就刷新，并记 1 次', () => {
    const d = decidePreloadReload(null, 1000)
    expect(d.reload).toBe(true)
    expect(d.next).toEqual({ n: 1, t: 1000 })
  })

  it('窗口内第二次仍然刷新（老页面换到新版本常见的连续两次懒加载）', () => {
    const d = decidePreloadReload(JSON.stringify({ n: 1, t: 1000 }), 1500)
    expect(d.reload).toBe(true)
    expect(d.next).toEqual({ n: 2, t: 1000 })
  })

  it('第三次不再刷新，交给错误边界', () => {
    const d = decidePreloadReload(JSON.stringify({ n: 2, t: 1000 }), 2000)
    expect(d.reload).toBe(false)
    expect(d.next).toEqual({ n: 2, t: 1000 })
  })

  it('超过 60 秒视为新一轮，计数重置', () => {
    const d = decidePreloadReload(JSON.stringify({ n: 2, t: 1000 }), 1000 + PRELOAD_WINDOW_MS + 1)
    expect(d.reload).toBe(true)
    expect(d.next).toEqual({ n: 1, t: 1000 + PRELOAD_WINDOW_MS + 1 })
  })

  it('存储被写坏时从头计数，不卡死', () => {
    const d = decidePreloadReload('{not-json', 5000)
    expect(d.reload).toBe(true)
    expect(d.next.n).toBe(1)
  })

  it('字段类型不对时也按新的一轮处理', () => {
    const d = decidePreloadReload(JSON.stringify({ n: '2', t: null }), 6000)
    expect(d.reload).toBe(true)
    expect(d.next.n).toBe(1)
  })
})
