import { describe, expect, it } from 'vitest'
import { pathSource, resolveTrafficSource } from '@/lib/traffic-source'

describe('traffic source classification', () => {
  it('classifies the main entry routes', () => {
    expect(pathSource('/')).toBe('home')
    expect(pathSource('/search?q=县域')).toBe('search')
    expect(pathSource('/explore?tab=following')).toBe('following')
    expect(pathSource('/explore?tab=resources')).toBe('internal')
    expect(pathSource('/series/7')).toBe('series')
    expect(pathSource('/catalog/12')).toBe('internal')
  })

  it('prefers same-tab previous route over the original document referrer', () => {
    expect(resolveTrafficSource('/', 'https://example.com/a', 'https://rubbish.test')).toBe(
      'home',
    )
    expect(
      resolveTrafficSource('/explore?tab=following', null, 'https://rubbish.test'),
    ).toBe('following')
  })

  it('falls back to external, same-origin, or direct without a previous route', () => {
    expect(resolveTrafficSource(null, 'https://example.com/a', 'https://rubbish.test')).toBe(
      'external',
    )
    expect(
      resolveTrafficSource(null, 'https://rubbish.test/search?q=x', 'https://rubbish.test'),
    ).toBe('search')
    expect(resolveTrafficSource(null, null, 'https://rubbish.test')).toBe('direct')
    expect(resolveTrafficSource(null, 'not a url', 'https://rubbish.test')).toBe('direct')
  })
})
