/**
 * Layer drawings: a work shown as boards, one per section, measured from its own manuscript.
 * Everything here is arithmetic on lengths the server sends (`domain/catalog/structure.py`);
 * there is no drawing to make, or to get wrong, for a new paper.
 */
export interface StructureSection { title: string; role: 'front' | 'body' | 'back'; parts: number; blocks: number[][] }
export interface WorkStructure { minutes: number; sections: StructureSection[] }

const PARAGRAPH = 0, HEADING = 1, TABLE = 2, FORMULA = 3, IMAGE = 4, QUOTE = 5, CODE = 6

/** Width of every board, in its own units. Depth follows the length of the section. */
export const BOARD = 200
const DEPTH = 232
const THICK = 5
const PITCH = 4
const INSET = 9

export interface Part { kind: 'table' | 'formula' | 'image' | 'code'; x: number; y: number; w: number; h: number; lines: string }
export interface Layer {
  title: string; role: StructureSection['role']; parts: number
  /** Share of the running text, 0 to 1. */
  share: number
  depth: number; trace: string; heads: string; components: Part[]; pads: Array<[number, number]>
}

const textWidth = (section: StructureSection) => section.blocks.reduce((sum, [kind, , ...rest]) =>
  kind === PARAGRAPH || kind === QUOTE ? sum + rest.reduce((a, b) => a + b, 0) : sum, 0)

const n = (value: number) => Math.round(value * 10) / 10

function board(section: StructureSection, perRow: number) {
  const trace: string[] = [], heads: string[] = [], components: Part[] = [], pads: Array<[number, number]> = []
  let y = 8
  for (const [kind, first = 0, ...rest] of section.blocks) {
    if (kind === HEADING) { heads.push(`M${INSET} ${n(y + 2)}h44`); y += PITCH * 1.9; continue }
    if (kind === TABLE) {
      const columns = Math.min(rest[0] ?? 1, 10), rows = Math.min(first, 18)
      const w = Math.min(BOARD - INSET * 2, 46 + columns * 22), h = Math.max(9, rows * 4)
      const lines = [...Array.from({ length: rows - 1 }, (_, k) => `M${INSET} ${n(y + (k + 1) * h / rows)}h${n(w)}`),
        ...Array.from({ length: columns - 1 }, (_, k) => `M${n(INSET + (k + 1) * w / columns)} ${n(y)}v${n(h)}`)].join('')
      components.push({ kind: 'table', x: INSET, y: n(y), w, h, lines }); y += h + 5; continue
    }
    if (kind === FORMULA) { components.push({ kind: 'formula', x: 58, y: n(y), w: 84, h: 7, lines: '' }); y += 12; continue }
    if (kind === IMAGE) {
      const x = 44, w = 112, h = 30
      components.push({ kind: 'image', x, y: n(y), w, h, lines: `M${x} ${n(y + h)}l38 -19 22 11 18 -9 34 17` }); y += h + 5; continue
    }
    if (kind === CODE) { const h = Math.min(40, 6 + first * 3); components.push({ kind: 'code', x: INSET, y: n(y), w: BOARD - INSET * 2, h, lines: '' }); y += h + 5; continue }
    // A paragraph or a quoted block: sentences run on, the last row stays short.
    const left = kind === QUOTE ? INSET + 16 : INSET
    const room = BOARD - INSET - left, unit = (BOARD - INSET * 2) / perRow
    let x = 0
    for (const length of rest) {
      let remaining = length * unit
      while (remaining > 0) {
        const take = Math.min(remaining, room - x)
        remaining -= take
        trace.push(`M${n(left + x)} ${n(y)}h${n(Math.max(0.6, take - (remaining > 0 ? 0 : 1.7)))}`)
        x += take
        if (x >= room - 0.5) { x = 0; y += PITCH }
      }
    }
    for (let k = 0; k < Math.min(first, 5); k += 1) pads.push([BOARD - 4.5, n(Math.max(5, y - k * 3.6))])
    y += x > 0 ? PITCH + 2 : 2
  }
  return { trace: trace.join(''), heads: heads.join(''), components, pads, depth: Math.max(15, y + 3) }
}

/**
 * Lay a work out as boards. `rows` is how many lines the longest section may take,
 * so a small drawing stays legible; the outline is the same at every size.
 */
export function layers(structure: WorkStructure, rows = 34): Layer[] {
  const widths = structure.sections.map(textWidth)
  const total = widths.reduce((a, b) => a + b, 0) || 1
  const perRow = Math.max(34, Math.ceil(Math.max(...widths) / rows))
  const boards = structure.sections.map((section) => board(section, perRow))
  const fit = Math.min(1.5, DEPTH / Math.max(...boards.map((item) => item.depth)))
  return structure.sections.map((section, index) => ({
    title: section.title, role: section.role, parts: section.parts, share: widths[index] / total,
    ...boards[index], depth: boards[index].depth, scale: fit,
  })) as Array<Layer & { scale: number }>
}

/** A board with nothing on it, for a work whose text this reader was not sent. */
export const CLOSED: Layer[] = [{ title: '', role: 'body', parts: 1, share: 1, depth: 130, trace: '', heads: '', components: [], pads: [] }]

export interface View { turn: number; tilt: number; gap: number; scale: number }
export const VIEW: View = { turn: 33, tilt: 29, gap: 44, scale: 1 }

const rad = Math.PI / 180

/** Parallel projection of one board: the matrix for its face and the outline of its visible edges. */
export function project(layer: Layer & { scale?: number }, index: number, view: View) {
  const { turn, tilt, gap, scale } = view
  const c = Math.cos(turn * rad) * scale, s = Math.sin(turn * rad) * scale, k = Math.sin(tilt * rad)
  const fit = layer.scale ?? 1
  const z = index * gap, thick = THICK * Math.cos(tilt * rad) * scale
  const deep = layer.depth * fit
  const at = (x: number, y: number, drop = 0) => [x * c - y * s, (x * s + y * c) * k + z + drop] as const
  const path = (...points: Array<readonly [number, number]>) => `M${points.map(([x, y]) => `${n(x)} ${n(y)}`).join('L')}Z`
  return {
    matrix: `matrix(${c.toFixed(4)} ${(s * k).toFixed(4)} ${(-s * fit).toFixed(4)} ${(c * k * fit).toFixed(4)} 0 ${n(z)})`,
    face: path(at(0, 0), at(BOARD, 0), at(BOARD, deep), at(0, deep)),
    front: path(at(0, deep), at(BOARD, deep), at(BOARD, deep, thick), at(0, deep, thick)),
    side: path(at(BOARD, 0), at(BOARD, deep), at(BOARD, deep, thick), at(BOARD, 0, thick)),
    corner: at(BOARD, 0), low: at(BOARD, deep, thick), left: at(0, deep)[0],
  }
}

/** The box a whole stack needs at a given view. */
export function stackBox(stack: Layer[], view: View) {
  const seen = stack.map((layer, index) => project(layer, index, view))
  const left = Math.min(...seen.map((item) => item.left)) - 1
  const right = Math.max(...seen.map((item) => item.corner[0])) + 1
  const bottom = Math.max(...seen.map((item) => item.low[1])) + 1
  return { left, right, top: -1, bottom, width: right - left, height: bottom + 1 }
}

const strip = (title: string) => title.replace(/^[\d.．、\s]+/u, '').replace(/\s+/gu, '').toLowerCase()

/** Match a layer to a heading on the page. Creative works lose their numbering on the way to the reader. */
export function headingFor<T extends { text: string; level: number }>(layer: { title: string }, headings: T[]): T | undefined {
  const wanted = strip(layer.title)
  return wanted ? headings.find((item) => strip(item.text) === wanted) : undefined
}

export function layerName(layer: { title: string; parts: number; role: string }, en: boolean): string {
  const title = layer.title || (en ? 'Opening' : '开头')
  if (layer.parts < 2) return title
  return en ? `${title} + ${layer.parts - 1} more` : `${title} 等 ${layer.parts} 节`
}

/** What the drawing shows, in words, for the note under it and for a screen reader. */
export function layersSummary(structure: WorkStructure, en: boolean): string {
  const count = (kind: number) => structure.sections.reduce((sum, section) => sum + section.blocks.filter((block) => block[0] === kind).length, 0)
  const sections = structure.sections.reduce((sum, section) => sum + section.parts, 0)
  const tables = count(TABLE), images = count(IMAGE), formulas = count(FORMULA)
  const parts = en
    ? [`${sections} ${sections === 1 ? 'section' : 'sections'}`, tables && `${tables} ${tables === 1 ? 'table' : 'tables'}`, images && `${images} ${images === 1 ? 'image' : 'images'}`, formulas && `${formulas} ${formulas === 1 ? 'formula' : 'formulas'}`, `about ${structure.minutes} min`]
    : [`${sections} 节`, tables && `${tables} 张表`, images && `${images} 幅图`, formulas && `${formulas} 个公式`, `约 ${structure.minutes} 分钟`]
  return parts.filter(Boolean).join(en ? ', ' : '，')
}

/** The list turned so that today's work comes first: the same all day, the next one tomorrow. */
export function worksFromToday<T>(works: T[], limit: number, now = new Date()): T[] {
  if (!works.length) return []
  const day = Math.floor((now.getTime() - now.getTimezoneOffset() * 60_000) / 86_400_000)
  const start = day % works.length
  return [...works.slice(start), ...works.slice(0, start)].slice(0, limit)
}
