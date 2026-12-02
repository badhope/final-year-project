import { describe, expect, it } from 'vitest'
import { authorSentence, displayAuthors, rowByline } from '../evidence'

describe('author evidence', () => {
  it('preserves the complete matching sentence and its punctuation', () => {
    expect(authorSentence('摘要：第一句。第二句谈“青年”。尾声。', '青年 乡村')).toBe('第二句谈“青年”。')
    expect(authorSentence('Abstract: We used 2.5 units. “Why?” We checked.', 'why')).toBe('“Why?”')
    expect(authorSentence('“说完了。”下一句。', 'missing')).toBe('“说完了。”')
  })
  it('keeps blank and placeholder summaries out of brackets', () => {
    for (const s of [null, '  ', '摘要：暂无', '无。']) expect(authorSentence(s)).toBeNull()
  })
  it('cleans a displayed byline and surfaces an otherwise hidden author match', () => {
    const names = displayAuthors([' 佳禾1、图灵1*', 'Zoe ， Leeo.H', 'Studio54'])
    expect(names).toEqual(['佳禾', '图灵', 'Zoe', 'Leeo.H', 'Studio54'])
    expect(rowByline(names, ['leeo'], 'zh')).toBe('佳禾、图灵、Leeo.H 等 5 人')
  })
})
