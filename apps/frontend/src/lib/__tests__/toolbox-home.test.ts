import { describe, expect, it } from 'vitest'

import { localDayIndex, pickDailyToolbox, type HomeToolboxItem } from '../toolbox-home'

function tool(id: number, category: string, sortOrder = id): HomeToolboxItem {
  return { id, category, sort_order: sortOrder }
}

const shelf: HomeToolboxItem[] = [
  tool(1, 'finder'),
  tool(2, 'finder'),
  tool(3, 'finder'),
  tool(4, 'tool'),
  tool(5, 'tool'),
  tool(6, 'data'),
  tool(7, 'course'),
  tool(8, 'course'),
  tool(9, 'course'),
  tool(10, 'course'),
  tool(11, 'course'),
]

describe('pickDailyToolbox', () => {
  it('每类各取一条，顺序固定', () => {
    const picks = pickDailyToolbox(shelf, 100)
    expect(picks.map((p) => p.category)).toEqual(['finder', 'tool', 'data', 'course'])
  })

  it('同一天结果稳定，第二天换一条', () => {
    const monday = pickDailyToolbox(shelf, 100).map((p) => p.id)
    const again = pickDailyToolbox(shelf, 100).map((p) => p.id)
    const tuesday = pickDailyToolbox(shelf, 101).map((p) => p.id)
    expect(again).toEqual(monday)
    expect(tuesday).not.toEqual(monday)
  })

  it('天数走满一圈，某一类里的每条都上过首页', () => {
    const seen = new Set<number>()
    for (let day = 0; day < 5; day += 1) {
      for (const pick of pickDailyToolbox(shelf, day)) {
        if (pick.category === 'course') seen.add(pick.id)
      }
    }
    expect([...seen].sort((a, b) => a - b)).toEqual([7, 8, 9, 10, 11])
  })

  it('不改动传入的数组顺序', () => {
    const before = shelf.map((item) => item.id)
    pickDailyToolbox(shelf, 3)
    expect(shelf.map((item) => item.id)).toEqual(before)
  })

  it('空分类直接跳过，不塞占位卡', () => {
    const picks = pickDailyToolbox([tool(1, 'finder'), tool(2, 'tool')], 7)
    expect(picks.map((p) => p.category)).toEqual(['finder', 'tool'])
  })

  it('客户端不占首页四格', () => {
    const picks = pickDailyToolbox([...shelf, tool(12, 'client')], 100)
    expect(picks).toHaveLength(4)
    expect(picks.some((p) => p.category === 'client')).toBe(false)
  })
})

describe('localDayIndex', () => {
  it('同一天的任何时刻都落在同一个序号', () => {
    const morning = new Date(2026, 11, 10, 7, 30)
    const night = new Date(2026, 11, 10, 23, 59)
    expect(localDayIndex(morning)).toBe(localDayIndex(night))
  })

  it('第二天序号加一', () => {
    const today = new Date(2026, 11, 10, 12)
    const tomorrow = new Date(2026, 11, 11, 0, 1)
    expect(localDayIndex(tomorrow)).toBe(localDayIndex(today) + 1)
  })
})
