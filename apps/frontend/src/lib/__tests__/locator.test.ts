import { describe, expect, it } from 'vitest'
import { locatePassage, numberedParagraphs, parseLocator, passageHash } from '../locator'

describe('research paragraph addresses', () => {
  it('numbers manuscript prose consistently and omits non-body material', () => {
    const el = document.createElement('article')
    el.innerHTML = '<h2>Start</h2><p>One.</p><ul><li><p>Item</p></li></ul><div class="md-abstract"><p>Summary</p></div><p class="md-caption">Fig 1</p><p>Two.</p><section id="refs"><p>Reference</p></section>'
    expect(numberedParagraphs(el).map((p) => p.element.textContent)).toEqual(['One.', 'Two.'])
    expect(passageHash(' A\n B ')).toBe(passageHash('A B'))
  })
  it('finds moved text, reports changes, and rejects unbounded input', () => {
    const items = [1, 2, 3].map((number) => ({ number, hash: passageHash(String(number)) }))
    expect(locatePassage(items, { number: 3, hash: items[0].hash })).toEqual({ number: 1, changed: false })
    expect(locatePassage(items, { number: 3, hash: '000000' })).toEqual({ number: 3, changed: true })
    expect(parseLocator('3.k9f2a1')).toEqual({ number: 3, hash: 'k9f2a1' })
    expect(parseLocator('3.some text')).toBeNull()
    expect(parseLocator('0.000000')).toBeNull()
  })
})
