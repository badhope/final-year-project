import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { RevealSection } from '../reveal-section'

describe('RevealSection', () => {
  it('首屏直接渲染子节点，不再依赖观察器', () => {
    render(<RevealSection><span>首屏内容</span></RevealSection>)
    expect(screen.getByText('首屏内容')).toBeInTheDocument()
  })

  it('挂统一水漫标记，不再依赖 motion 实例', () => {
    const { container } = render(<RevealSection><span>分节内容</span></RevealSection>)
    const section = container.firstElementChild as HTMLElement
    expect(section).toHaveClass('motion-reveal')
    expect(section).toHaveAttribute('data-reveal', 'up')
  })
})
