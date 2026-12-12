import { describe, expect, it } from 'vitest'
import { mediaThumb } from '@/lib/media'

describe('mediaThumb', () => {
  it('adds a width query to local media URLs', () => {
    expect(mediaThumb('/api/media/images/abc.png', 96)).toBe('/api/media/images/abc.png?w=96')
    expect(mediaThumb('https://rubbish.argjiemi.cn/api/media/images/abc.png', 48)).toBe(
      'https://rubbish.argjiemi.cn/api/media/images/abc.png?w=48',
    )
  })

  it('preserves existing query and hash', () => {
    expect(mediaThumb('/api/media/images/abc.png?v=2#top', 64)).toBe(
      '/api/media/images/abc.png?v=2&w=64#top',
    )
  })

  it('leaves static covers and external images alone', () => {
    expect(mediaThumb('/covers/physics-1.jpg', 96)).toBe('/covers/physics-1.jpg')
    expect(mediaThumb('https://example.com/avatar.png', 96)).toBe('https://example.com/avatar.png')
    expect(mediaThumb('/api/media/images/abc.gif', 96)).toBe('/api/media/images/abc.gif')
    expect(mediaThumb(null, 96)).toBeUndefined()
  })
})
