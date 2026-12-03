import { memo, useMemo } from 'react'
import { CLOSED, layers, project, stackBox, VIEW, type Layer, type View, type WorkStructure } from '@/lib/layers'
import { recordNumber } from '@/lib/evidence'
import { cn } from '@/lib/utils'

/** One board. The face carries the section's own sentences, tables, formulas and images, each at its true size. */
export function Board({ layer, index, view, lit, detail = true }: { layer: Layer; index: number; view: View; lit?: boolean; detail?: boolean }) {
  const shape = project(layer, index, view)
  return (
    <g className="layer" data-layer={index} data-role={layer.role} data-lit={lit || undefined}>
      <path className="layer-front" d={shape.front} />
      <path className="layer-side" d={shape.side} />
      <path className="layer-face" d={shape.face} />
      {detail && <g transform={shape.matrix}>
        {layer.trace && <path className="layer-trace" d={layer.trace} />}
        {layer.heads && <path className="layer-heads" d={layer.heads} />}
        {layer.components.map((part, k) => <g key={k} className="layer-part" data-part={part.kind}>
          <rect x={part.x} y={part.y} width={part.w} height={part.h} />{part.lines && <path d={part.lines} />}
        </g>)}
        {layer.pads.length > 0 && <path className="layer-pads" d={layer.pads.map(([x, y]) => `M${x} ${y}h.01`).join('')} />}
      </g>}
    </g>
  )
}

const WIDE = stackBox([{ ...CLOSED[0], depth: 232 }], VIEW)

/**
 * A work as it lies on a shelf: its boards closed up, at one scale for every work so the
 * outlines can be compared. Without a manuscript to measure, a blank board carries the number.
 */
export const WorkLayers = memo(function WorkLayers({ id, structure, ready = true, className }: { id: number; structure?: WorkStructure; ready?: boolean; className?: string }) {
  const stack = useMemo(() => (structure ? layers(structure, 15) : CLOSED), [structure])
  const view = { ...VIEW, gap: structure ? Math.min(13, 92 / Math.max(1, stack.length - 1)) : 0 }
  const box = stackBox(stack, view)
  if (!ready) return <span className={cn('work-layers', className)} aria-hidden="true" />
  return (
    <svg className={cn('work-layers', className)} viewBox={`${WIDE.left} -1 ${WIDE.width} ${box.height}`} data-closed={!structure || undefined} aria-hidden="true" focusable="false">
      {stack.map((layer, index) => <Board key={index} layer={layer} index={index} view={view} />).reverse()}
      {!structure && <text className="layer-number" transform={project(CLOSED[0], 0, view).matrix} x="16" y="84">{recordNumber(id)}</text>}
    </svg>
  )
})

/** The stack as a sign of where the reader is: plain boards, one of them lit. */
export function LayerMark({ structure, lit, className }: { structure: WorkStructure; lit?: number; className?: string }) {
  const stack = useMemo(() => layers(structure, 12), [structure])
  const view = { ...VIEW, gap: Math.min(26, 190 / Math.max(1, stack.length - 1)) }
  const box = stackBox(stack, view)
  return (
    <svg className={cn('layer-mark', className)} viewBox={`${box.left} ${box.top} ${box.width} ${box.height}`} aria-hidden="true" focusable="false">
      {stack.map((layer, index) => <Board key={index} layer={layer} index={index} view={view} lit={index === lit} detail={false} />).reverse()}
    </svg>
  )
}
