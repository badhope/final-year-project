import { describe, expect, it } from 'vitest'
import { MOBILE_MORE, MOBILE_PRIMARY } from '../mobile-nav'

describe('public entry navigation', () => {
  it('keeps the four primary entries in the mobile drawer, without a bottom bar', () => {
    expect(MOBILE_PRIMARY).toHaveLength(4)
    expect(MOBILE_PRIMARY.map((item) => item.label)).toEqual([
      '首页',
      '作品',
      '论坛',
      '我的',
    ])
  })

  it('keeps collections, activity and reader lists inside Works, not in the drawer', () => {
    const labels = MOBILE_MORE.map((item) => item.label)
    expect(labels).not.toContain('合集')
    expect(labels).not.toContain('动态')
    expect(labels).not.toContain('读者书单')
    expect(labels).toContain('指南')
    expect(labels).toContain('隐私政策')
  })
})
