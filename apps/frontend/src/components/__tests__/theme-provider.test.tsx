import { readFileSync } from 'node:fs'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { DEFAULT_PALETTE, PALETTES, ThemeProvider, useTheme } from '@/components/theme-provider'

function Probe() {
  const { palette, setPalette, resolvedTheme } = useTheme()
  return <><output>{palette} {resolvedTheme}</output>{PALETTES.map((item) => <button key={item.key} onClick={() => setPalette(item.key)}>{item.key}</button>)}</>
}

const shown = () => document.documentElement.dataset.palette

describe('style of the site', () => {
  beforeEach(() => {
    localStorage.clear()
    delete document.documentElement.dataset.palette
    vi.stubGlobal('matchMedia', () => ({ matches: false, addEventListener: () => {}, removeEventListener: () => {} }))
  })
  afterEach(() => vi.unstubAllGlobals())

  it('is green on a first visit and stores nothing by itself', () => {
    render(<ThemeProvider><Probe /></ThemeProvider>)
    expect(shown()).toBe('jade')
    expect(localStorage.getItem('palette')).toBeNull()
  })

  it('keeps an earlier choice, plain included', () => {
    for (const { key } of PALETTES) {
      localStorage.setItem('palette', key)
      const view = render(<ThemeProvider><Probe /></ThemeProvider>)
      expect(shown()).toBe(key)
      view.unmount()
    }
  })

  it('remembers a new choice and recovers from an unknown one', async () => {
    localStorage.setItem('palette', 'no-such-style')
    const first = render(<ThemeProvider><Probe /></ThemeProvider>)
    expect(shown()).toBe('jade')
    await userEvent.click(screen.getByRole('button', { name: 'plain' }))
    expect(localStorage.getItem('palette')).toBe('plain')
    first.unmount()
    render(<ThemeProvider><Probe /></ThemeProvider>)
    expect(shown()).toBe('plain')
  })

  it('agrees with the script that runs before the page', () => {
    const script = readFileSync('public/theme-bootstrap.js', 'utf8')
    expect(script).toContain(`'data-palette', '${DEFAULT_PALETTE}'`)
    for (const { key } of PALETTES) expect(script).toContain(`'${key}'`)
  })
})
