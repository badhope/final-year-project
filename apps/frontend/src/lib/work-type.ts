import { translateText, type Lang } from '@/lib/i18n'
import { displayTypeLabel } from '@/lib/resource-labels'

export interface TypedWork { type: string; content_category?: string | null; content_track?: string | null; track?: string | null }

const ENGLISH: Record<string, string> = { '自由创作': 'Free writing', '实证研究': 'Empirical research', '荒诞写作': 'Absurd writing' }

/** The record's own type, always in words. */
export function workTypeLabel(work: TypedWork, lang: Lang): string {
  const type = work.content_track === 'essay' ? '自由创作' : displayTypeLabel(work.type, work.content_category, work.content_track, work.track)
  return (lang === 'en' && ENGLISH[type]) || translateText(type, lang)
}
