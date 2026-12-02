// @vitest-environment jsdom
import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { DELAYS, DINNER, DRAWINGS, FARM, MICE } from '@/components/figures/drawings'

const total = (values: number[]) => values.reduce((sum, value) => sum + value, 0)
const textSizes = (markup: string) => [...markup.matchAll(/<text\b[^>]*\bfont-size="([\d.]+)"/gu)].map((match) => Number(match[1]))

describe('drawings that claim a value keep the number in the paper', () => {
  it('0284: the first four minutes of farming', () => {
    expect(FARM.lane).toBe(1553)
    expect(FARM.natural + FARM.lane + FARM.neutral).toBe(2707)
    expect(FARM.withTaiyi).toBe(2884)
  })

  it('0283: 127 mice, 152 at the upper bound', () => {
    expect(total(MICE.map((stage) => stage.solid))).toBe(127)
    expect(total(MICE.map((stage) => stage.solid + stage.more))).toBe(152)
  })

  it('0216 and 0241: minutes to dinner, minutes of delay', () => {
    expect(DINNER).toEqual([12.3, 23.6, 48.5, 31.2])
    expect(DELAYS).toEqual([55, 25, 15, 5])
  })

})

describe('illustrations state no count of their own', () => {
  // A count belongs here only with the place in the work it comes from.
  const SOURCED: Record<string, RegExp> = {
    280: /六级|six/gu, // table 1: the six steps
    328: /2026|表 1|table 1|1950 至 70|1950s to 70s/gu, // title and table 1
  }
  const COUNT = /\d|%|[二三四五六七八九十百两]+(?=[个种档块级滴站条部问只篇阶步])|\b(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|twenty|hundred)\b/iu

  it.each(Object.entries(DRAWINGS).filter(([, drawing]) => drawing!.basis === 'idea'))('%s', (id, drawing) => {
    const { draw: Draw, shows } = drawing!
    const words = [shows.zh, shows.en, ...[false, true].map((en) => renderToStaticMarkup(<svg><Draw large en={en} /></svg>).replace(/<[^>]+>/gu, ' '))]
    for (const text of words) expect(text.replace(SOURCED[id] ?? /$^/u, '')).not.toMatch(COUNT)
  })

  it('the check itself catches the captions that were wrong', () => {
    for (const text of ['同样的十二块，散落与重建', '六档高度的跳高架', '十三个问题，同一个解释', 'Thirteen questions', '< 15%']) expect(text).toMatch(COUNT)
  })
})

describe('every drawing', () => {
  it('has a size check that can read a size', () => {
    expect(textSizes('<text class="fig-t" x="1" font-size="4.6">a</text><text font-size="17">0</text>')).toEqual([4.6, 17])
  })

  it.each(Object.entries(DRAWINGS))('%s says what it shows in both languages and draws at both sizes', (_, drawing) => {
    const { draw: Draw, shows, basis } = drawing!
    expect(shows.zh && shows.en).toBeTruthy()
    expect(['values', 'idea']).toContain(basis)
    for (const large of [false, true]) {
      const markup = renderToStaticMarkup(<svg><Draw large={large} en={large} /></svg>)
      expect(markup).not.toMatch(/NaN|undefined|Infinity/u)
      expect(markup.length).toBeGreaterThan(60)
    }
    // A small figure has no labels, only characters big enough to be part of the drawing.
    const small = renderToStaticMarkup(<svg><Draw large={false} en={false} /></svg>)
    const sizes = textSizes(small)
    expect(sizes).toHaveLength(small.split('<text').length - 1)
    for (const size of sizes) expect(size).toBeGreaterThan(12)
  })
})
