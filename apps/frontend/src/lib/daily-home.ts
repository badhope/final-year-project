export interface DailyQuote {
  text: string
  author: string
  source: string
}

export interface DailyTopicCandidate {
  id: number
  reply_count: number
}

/** Stable day number in UTC, built from the viewer's local calendar date. */
export function dayNumber(date = new Date()): number {
  return Math.floor(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()) / 86_400_000)
}

export function quoteForDay(quotes: readonly DailyQuote[], date = new Date()): DailyQuote {
  if (quotes.length === 0) throw new Error('daily quote pool is empty')
  return quotes[dayNumber(date) % quotes.length]
}

/**
 * Pick one topic that actually has replies; fall back to the newest topic when
 * the forum is quiet. The index rotates by calendar day, so the choice changes
 * at local midnight without inventing a “heat” score.
 */
export function topicForDay<T extends DailyTopicCandidate>(
  topics: readonly T[],
  date = new Date(),
): T | undefined {
  if (topics.length === 0) return undefined
  const active = topics.filter((topic) => topic.reply_count > 0)
  if (active.length === 0) return topics[0]
  return active[dayNumber(date) % active.length]
}

export function dailyDateLabel(date = new Date(), en = false): string {
  if (en) {
    return new Intl.DateTimeFormat('en-US', { month: 'short', day: '2-digit' })
      .format(date)
      .toUpperCase()
  }
  return `${date.getMonth() + 1}月${date.getDate()}日`
}
