import { useMemo, useState, type ReactNode } from 'react'
import { Link } from '@tanstack/react-router'
import { DRAWINGS } from './drawings'
import { FigureNote, WorkFigure, type FigureWork } from './work-figure'
import { recordNumber } from '@/lib/evidence'
import { figureFamily, figuresForToday, quotedTerm } from '@/lib/figures'
import { useIsMobile } from '@/hooks/use-is-mobile'
import { usePageGround } from '@/hooks/use-page-ground'
import { useLang } from '@/lib/i18n'

/** Today's figures, chosen only from works this viewer was already sent. Any work has one: the last resort is its number. */
export function useTodaysFigures(works: FigureWork[], loading = false) {
  const [chosen, setChosen] = useState<number | null>(null)
  const picks = useMemo(() => {
    const drawn = works.filter((work) => DRAWINGS[work.id])
    const quoted = works.filter((work) => quotedTerm(work.title))
    return figuresForToday(drawn.length ? drawn : quoted.length ? quoted : works)
  }, [works])
  const work = picks.find((item) => item.id === chosen) ?? picks[0]
  const family = work && figureFamily(work.discipline)
  usePageGround(family)
  return { picks, work, choose: setChosen, family, loading: loading && !work }
}

/**
 * The entry. The search field's line runs the width of the page and one work's
 * figure stands on it; the caption under the line says whose work it is.
 */
export function FigureHero({ figures, children }: { figures: ReturnType<typeof useTodaysFigures>; children: ReactNode }) {
  const en = useLang() === 'en'
  const { picks, work, choose, family, loading } = figures
  const small = useIsMobile()
  return (
    <section className="figure-hero on-ground" data-family={family} data-loading={loading || undefined}>
      <div className="figure-hero-grid">
        <h1 className={en ? 'figure-hero-en' : undefined} data-i18n-skip>
          {en ? <>Start with <span>one word</span></> : <><span>从一个词</span><span>找起</span></>}
        </h1>
        {children}
        {work && <>
          <Link key={work.id} to="/catalog/$resourceId" params={{ resourceId: String(work.id) }} className="hero-figure" tabIndex={-1} aria-hidden="true">
            <WorkFigure work={work} large={!small} />
          </Link>
          <div className="hero-caption">
            <Link to="/catalog/$resourceId" params={{ resourceId: String(work.id) }} className="hero-caption-title">
              <span className="fig-n">{recordNumber(work.id)}</span> <span data-i18n-skip>{work.title}</span>
            </Link>
            {DRAWINGS[work.id] && <p><FigureNote work={work} /></p>}
            {picks.length > 1 && <div className="hero-picks" role="group" aria-label={en ? 'Other figures today' : '今天的其他图'}>
              {picks.map((item) => <button type="button" key={item.id} className="fig-n" aria-pressed={item.id === work.id}
                aria-label={en ? `Show the figure for ${recordNumber(item.id)}` : `看 ${recordNumber(item.id)} 的图`} onClick={() => choose(item.id)}>{recordNumber(item.id)}</button>)}
            </div>}
          </div>
        </>}
      </div>
    </section>
  )
}
