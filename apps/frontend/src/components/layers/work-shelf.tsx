import { Link } from '@tanstack/react-router'
import { WorkLayers } from './layer-stack'
import { ArticleCover } from '@/components/common/article-cover'
import { useStructures } from '@/hooks/api/use-structures'
import { recordNumber } from '@/lib/evidence'
import { translateText, useLang } from '@/lib/i18n'
import { workTypeLabel, type TypedWork } from '@/lib/work-type'

/** Several works side by side, closed up, at one scale. */
export function WorkShelf({ works }: { works: Array<TypedWork & { id: number; title: string; discipline?: string | null; cover_image?: string | null; cover_theme?: string | null }> }) {
  const lang = useLang()
  const { shapes, ready } = useStructures(works.map((work) => work.id))
  return (
    <ul className="work-shelf">
      {works.map((work) => (
        <li key={work.id}>
          <Link to="/catalog/$resourceId" params={{ resourceId: String(work.id) }} data-motion="work-shelf">
            <span className="work-shelf-stand">
              {work.cover_image
                ? <ArticleCover resource={work} aspect="aspect-[16/10]" showDiscipline={false} className="work-shelf-cover" />
                : <WorkLayers id={work.id} structure={shapes[work.id]} ready={ready} />}
            </span>
            <span className="locator-id">{recordNumber(work.id)}</span>
            <span className="work-shelf-title" data-i18n-skip>{work.title}</span>
            <span className="locator-row-meta" data-i18n-skip>{[workTypeLabel(work, lang), translateText(work.discipline ?? '', lang)].filter(Boolean).join(' · ')}</span>
          </Link>
        </li>
      ))}
    </ul>
  )
}
