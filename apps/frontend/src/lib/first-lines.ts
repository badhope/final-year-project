/**
 * The index of first lines (首句索引) and the step after it.
 *
 * A reader opens a piece from its opening sentence. The piece then shows that
 * same sentence as "where you came in", its back link returns to the index
 * instead of the Library, and the index marks the piece "just read" and puts
 * keyboard focus back on it. Nothing here leaves the browser tab: the record
 * of what was opened lives in sessionStorage and expires on its own.
 */

export type ReadingOrigin = 'home' | 'explore' | 'catalog' | 'search'

export function readingOrigin(value: unknown): ReadingOrigin | null {
  return value === 'home' || value === 'explore' || value === 'catalog' || value === 'search' ? value : null
}

/** Same estimate as the server (app/domain/catalog/openings.py). */
export const LATIN_WPM = 230
export const HAN_CPM = 400

export function readingMinutes(text: string): number {
  const han = (text.match(/[㐀-鿿]/g) ?? []).length
  const words = (text.replace(/[㐀-鿿]/g, ' ').match(/[A-Za-z0-9][A-Za-z0-9’'-]*/g) ?? []).length
  return Math.max(1, Math.ceil(han / HAN_CPM + words / LATIN_WPM - 0.25))
}

export interface LastOpened {
  id: number
  from: ReadingOrigin
  /** the opening line the reader chose, so the piece can show where they came in */
  opening: string | null
  results?: { href: string; query: string; total: number; windowY: number; innerY: number }
  at: number
  /** return keyboard focus to this entry once, on the way back */
  focus: boolean
}

const KEY = 'rubbish.firstLines.lastOpened'
const TTL_MS = 6 * 60 * 60 * 1000

function read(): LastOpened | null {
  try {
    const raw = window.sessionStorage.getItem(KEY)
    if (!raw) return null
    const value = JSON.parse(raw) as LastOpened
    if (typeof value?.id !== 'number' || Date.now() - Number(value.at) > TTL_MS) return null
    return value
  } catch {
    return null
  }
}

function write(value: LastOpened | null) {
  try {
    if (value) window.sessionStorage.setItem(KEY, JSON.stringify(value))
    else window.sessionStorage.removeItem(KEY)
  } catch {
    // Private windows may refuse storage; the journey still works without the marker.
  }
}

export function rememberOpened(id: number, from: ReadingOrigin, opening: string | null, results?: LastOpened['results']) {
  write({ id, from, opening, results, at: Date.now(), focus: true })
}

export function lastOpened(): LastOpened | null {
  return read()
}

/** The id whose entry should take focus now, or null; the request is used once. */
export function takeReturnFocus(): number | null {
  const value = read()
  if (!value?.focus) return null
  write({ ...value, focus: false })
  return value.id
}

/** "约 3 分钟" / "3 min read" — one string so the translator can match it whole. */
export function minutesLabel(minutes: number): string {
  return `约 ${minutes} 分钟`
}
