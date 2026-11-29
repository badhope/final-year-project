import { describe, expect, it } from 'vitest'
import { isOverseasReadPath, isPublicReadPath } from '@/lib/access'

describe('public read paths', () => {
  it('opens collection detail to anonymous and overseas readers', () => {
    expect(isPublicReadPath('/collections/1/01')).toBe(true)
    expect(isOverseasReadPath('/collections/1/01')).toBe(true)
    expect(isPublicReadPath('/collections/3/06')).toBe(true)
  })

  it('does not turn the whole collections tree public', () => {
    expect(isPublicReadPath('/collections')).toBe(false)
    expect(isPublicReadPath('/collections/1')).toBe(false)
  })
})
