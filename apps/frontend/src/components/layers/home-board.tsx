import type { ReactNode } from 'react'
import { Link } from '@tanstack/react-router'
import { ExplodedWork, LayersNote } from './exploded-work'
import { WorkLayers } from './layer-stack'
import { Masthead } from '@/components/layout/masthead'
import { useIsMobile } from '@/hooks/use-is-mobile'
import { recordNumber } from '@/lib/evidence'
import { useLang } from '@/lib/i18n'
import type { WorkStructure } from '@/lib/layers'

/** The entry: a search field, and one work taken apart. Every board is a link to that section. */
export function HomeBoard({ work, structure, ready, notice, children }: {
  work?: { id: number; title: string }
  structure?: WorkStructure
  ready: boolean
  notice?: ReactNode
  children: ReactNode
}) {
  const en = useLang() === 'en'
  const small = useIsMobile()
  const params = { resourceId: String(work?.id ?? '') }
  return (
    <Masthead className="home-board">
      <h1 className={en ? 'home-en' : undefined} data-i18n-skip>
        {en ? <>Start with <span>one word</span></> : <><span>从一个词</span><span>找起</span></>}
      </h1>
      <p className="home-deck">
        {en ? 'Long pieces become works; short thoughts stay in the Forum; collections hold them together.' : '长文写成作品，短话留在论坛，合集把作品连起来。'}
        <Link to="/guide" search={{ tab: 'start' }} className="home-deck-link">
          {en ? 'New here? Start with three steps →' : '第一次来？先看三步 →'}
        </Link>
      </p>
      <div className="home-search">{children}</div>
      {notice && <div className="home-notice">{notice}</div>}
      <div className="home-work" aria-busy={!work || !ready || undefined}>
        {work && <>
          <div>
            <Link to="/catalog/$resourceId" params={params} className="home-work-title">
              <span className="fig-n">{recordNumber(work.id)}</span><span data-i18n-skip>{work.title}</span>
            </Link>
            {structure && <p className="layers-note"><LayersNote structure={structure} /></p>}
          </div>
          {structure ? <ExplodedWork key={work.id} structure={structure} maxHeight={small ? 200 : 450}
            label={(index, content) => <Link to="/catalog/$resourceId" params={params} hash={`layer-${index}`}>{content}</Link>} />
            : ready && <WorkLayers id={work.id} className="max-w-[320px]" />}
        </>}
      </div>
    </Masthead>
  )
}
