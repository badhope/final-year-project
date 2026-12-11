import { describe, expect, it } from 'vitest'
import { coverImageSrcSet } from '../cover-image'

describe('coverImageSrcSet', () => {
  it('maps a bundled cover to the 320/800/1600 candidates', () => {
    expect(coverImageSrcSet('/covers/physics-2.jpg')).toBe(
      '/covers/physics-2-320.webp 320w, /covers/physics-2-800.webp 800w, /covers/physics-2.jpg 1600w',
    )
  })

  it('keeps cache-busting query strings only on the original candidate', () => {
    expect(coverImageSrcSet('/covers/physics-2.jpg?v=2')).toContain('/covers/physics-2-320.webp 320w')
    expect(coverImageSrcSet('/covers/physics-2.jpg?v=2')).toContain('/covers/physics-2.jpg?v=2 1600w')
  })

  it('does not invent variants for non-bundled images', () => {
    expect(coverImageSrcSet('/api/catalog/1/img/1')).toBeUndefined()
    expect(coverImageSrcSet(null)).toBeUndefined()
  })
})
