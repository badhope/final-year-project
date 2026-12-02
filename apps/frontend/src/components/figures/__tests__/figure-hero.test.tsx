// @vitest-environment jsdom
import { describe, expect, it } from 'vitest'
import { renderHook } from '@testing-library/react'
import { renderToStaticMarkup } from 'react-dom/server'
import { useTodaysFigures } from '@/components/figures/figure-hero'
import { WorkFigure } from '@/components/figures/work-figure'

const plain = [{ id: 901, title: '普通标题一', discipline: '哲学' }, { id: 902, title: '普通标题二', discipline: '社会学' }]
const quoted = { id: 903, title: '谁才是中路“老六”？', discipline: '社会学' }
const drawn = { id: 329, title: '赛博薪火', discipline: '社会学' }
const todays = (works: typeof plain, loading = false) => renderHook(() => useTodaysFigures(works, loading)).result.current

describe("the home page's figure", () => {
  it('prefers drawn works, then quoted terms, then any work', () => {
    expect(todays([...plain, quoted, drawn]).picks.map((work) => work.id)).toEqual([329])
    expect(todays([...plain, quoted]).picks.map((work) => work.id)).toEqual([903])
    expect(todays(plain).picks.map((work) => work.id).sort()).toEqual([901, 902])
  })

  it('shows the record number when there is nothing else to draw', () => {
    expect(renderToStaticMarkup(<WorkFigure work={plain[0]} large />)).toContain('>0901<')
  })

  it('holds its room only while works are still loading', () => {
    expect(todays([], true).loading).toBe(true)
    expect(todays([], false).loading).toBe(false)
    expect(todays(plain, true).loading).toBe(false)
  })
})
