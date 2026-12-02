import { Link } from '@tanstack/react-router'
import { WorkFigure, type FigureWork } from './work-figure'
import { authorSentence, recordNumber } from '@/lib/evidence'
import { translateText, useLang } from '@/lib/i18n'
import { workTypeLabel, type TypedWork } from '@/lib/work-type'

/** Several works side by side, their figures standing on one shared line. */
export function FigureShelf({ works }: { works: Array<FigureWork & TypedWork & { abstract?: string | null }> }) {
  const lang = useLang()
  return (
    <ul className="figure-shelf">
      {works.map((work) => {
        const sentence = authorSentence(work.abstract)
        return <li key={work.id}>
          <Link to="/catalog/$resourceId" params={{ resourceId: String(work.id) }}>
            <span className="figure-shelf-stand"><WorkFigure work={work} /></span>
            <span className="locator-id">{recordNumber(work.id)}</span>
            <span className="figure-shelf-title" data-i18n-skip>{work.title}</span>
            {sentence && <span className="locator-quote" data-i18n-skip><span>{sentence}</span></span>}
            <span className="locator-row-meta" data-i18n-skip>{[workTypeLabel(work, lang), translateText(work.discipline ?? '', lang)].filter(Boolean).join(' · ')}</span>
          </Link>
        </li>
      })}
    </ul>
  )
}
