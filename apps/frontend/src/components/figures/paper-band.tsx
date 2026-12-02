import type { ReactNode } from 'react'
import { FigureNote, WorkFigure, type FigureWork } from './work-figure'
import { useMinWidth } from '@/hooks/use-min-width'
import { usePageGround } from '@/hooks/use-page-ground'
import { figureFamily } from '@/lib/figures'

/** The head of a work. Its words and its figure stand on one line; its tools sit under it. */
export function PaperBand({ work, back, tools, children }: { work: FigureWork; back: ReactNode; tools: ReactNode; children: ReactNode }) {
  const family = figureFamily(work.discipline)
  // Below this the drawing is too small for its labels; the note under the line carries the words.
  const large = useMinWidth(1100)
  usePageGround(family)
  return (
    <section className="paper-band on-ground" data-family={family}>
      {back}
      <div className="paper-band-head">
        {children}
        <WorkFigure work={work} large={large} />
      </div>
      <div className="paper-band-foot">
        <div className="paper-band-tools">{tools}</div>
        <p className="paper-band-note"><FigureNote work={work} /></p>
      </div>
    </section>
  )
}
