import { queryTerms } from '@/lib/evidence'

export function Highlight({ text, query }: { text: string; query?: string | null }) {
  const terms = queryTerms(query ?? '')
  if (!terms.length) return <>{text}</>
  const escaped = terms.sort((a, b) => b.length - a.length).map((term) =>
    term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'),
  )
  const parts = text.split(new RegExp('(' + escaped.join('|') + ')', 'gi'))
  return <>{parts.map((part, index) => index % 2
    ? <mark key={index} className="search-match">{part}</mark>
    : part)}</>
}
