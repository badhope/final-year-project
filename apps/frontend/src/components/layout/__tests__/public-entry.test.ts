import { describe, expect, it } from 'vitest'
import { MOBILE_MORE, MOBILE_TABS } from '../mobile-nav'

describe('public entry navigation', () => {
  it('keeps five bottom tabs and makes writing a two-choice action', () => {
    expect(MOBILE_TABS).toHaveLength(5)
    expect(MOBILE_TABS.map((tab) => tab.label)).toEqual([
      '首页',
      '作品',
      '写',
      '论坛',
      '我的',
    ])
    expect(MOBILE_TABS.find((tab) => tab.action === 'write')?.label).toBe('写')
  })

  it('puts collections, activity and the guide in the secondary menu', () => {
    const labels = MOBILE_MORE.map((item) => item.label)
    expect(labels).toContain('合集')
    expect(labels).toContain('动态')
    expect(labels).toContain('指南')
    expect(labels).toContain('读者书单')
  })
})
