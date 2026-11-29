import { afterEach, describe, expect, it } from 'vitest'
import {
  lastOpened,
  minutesLabel,
  readingMinutes,
  readingOrigin,
  rememberOpened,
  takeReturnFocus,
} from '@/lib/first-lines'
import { translateText } from '@/lib/i18n'

describe('first lines: reading time', () => {
  it('matches the server estimate for Han and Latin text', () => {
    // Same cases as apps/backend/tests/test_explore_first_lines_122.py
    expect(readingMinutes('字'.repeat(800))).toBe(2)
    expect(readingMinutes(Array(690).fill('word').join(' '))).toBe(3)
    expect(readingMinutes('short')).toBe(1)
    expect(readingMinutes('')).toBe(1)
  })

  it('labels minutes as one string the translator can match', () => {
    expect(minutesLabel(3)).toBe('约 3 分钟')
    expect(translateText('约 3 分钟', 'en')).toBe('3 min read')
    expect(translateText('桌上最新的 1 篇，加起来约 1 分钟。', 'en')).toBe('The newest piece, about 1 minute in all.')
    expect(translateText('桌上最新的 4 篇，加起来约 9 分钟。', 'en')).toBe(
      'The newest 4 pieces, about 9 minutes in all.',
    )
    expect(translateText('2 条页边讨论', 'en')).toBe('2 margin threads')
    expect(translateText('展开其余 47 条', 'en')).toBe('Show 47 more')
  })
})

describe('first lines: the way back', () => {
  afterEach(() => window.sessionStorage.clear())

  it('only accepts known origins', () => {
    expect(readingOrigin('home')).toBe('home')
    expect(readingOrigin('explore')).toBe('explore')
    expect(readingOrigin('elsewhere')).toBeNull()
    expect(readingOrigin(undefined)).toBeNull()
  })

  it('remembers what was opened and hands focus back exactly once', () => {
    rememberOpened(7, 'home', 'At five forty the person beside me folded a paper timetable into a boat.')
    expect(lastOpened()).toMatchObject({ id: 7, from: 'home', focus: true })
    expect(takeReturnFocus()).toBe(7)
    expect(takeReturnFocus()).toBeNull()
    // the "just read" marker survives after focus has been used
    expect(lastOpened()).toMatchObject({ id: 7, focus: false })
  })

  it('forgets after six hours', () => {
    window.sessionStorage.setItem(
      'rubbish.firstLines.lastOpened',
      JSON.stringify({ id: 3, from: 'explore', opening: null, at: Date.now() - 7 * 3600_000, focus: true }),
    )
    expect(lastOpened()).toBeNull()
    expect(takeReturnFocus()).toBeNull()
  })
})
