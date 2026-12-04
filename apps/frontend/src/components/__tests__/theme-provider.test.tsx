import { readFileSync } from 'node:fs'
import { render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { DEFAULT_PALETTE, PALETTES, ThemeProvider, useTheme } from '@/components/theme-provider'

function Probe() {
  const { palette, resolvedTheme } = useTheme()
  return <output>{palette} {resolvedTheme}</output>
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

  it('ignores palettes left by an older release', () => {
    localStorage.setItem('palette', 'plain')
    const view = render(<ThemeProvider><Probe /></ThemeProvider>)
    expect(shown()).toBe('jade')
    expect(screen.getByText('jade light')).toBeTruthy()
    view.unmount()
  })

  it('has one brand palette and keeps the theme choices', () => {
    expect(PALETTES).toHaveLength(1)
    expect(PALETTES[0].key).toBe(DEFAULT_PALETTE)
    const view = render(<ThemeProvider><Probe /></ThemeProvider>)
    expect(screen.getByText('jade light')).toBeTruthy()
    view.unmount()
  })

  it('agrees with the script that runs before the page', () => {
    const script = readFileSync('public/theme-bootstrap.js', 'utf8')
    expect(script).toContain(`'data-palette', '${DEFAULT_PALETTE}'`)
    expect(script).not.toContain("'plain'")
  })
})
