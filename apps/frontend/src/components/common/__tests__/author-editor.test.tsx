import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { AuthorEditor } from '@/components/common/author-editor'
import type { AuthorEditInput } from '@/lib/types'

const base: AuthorEditInput[] = [
  {
    name: '安雅',
    orcid: '0000-0002-1825-0097',
    affiliation: '某大学',
    email: '',
    roles: ['first'],
    order: 1,
  },
]

describe('AuthorEditor', () => {
  it('renders and edits ORCID iD', () => {
    const onChange = vi.fn()
    render(<AuthorEditor value={base} onChange={onChange} />)

    const input = screen.getByDisplayValue('0000-0002-1825-0097')
    fireEvent.change(input, { target: { value: '0000-0001-5109-3700' } })
    expect(onChange).toHaveBeenCalled()
    expect(onChange.mock.calls[0][0][0].orcid).toBe('0000-0001-5109-3700')
  })

  it('blocks malformed ORCID before submit', () => {
    render(
      <AuthorEditor
        value={[{ ...base[0], orcid: '0000-0002-1825' }]}
        onChange={() => {}}
      />,
    )
    expect(screen.getByText(/ORCID 格式不正确/)).toBeTruthy()
  })
})
