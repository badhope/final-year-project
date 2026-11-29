import { forwardRef, type ReactNode } from 'react'
import { fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { FirstLineCard } from '@/hooks/api/use-first-lines'
import { FirstLinesIndex } from '@/components/discovery/first-lines-index'
import { lastOpened } from '@/lib/first-lines'

vi.mock('@tanstack/react-router', () => ({
  Link: forwardRef<HTMLAnchorElement, Record<string, unknown> & { children?: ReactNode }>(function Link(
    { to, params, search, children, ...rest },
    ref,
  ) {
    let href = String(to)
    for (const [key, value] of Object.entries((params as Record<string, string>) ?? {})) href = href.replace(`$${key}`, value)
    const query = new URLSearchParams((search as Record<string, string>) ?? {}).toString()
    return (
      <a ref={ref} href={query ? `${href}?${query}` : href} {...(rest as object)}>
        {children as ReactNode}
      </a>
    )
  }),
}))

const FERRY: FirstLineCard = {
  id: 1,
  title: 'The last ferry leaves at six',
  author_name: 'Rowan Xu',
  content_track: 'essay',
  content_genre: 'essay',
  discipline: 'humanities',
  year: 2026,
  note: 'Three crossings, a broken timetable and the notes I nearly left out.',
  opening: 'At five forty the person beside me folded a paper timetable into a boat.',
  lang: 'en',
  reading_minutes: 1,
  margin_count: 2,
  margin_latest: { topic_id: 9, title: 'Why keep the paper boat?', quote: 'I drew both in the margin.' },
}
const LONG: FirstLineCard = {
  ...FERRY,
  id: 2,
  title: 'A long walk',
  opening: 'The road kept going.',
  reading_minutes: 12,
  margin_count: 0,
  margin_latest: null,
}

describe('FirstLinesIndex', () => {
  afterEach(() => window.sessionStorage.clear())

  it('leads with the opening line, minutes and the conversation, and links with its origin', () => {
    render(<FirstLinesIndex items={[FERRY, LONG]} from="home" variant="home" totalWorks={2} showsOpenings />)
    const link = screen.getByRole('link', { name: FERRY.opening! })
    expect(link).toHaveAttribute('href', '/catalog/1?from=home')
    // the opening is the author's words: marked with their language, never translated
    expect(link.querySelector('[data-i18n-skip]')).toHaveAttribute('lang', 'en')
    expect(screen.getByText('2 条页边讨论')).toBeInTheDocument()
    expect(screen.getByText('桌上最新的 2 篇，加起来约 13 分钟。')).toBeInTheDocument()
    // 1 + 12 minutes: only the first fits in ten
    expect(screen.getByText('十分钟读得完前 1 篇。')).toBeInTheDocument()
    expect(screen.getByRole('img', { name: '十分钟里读得完 1 篇，共 2 篇约 13 分钟' })).toBeInTheDocument()

    fireEvent.click(link)
    expect(lastOpened()).toMatchObject({ id: 1, from: 'home', opening: FERRY.opening, focus: true })
  })

  it('shows a guest the author’s summary, never the opening', () => {
    render(
      <FirstLinesIndex
        items={[{ ...FERRY, opening: null, margin_latest: { topic_id: 9, title: 'Why keep the paper boat?', quote: null } }]}
        from={null}
        variant="cover"
        totalWorks={1}
        showsOpenings={false}
      />,
    )
    const link = screen.getByRole('link', { name: FERRY.note })
    expect(link).toHaveAttribute('href', '/catalog/1')
    expect(screen.queryByText(/At five forty/)).not.toBeInTheDocument()
    fireEvent.click(link)
    expect(lastOpened()).toBeNull()
  })

  it('marks the piece the reader just came back from', () => {
    window.sessionStorage.setItem(
      'rubbish.firstLines.lastOpened',
      JSON.stringify({ id: 1, from: 'explore', opening: FERRY.opening, at: Date.now(), focus: false }),
    )
    render(<FirstLinesIndex items={[FERRY]} from="explore" variant="discover" totalWorks={1} showsOpenings />)
    expect(screen.getByText('刚读过')).toBeInTheDocument()
    expect(screen.getByText('这就是目前公开的全部。')).toBeInTheDocument()
  })

  it('makes an empty day read as an invitation, not an error', () => {
    render(<FirstLinesIndex items={[]} from="home" variant="home" totalWorks={0} showsOpenings />)
    expect(screen.getByText('桌上还空着。第一篇可以是你的。')).toBeInTheDocument()
  })
})
