import { describe, expect, it } from 'vitest'
import { dailyDateLabel, dayNumber, quoteForDay, topicForDay } from '../daily-home'

const quotes = [
  { text: '第一条', author: '甲', source: '甲集' },
  { text: '第二条', author: '乙', source: '乙集' },
]

const topics = [
  { id: 1, reply_count: 0, title: '静帖' },
  { id: 2, reply_count: 3, title: '有回应' },
  { id: 3, reply_count: 0, title: '另一张静帖' },
]

describe('daily-home', () => {
  it('uses a stable local-calendar day number', () => {
    expect(dayNumber(new Date(2026, 11, 7)) + 1).toBe(dayNumber(new Date(2026, 11, 8)))
  })

  it('picks the same quote for the same day and rotates on the next day', () => {
    const first = quoteForDay(quotes, new Date(2026, 11, 7))
    expect(quoteForDay(quotes, new Date(2026, 11, 7))).toBe(first)
    expect(quoteForDay(quotes, new Date(2026, 11, 8))).not.toBe(first)
  })

  it('does not silently render an empty quote pool', () => {
    expect(() => quoteForDay([], new Date(2026, 11, 7))).toThrow('daily quote pool is empty')
  })

  it('prefers a topic that actually has replies', () => {
    expect(topicForDay(topics, new Date(2026, 11, 7))?.id).toBe(2)
  })

  it('falls back to the newest topic when nobody has replied', () => {
    expect(topicForDay(topics.map((topic) => ({ ...topic, reply_count: 0 })), new Date(2026, 11, 7))?.id).toBe(1)
  })

  it('returns undefined for an empty forum', () => {
    expect(topicForDay([], new Date(2026, 11, 7))).toBeUndefined()
  })

  it('formats the date in both languages', () => {
    expect(dailyDateLabel(new Date(2026, 11, 7))).toBe('12月7日')
    expect(dailyDateLabel(new Date(2026, 11, 7), true)).toBe('DEC 07')
  })
})
