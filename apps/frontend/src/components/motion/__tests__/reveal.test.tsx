import { describe, expect, it } from 'vitest'
import { render } from '@testing-library/react'
import { Reveal } from '../reveal'

describe('Reveal', () => {
  it('按阅读顺序从上往下错峰，并限制最长等待', () => {
    const { container } = render(
      <Reveal index={12} step={60} maxDelay={420}>
        <span>第十二项</span>
      </Reveal>,
    )
    const item = container.firstElementChild as HTMLElement
    expect(item).toHaveAttribute('data-reveal', 'up')
    expect(item.style.getPropertyValue('--motion-delay')).toBe('420ms')
  })

  it('显式方向不会被序号改写成左右摆动', () => {
    const { container } = render(
      <Reveal index={1} direction="left">
        <span>左侧面板</span>
      </Reveal>,
    )
    expect(container.firstElementChild).toHaveAttribute('data-reveal', 'left')
    expect((container.firstElementChild as HTMLElement).style.getPropertyValue('--motion-delay')).toBe('55ms')
  })
})
