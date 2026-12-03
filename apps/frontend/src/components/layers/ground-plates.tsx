import { CLOSED, project, VIEW } from '@/lib/layers'

const view = { ...VIEW, gap: 58, scale: 2 }
const PLATES = [232, 150, 196].map((depth, index) => project({ ...CLOSED[0], depth }, index, view).face)

/**
 * Blank boards at the angle of the drawings. They stand in a large empty ground and reach across its edge,
 * so the next surface begins under something the reader has already seen. Never behind running text.
 */
export function GroundPlates({ className }: { className?: string }) {
  return (
    <svg className={`ground-plates ${className ?? ''}`} viewBox="-252 -2 590 440" aria-hidden="true" focusable="false">
      {PLATES.map((path, index) => <path key={index} d={path} />)}
    </svg>
  )
}
