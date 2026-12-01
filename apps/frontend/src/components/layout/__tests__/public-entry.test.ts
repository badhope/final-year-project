import { describe, expect, it } from 'vitest'
import { MOBILE_MORE, MOBILE_PRIMARY } from '../mobile-nav'

describe('public entry navigation', () => {
  it('keeps the five primary entries in the mobile drawer, without a bottom bar', () => {
    expect(MOBILE_PRIMARY).toHaveLength(5)
    expect(MOBILE_PRIMARY.map((item) => item.label)).toEqual([
      '首页',
      '作品',
      '合集',
      '论坛',
      '我的',
    ])
  })

  it('puts collections, activity and the guide in the secondary menu', () => {
    const labels = MOBILE_MORE.map((item) => item.label)
    expect(labels).toContain('合集')
    expect(labels).toContain('动态')
    expect(labels).toContain('指南')
    expect(labels).toContain('读者书单')
  })
})
