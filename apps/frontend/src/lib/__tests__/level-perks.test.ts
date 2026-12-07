import { describe, expect, it } from 'vitest'
import { frameText, levelFrameKeys, LEVEL_FRAMES } from '@/lib/growth'

describe('level display perks', () => {
  it('unlocks frames at the same thresholds the backend uses', () => {
    expect(levelFrameKeys(4)).toEqual([])
    expect(levelFrameKeys(5)).toEqual(['level-brass'])
    expect(levelFrameKeys(8)).toEqual(['level-brass', 'level-silver'])
    expect(levelFrameKeys(10)).toEqual(['level-brass', 'level-silver', 'level-lamp'])
  })

  it('has a display name for every level frame', () => {
    for (const frame of LEVEL_FRAMES) {
      expect(frameText(frame.key, 'zh')).toBe(frame.zh)
      expect(frameText(frame.key, 'en')).toBe(frame.en)
    }
  })
})
