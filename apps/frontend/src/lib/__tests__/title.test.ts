import { describe, expect, it } from 'vitest'
import { titlePhrases } from '@/lib/title'

describe('title phrases', () => {
  it('breaks where the author paused and loses nothing', () => {
    const title = '刚柔并“寄”：纤维素添加剂对 PEO 聚合物基固态电解质的恶化效应及机制（2026）'
    const parts = titlePhrases(title)
    expect(parts.join('')).toBe(title)
    expect(parts[0]).toBe('刚柔并“寄”：')
    expect(titlePhrases('Plain title')).toEqual(['Plain title'])
  })
})
