import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { PageHeader } from '@/components/common/page-header'
import { Masthead, MastheadFrame, NestedPage } from '@/components/layout/masthead'

describe('page heading', () => {
  it('goes to the board above the page and is the only h1', () => {
    const { container } = render(
      <MastheadFrame><NestedPage><PageHeader title="成员管理" /></NestedPage><Masthead title="管理后台" /></MastheadFrame>,
    )
    expect(container.querySelector('.masthead-slot h1')?.textContent).toBe('管理后台')
    expect(screen.getAllByRole('heading', { level: 1 })).toHaveLength(1)
    expect(screen.getByRole('heading', { level: 2 })).toHaveTextContent('成员管理')
  })

  it('still shows without a frame', () => {
    render(<PageHeader title="指南" description="先走三步" />)
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('指南')
    expect(screen.getByText('先走三步')).toBeInTheDocument()
  })
})
