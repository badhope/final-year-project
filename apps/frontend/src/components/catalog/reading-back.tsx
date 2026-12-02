import { Link, useRouter } from '@tanstack/react-router'
import { lastOpened, readingOrigin } from '@/lib/first-lines'
import { useLang } from '@/lib/i18n'

export function ReadingBack({ id, origin }: { id: number; origin: unknown }) {
  const router = useRouter()
  const en = useLang() === 'en'
  const opened = lastOpened()
  const results = opened?.id === id && opened.from === readingOrigin(origin) ? opened.results : null
  if (results && router.history.canGoBack()) {
    const label = results.query ? (en ? `${results.total} results for “${results.query}”` : `“${results.query}”的 ${results.total} 条结果`) : en ? 'Results' : '检索结果'
    return <button type="button" data-reading-back className="locator-back" onClick={() => router.history.back()}>← {label}</button>
  }
  return <Link to="/catalog" className="locator-back">← {en ? 'Back to the Library' : '返回内容库'}</Link>
}
