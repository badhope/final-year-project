import { DRAWINGS } from './drawings'
import { recordNumber } from '@/lib/evidence'
import { figureFamily, quotedTerm, termSize } from '@/lib/figures'
import { useLang } from '@/lib/i18n'
import { cn } from '@/lib/utils'

export interface FigureWork { id: number; title: string; discipline?: string | null }

/**
 * A work's figure, standing on the line below it: a drawing by the site where
 * there is one, otherwise the term the author quotes in the title, otherwise the
 * record number. The last two are type, so neither can pass for data.
 */
export function WorkFigure({ work, large = false, className }: { work: FigureWork; large?: boolean; className?: string }) {
  const en = useLang() === 'en'
  const drawing = DRAWINGS[work.id]
  const term = drawing ? null : quotedTerm(work.title)
  return (
    <svg viewBox="0 0 160 100" preserveAspectRatio="xMaxYMax meet" data-family={figureFamily(work.discipline)} data-figure={drawing ? 'drawn' : term ? 'term' : 'number'}
      className={cn('work-figure', large && 'work-figure-large', className)} aria-hidden="true" focusable="false">
      {drawing ? drawing.draw({ large, en })
        : term ? <text className="fig-term" x={160} y={93} textAnchor="end" fontSize={Math.min(52, 158 / termSize(term))}>{term}</text>
        : <text className="fig-n fig-number" x={157} y={99.5} textAnchor="end" fontSize={53}>{recordNumber(work.id)}</text>}
    </svg>
  )
}

/** Says what the figure shows and who drew it, so it is never taken for a figure in the paper. */
export function FigureNote({ work }: { work: FigureWork }) {
  const en = useLang() === 'en'
  const drawing = DRAWINGS[work.id]
  if (!drawing) return null
  const basis = drawing.basis === 'values'
    ? (en ? 'Drawn by the site to scale from the author’s numbers, not a figure from the paper.' : '站内按作者给出的数值绘制，不是论文里的图。')
    : (en ? 'Drawn by the site to show the idea, not a figure from the paper.' : '站内绘制的示意，不是论文里的图。')
  return <span data-i18n-skip>{en ? `${drawing.shows.en}. ${basis}` : `${drawing.shows.zh}。${basis}`}</span>
}
