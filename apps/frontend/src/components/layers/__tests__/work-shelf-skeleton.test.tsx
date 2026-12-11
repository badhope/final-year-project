import { describe, expect, it } from 'vitest'
import { render } from '@testing-library/react'
import { WorkShelfSkeleton } from '../work-shelf'

describe('WorkShelfSkeleton', () => {
  it('渲染与首屏作品同数量的骨架卡，并按顺序错峰', () => {
    const { container } = render(<WorkShelfSkeleton />)
    const rows = container.querySelectorAll('.skeleton-row')
    expect(rows).toHaveLength(8)
    expect((rows[1] as HTMLElement).style.getPropertyValue('--skeleton-delay')).toBe('70ms')
    expect(container.querySelector('[role="status"]')).not.toBeNull()
    expect(container.querySelector('ul')?.getAttribute('aria-hidden')).toBe('true')
    expect(rows[0]?.parentElement?.tagName).toBe('UL')
  })
})
