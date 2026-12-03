import { describe, expect, it } from 'vitest'
import { headingFor, layerName, layers, layersSummary, project, stackBox, VIEW, worksFromToday, type WorkStructure } from '@/lib/layers'

const shape: WorkStructure = {
  minutes: 8,
  sections: [
    { title: '摘要', role: 'front', parts: 1, blocks: [[0, 0, 20, 30]] },
    { title: '1 引言', role: 'body', parts: 1, blocks: [[0, 2, 100], [1], [2, 4, 3], [3], [4], [6, 5]] },
    { title: '2 结果', role: 'body', parts: 1, blocks: [[0, 0, 200], [5, 0, 50]] },
    { title: '参考文献', role: 'back', parts: 3, blocks: [[0, 0, 100], [1], [0, 0, 0]] },
  ],
}

/** Length of every stroke in a path of horizontal segments. */
const drawn = (path: string) => [...path.matchAll(/h([\d.]+)/g)].reduce((sum, [, length]) => sum + Number(length), 0)

describe('layers of a manuscript', () => {
  const stack = layers(shape)

  it('makes one board per section and keeps the author’s headings', () => {
    expect(stack.map((layer) => layer.title)).toEqual(['摘要', '1 引言', '2 结果', '参考文献'])
  })

  it('draws sentences to scale with each other', () => {
    const [summary, intro] = stack.map((layer) => drawn(layer.trace))
    expect(intro / summary).toBeGreaterThan(1.9)
    expect(intro / summary).toBeLessThan(2.15)
    expect(stack.map((layer) => Number(layer.share.toFixed(2)))).toEqual([0.1, 0.2, 0.5, 0.2])
  })

  it('shows every table, formula, image and code block once', () => {
    expect(stack[1].components.map((part) => part.kind)).toEqual(['table', 'formula', 'image', 'code'])
    expect(stack[1].pads).toHaveLength(2)
  })

  it('keeps the same outline whatever the detail', () => {
    const ratio = (rows: number) => { const all = layers(shape, rows); return all[2].depth / all[0].depth }
    expect(ratio(15) / ratio(34)).toBeGreaterThan(0.6)
  })

  it('stays inside its box at any turn of the view', () => {
    for (const turn of [24, 33, 42]) {
      const view = { ...VIEW, turn }
      const box = stackBox(stack, view)
      stack.forEach((layer, index) => {
        const { corner, low, left } = project(layer, index, view)
        expect(corner[0]).toBeLessThanOrEqual(box.right)
        expect(low[1]).toBeLessThanOrEqual(box.bottom)
        expect(left).toBeGreaterThanOrEqual(box.left)
      })
    }
  })

  it('survives a work with no measurable text', () => {
    const [only] = layers({ minutes: 1, sections: [{ title: '', role: 'body', parts: 1, blocks: [[4]] }] })
    expect(Number.isFinite(only.share)).toBe(true)
    expect(only.depth).toBeGreaterThan(0)
  })

  it('says what is in the drawing in both languages', () => {
    expect(layersSummary(shape, false)).toBe('6 节，1 张表，1 幅图，1 个公式，约 8 分钟')
    expect(layersSummary(shape, true)).toBe('6 sections, 1 table, 1 image, 1 formula, about 8 min')
    expect(layerName(stack[3], false)).toBe('参考文献 等 3 节')
    expect(layerName(stack[3], true)).toBe('参考文献 + 2 more')
    expect(layerName({ title: '', parts: 1, role: 'body' }, true)).toBe('Opening')
  })
})

describe('finding the section a board stands for', () => {
  const headings = [{ text: '引言', level: 2 }, { text: '2 结果', level: 2 }, { text: '参考文献', level: 2 }]
  it('matches headings whose numbering the reader page has dropped', () => {
    expect(headingFor({ title: '1 引言' }, headings)?.text).toBe('引言')
    expect(headingFor({ title: '2 结果' }, headings)?.text).toBe('2 结果')
    expect(headingFor({ title: '3 讨论' }, headings)).toBeUndefined()
    expect(headingFor({ title: '' }, headings)).toBeUndefined()
  })
})

describe('the work of the day', () => {
  const works = [1, 2, 3, 4, 5]
  it('is the same all day and moves on by one', () => {
    const morning = worksFromToday(works, 3, new Date(2026, 11, 2, 1))
    expect(worksFromToday(works, 3, new Date(2026, 11, 2, 23))).toEqual(morning)
    expect(worksFromToday(works, 3, new Date(2026, 11, 3, 12))[0]).toBe(morning[1])
    expect(worksFromToday([], 3)).toEqual([])
  })
})
