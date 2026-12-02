import { Link } from '@tanstack/react-router'
import { useLayoutEffect, useRef } from 'react'
import { Highlight } from '@/components/common/highlight'
import { authorSentence, containsTerm, displayAuthors, queryTerms, recordNumber, rowByline } from '@/lib/evidence'
import { useLang, translateText } from '@/lib/i18n'
import { displayTypeLabel } from '@/lib/resource-labels'

interface RowRecord {
  id: number
  type: string
  title: string
  short_title?: string | null
  authors?: string[]
  abstract?: string | null
  venue?: string | null
  tags?: string[]
  discipline?: string | null
  year?: number | null
  content_category?: string | null
  content_track?: string | null
  track?: string | null
}

function MatchWindow({ text, className, query, revealMatch }: { text: string; className: string; query?: string; revealMatch: boolean }) {
  const ref = useRef<HTMLSpanElement>(null)
  useLayoutEffect(() => {
    const box = ref.current
    if (!box) return
    box.scrollTop = 0
    if (!revealMatch || !query) return
    const frame = () => {
      box.scrollTop = 0
      const hit = box.querySelector('mark')
      if (!hit) return
      const offset = hit.getBoundingClientRect().top - box.getBoundingClientRect().top
      if (offset + hit.getBoundingClientRect().height > box.clientHeight + 1) {
        const line = parseFloat(getComputedStyle(box).lineHeight)
        box.scrollTop = Math.max(0, Math.floor(offset / line) * line - line)
        if (hit.getBoundingClientRect().bottom > box.getBoundingClientRect().bottom) box.scrollTop += line
      }
    }
    frame()
    const observer = new ResizeObserver(frame)
    observer.observe(box)
    return () => observer.disconnect()
  }, [text, query, revealMatch])
  return <span ref={ref} className={className}><Highlight text={text} query={query} /></span>
}

export function CatalogIndexRow({ resource, query }: { resource: RowRecord; query?: string }) {
  const lang = useLang()
  const terms = queryTerms(query)
  const short = resource.short_title?.trim()
  const title = short && (containsTerm(short, terms) || !containsTerm(resource.title, terms)) ? short : resource.title
  const sentence = authorSentence(resource.abstract, query)
  const byline = rowByline(displayAuthors(resource.authors ?? []), terms, lang)
  const type = resource.content_track === 'essay' ? '自由创作' : displayTypeLabel(resource.type, resource.content_category, resource.content_track, resource.track)
  const typeLabel = (lang === 'en' && ({ '自由创作': 'Free writing', '实证研究': 'Empirical research', '荒诞写作': 'Absurd writing' } as Record<string, string>)[type]) || translateText(type, lang)
  const matchingFields = [resource.venue, ...(resource.tags ?? [])].filter((field): field is string => Boolean(field && containsTerm(field, terms) && field !== resource.discipline))
  const meta = [typeLabel, resource.discipline, resource.year, byline, ...matchingFields].filter(Boolean).join(' · ')
  return (
    <Link to="/catalog/$resourceId" params={{ resourceId: String(resource.id) }} className="locator-row" data-record={resource.id}>
      <span className="locator-id"><span className="sr-only">{lang === 'en' ? 'Record ' : '编号 '}</span>{recordNumber(resource.id)}</span>
      <span className="locator-row-body" data-i18n-skip>
        <MatchWindow className="locator-row-title" text={title} query={query} revealMatch={containsTerm(title, terms)} />
        {sentence ? <span className="locator-quote"><MatchWindow className="locator-quote-window" text={sentence} query={query} revealMatch={!containsTerm(title, terms) && !containsTerm(meta, terms)} /></span> : <span className="locator-missing">{lang === 'en' ? 'No summary from the author' : '作者未提供概要'}</span>}
        <span className="locator-row-meta"><Highlight text={meta} query={query} /></span>
      </span>
    </Link>
  )
}
