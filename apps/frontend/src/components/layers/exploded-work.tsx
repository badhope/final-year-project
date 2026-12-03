import { useEffect, useLayoutEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { Board } from './layer-stack'
import { layerName, layers, layersSummary, project, stackBox, VIEW, type View, type WorkStructure } from '@/lib/layers'
import { useLang } from '@/lib/i18n'

const still = () => window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? true

/**
 * A work taken apart: its boards apart, each joined to its own heading.
 *
 * The drawing is parallel projection done in the page, so it can turn without WebGL:
 * each frame only rewrites one matrix and three outlines per board. It opens once,
 * turns a little towards a mouse, closes up as it scrolls away, and then stops working.
 * With reduced motion it is simply open.
 */
export function ExplodedWork({ structure, maxHeight = 520, lit, label }: {
  structure: WorkStructure
  maxHeight?: number
  lit?: number
  /** Renders a board's name as a link or button; `index` is the board it belongs to. */
  label: (index: number, content: ReactNode) => ReactNode
}) {
  const en = useLang() === 'en'
  const root = useRef<HTMLDivElement>(null)
  const [width, setWidth] = useState(0)
  const [hover, setHover] = useState<number | null>(null)
  const stack = useMemo(() => layers(structure, 34), [structure])

  useLayoutEffect(() => {
    const box = root.current
    if (!box) return
    const measure = () => setWidth(box.clientWidth)
    measure()
    const observer = new ResizeObserver(measure)
    observer.observe(box)
    return () => observer.disconnect()
  }, [])

  const layout = useMemo(() => {
    if (!width) return null
    const names = Math.min(252, Math.max(128, width * 0.38)), lead = width < 520 ? 14 : 30
    const flat = stackBox(stack.slice(0, 1).map((layer) => ({ ...layer, depth: 232, scale: 1 })), VIEW)
    const scale = Math.min(1.9, (width - names - lead) / flat.width)
    // The rows of names need room, and the boards need to come apart; both must end inside the height.
    const low = stackBox(stack, { ...VIEW, scale, gap: 0 }).height
    const steps = Math.max(1, stack.length - 1)
    const gap = Math.min(64, Math.max(stack.length > 12 ? 24 : width < 520 ? 27 : 31, (maxHeight - low * 0.72) / steps))
    const view: View = { ...VIEW, scale, gap }
    const box = stackBox(stack, view)
    return { view, left: box.left, names, lead, height: Math.max(box.height, project(stack[0], 0, view).corner[1] + steps * gap + 24) }
  }, [width, stack, maxHeight])

  useEffect(() => {
    const box = root.current
    if (!box || !layout || still()) return
    const boards = [...box.querySelectorAll<SVGGElement>('.layer')].map((node) => ({
      index: Number(node.dataset.layer), front: node.querySelector('.layer-front')!, side: node.querySelector('.layer-side')!,
      face: node.querySelector('.layer-face')!, sheet: node.querySelector(':scope > g')!,
    }))
    const names = [...box.querySelectorAll<HTMLElement>('[data-layer-name]')]
    const leads = [...box.querySelectorAll<SVGPathElement>('[data-layer-lead]')]
    const rest = layout.view
    let frame = 0, opened = 0, turn = rest.turn, target = rest.turn, closing = 0, start: number | null = null
    const right = stackBox(stack, rest).right

    const draw = () => {
      const ease = 1 - (1 - opened) ** 4
      const gap = rest.gap * (0.16 + 0.84 * ease) * (1 - closing * 0.62)
      const view = { ...rest, turn, gap }
      for (const board of boards) {
        const shape = project(stack[board.index], board.index, view)
        board.front.setAttribute('d', shape.front)
        board.side.setAttribute('d', shape.side)
        board.face.setAttribute('d', shape.face)
        board.sheet.setAttribute('transform', shape.matrix)
        leads[board.index]?.setAttribute('d', `M${shape.corner[0] + 4} ${shape.corner[1] + 2}H${right + layout.lead - 6}`)
        const name = names[board.index]
        if (name) name.style.transform = `translateY(${shape.corner[1]}px)`
      }
    }
    const tick = (now: number) => {
      start ??= now
      opened = Math.min(1, (now - start) / 760)
      if (opened > 0.45) box.dataset.open = ''
      turn += (target - turn) * 0.12
      draw()
      frame = opened < 1 || Math.abs(target - turn) > 0.02 ? requestAnimationFrame(tick) : 0
    }
    const wake = () => { if (!frame) frame = requestAnimationFrame(tick) }
    const onMove = (event: PointerEvent) => {
      if (event.pointerType !== 'mouse') return
      const area = box.getBoundingClientRect()
      target = rest.turn + Math.max(-1, Math.min(1, (event.clientX - area.left) / area.width * 2 - 1)) * -9
      wake()
    }
    const onLeave = () => { target = rest.turn; wake() }
    // Phones scroll an inner element, so listen on the way down.
    const onScroll = () => {
      const area = box.getBoundingClientRect()
      const next = Math.max(0, Math.min(1, (-area.top - area.height * 0.1) / (area.height * 0.7)))
      if (next === closing) return
      closing = next
      wake()
    }
    delete box.dataset.open
    draw()
    wake()
    box.addEventListener('pointermove', onMove)
    box.addEventListener('pointerleave', onLeave)
    document.addEventListener('scroll', onScroll, { capture: true, passive: true })
    return () => {
      cancelAnimationFrame(frame)
      box.removeEventListener('pointermove', onMove)
      box.removeEventListener('pointerleave', onLeave)
      document.removeEventListener('scroll', onScroll, { capture: true })
    }
  }, [layout, stack])

  const right = layout ? stackBox(stack, layout.view).right : 0
  const active = hover ?? lit
  return (
    <div ref={root} className="exploded" style={{ height: layout?.height ?? maxHeight }} data-open>
      {layout && <>
        <svg width={width} height={layout.height} viewBox={`${layout.left} -1 ${width} ${layout.height}`} role="img" aria-label={layersSummary(structure, en)}>
          {stack.map((layer, index) => {
            const { corner } = project(layer, index, layout.view)
            return <path key={`l${index}`} data-layer-lead className="layer-lead" data-lit={index === active || undefined} d={`M${corner[0] + 4} ${corner[1] + 2}H${right + layout.lead - 6}`} />
          })}
          {stack.map((layer, index) => <Board key={index} layer={layer} index={index} view={layout.view} lit={index === active} />).reverse()}
        </svg>
        <ol style={{ left: right - layout.left + layout.lead }} data-roomy={layout.view.gap >= 44 || undefined} data-dense={layout.view.gap < 27 || undefined}>
          {stack.map((layer, index) => (
            <li key={index} data-layer-name data-role={layer.role} data-lit={index === active || undefined}
              style={{ transform: `translateY(${project(layer, index, layout.view).corner[1]}px)` }}
              onPointerEnter={() => setHover(index)} onPointerLeave={() => setHover(null)} onFocus={() => setHover(index)} onBlur={() => setHover(null)}>
              {label(index, <><span className="layer-name" data-i18n-skip>{layerName(layer, en)}</span>{layer.share >= 0.005 && <span className="layer-share fig-n">{Math.round(layer.share * 100)}%</span>}</>)}
            </li>
          ))}
        </ol>
      </>}
    </div>
  )
}

/** Says what the drawing is, so it is never taken for a figure in the paper. */
export function LayersNote({ structure }: { structure: WorkStructure }) {
  const en = useLang() === 'en'
  return (
    <span data-i18n-skip>
      {layersSummary(structure, en)}{en ? '. ' : '。'}
      {en ? 'Drawn by the site from the manuscript: one board per section, one line per sentence, to scale. Not a figure from the paper.'
        : '站内按正文自动绘制：一层是一节，一道线是一句话，长短按字数。不是论文里的图。'}
    </span>
  )
}
