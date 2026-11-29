import { describe, expect, it } from 'vitest'
import { issueIntro, issueNo, issueTitle } from '@/lib/issue-meta'

describe('issue meta', () => {
  it('pads issue numbers without inventing leading zeros twice', () => {
    expect(issueNo('1')).toBe('01')
    expect(issueNo('07')).toBe('07')
  })

  it('has an intro for every named collection', () => {
    for (const issue of ['01', '02', '03', '04', '05', '06', '07']) {
      expect(issueTitle(issue)).not.toBe('当前批次')
      expect(issueIntro(issue)).not.toContain('还没有写说明')
    }
  })

  it('falls back for unknown collections', () => {
    expect(issueTitle('99')).toBe('当前批次')
    expect(issueIntro('99')).toContain('还没有写说明')
    expect(issueTitle('99', 'en')).toBe('Current batch')
    expect(issueIntro('99', 'en')).toContain('No note')
  })

  it('has English for the seven live collections', () => {
    for (const issue of ['01', '02', '03', '04', '05', '06', '07']) {
      expect(issueTitle(issue, 'en')).not.toBe('Current batch')
      expect(issueIntro(issue, 'en')).not.toContain('No note')
    }
  })
})
