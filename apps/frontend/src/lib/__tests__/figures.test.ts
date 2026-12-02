import { describe, expect, it } from 'vitest'
import { familyForToday, figureFamily, figuresForToday, quotedTerm, termSize, titlePhrases } from '@/lib/figures'
import { essayGenreLabel } from '@/lib/essay-genres'
import { authorSentence } from '@/lib/evidence'

describe('figure colour', () => {
  it('follows the topic and has a fallback', () => {
    expect(figureFamily('心理学')).toBe('mind')
    expect(figureFamily('哲学')).toBe('mind')
    expect(figureFamily('生态与环境科学')).toBe('life')
    expect(figureFamily('物理与宇宙学')).toBe('earth')
    expect(figureFamily('信息科学')).toBe('system')
    expect(figureFamily('人文与文化研究')).toBe('culture')
    expect(figureFamily('社会学')).toBe('society')
    expect(figureFamily(null)).toBe('society')
  })

  it('holds one colour all day on the signed-out cover', () => {
    expect(familyForToday(new Date(2026, 11, 2, 0, 5))).toBe(familyForToday(new Date(2026, 11, 2, 23, 55)))
    expect(familyForToday(new Date(2026, 11, 2, 12))).not.toBe(familyForToday(new Date(2026, 11, 3, 12)))
  })
})

describe("today's figures", () => {
  const works = [{ id: 1, discipline: '社会学' }, { id: 2, discipline: '管理学' }, { id: 3, discipline: '哲学' }, { id: 4, discipline: '信息科学' }]

  it('uses only the works it is given and keeps neighbours in different colours where it can', () => {
    const picks = figuresForToday(works, 4, new Date(2026, 11, 2))
    expect(picks.map((work) => work.id).sort()).toEqual([1, 2, 3, 4])
    expect(figureFamily(picks[0].discipline)).not.toBe(figureFamily(picks[1].discipline))
    expect(figuresForToday([], 6)).toEqual([])
  })

  it('starts with another work the next day', () => {
    expect(figuresForToday(works, 1, new Date(2026, 11, 2))[0].id).not.toBe(figuresForToday(works, 1, new Date(2026, 11, 3))[0].id)
  })
})

describe('words taken from a title', () => {
  it("finds a short term in the author's own quotation marks", () => {
    expect(quotedTerm('谁才是中路“老六”？——安琪拉与妲己的技能文本比较')).toBe('老六')
    expect(quotedTerm('《文明 VI》怎样写出一个文明')).toBe('文明 VI')
    expect(quotedTerm('“一支笔、一个晚上、一个奇迹”，一座城会更亮吗')).toBeNull()
    expect(quotedTerm('AI 能取代导师吗？')).toBeNull()
  })

  it('measures Latin letters narrower than Chinese characters', () => {
    expect(termSize('老六')).toBe(2)
    expect(termSize('VI')).toBeLessThan(2)
  })

  it.each([
    '从纳征到行情：中国彩礼功能变异的历史演变（西周—2026）',
    '家园消失，民俗延续 ——基于《你的名字》中彗星灾害后系守镇民俗保存状况的文本调查',
    'Parent–Child Entanglement Under a Fragile Personality Structure: A Case',
    '（未完',
    '：开头就是标点',
  ])('breaks lines at pauses without changing the title: %s', (title) => {
    expect(titlePhrases(title).join('')).toBe(title)
  })

  it('keeps a year range whole', () => {
    expect(titlePhrases('从纳征到行情：中国彩礼功能变异的历史演变（西周—2026）')).toEqual(['从纳征到行情：', '中国彩礼功能变异的历史演变', '（西周—2026）'])
  })
})

describe('labels stay true to the record', () => {
  it('never invents a genre', () => {
    expect(essayGenreLabel('joke')).toBe('荒诞整活')
    expect(essayGenreLabel(null)).toBe('自由创作')
    expect(essayGenreLabel('unknown')).toBe('自由创作')
  })

  it("drops bold marks but not the author's words", () => {
    expect(authorSentence('**问题**：彩礼为何变成价格？**方法**：长时段分析。')).toBe('问题：彩礼为何变成价格？')
    expect(authorSentence('这是**两处**不同的**重点**。')).toBe('这是两处不同的重点。')
    expect(authorSentence('A **bold claim** here.')).toBe('A bold claim here.')
  })

  it.each([
    '用 `x**2 + y**2` 求距离。',
    '用 ``x**2 + y**2`` 求距离。',
    '距离是 x**2 + y**2。',
    '星号 ** 单独出现 ** 时不动。',
  ])('keeps code, exponents and loose asterisks: %s', (summary) => {
    expect(authorSentence(summary)).toBe(summary)
  })

  it('drops the marks around bold text that holds code, and keeps the code', () => {
    expect(authorSentence('**核心是 `x**2`**，其余从略。')).toBe('核心是 `x**2`，其余从略。')
  })
})
