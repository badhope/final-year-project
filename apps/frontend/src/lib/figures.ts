/** Colour family for a work's figure. Colour never stands for the work's type; that stays in words. */
export type FigureFamily = 'society' | 'mind' | 'life' | 'earth' | 'culture' | 'system'

const FAMILIES: Array<[FigureFamily, RegExp]> = [
  ['mind', /心理|哲学/u],
  ['life', /生命|生物|医学|生态|环境|农/u],
  ['earth', /物理|宇宙|地球|数学|统计|化学|材料/u],
  ['system', /信息|计算机|工程/u],
  ['culture', /人文|文化|文学|语言|历史|艺术/u],
]

export function figureFamily(discipline?: string | null): FigureFamily {
  return FAMILIES.find(([, pattern]) => discipline && pattern.test(discipline))?.[0] ?? 'society'
}

const dayNumber = (now: Date) => Math.floor((now.getTime() - now.getTimezoneOffset() * 60_000) / 86_400_000)

/** The colour of the day, for a page that shows no work. */
export function familyForToday(now = new Date()): FigureFamily {
  const families: FigureFamily[] = ['society', 'earth', 'culture', 'mind', 'system']
  return families[dayNumber(now) % families.length]
}

/**
 * Up to `limit` works. The same order all day, the next work first tomorrow, and
 * neighbours in different colour families for as long as the list allows.
 */
export function figuresForToday<T extends { id: number; discipline?: string | null }>(works: T[], limit = 6, now = new Date()): T[] {
  if (!works.length) return []
  const day = dayNumber(now)
  const start = day % works.length
  const queue = [...works.slice(start), ...works.slice(0, start)]
  const picks: T[] = []
  while (queue.length && picks.length < limit) {
    const last = picks.at(-1)
    const next = last ? queue.findIndex((work) => figureFamily(work.discipline) !== figureFamily(last.discipline)) : 0
    picks.push(...queue.splice(Math.max(next, 0), 1))
  }
  return picks
}

/** The title split where the author paused, so lines break there first. Joining the parts gives the title back. */
export function titlePhrases(title: string): string[] {
  return title.match(/（[^）]*）?|[^：，？！—（]+[：，？！—]*|[：，？！—]+/gu) ?? [title]
}

/** A short term the author put in quotation marks in the title, in the author's own characters. */
export function quotedTerm(title: string): string | null {
  for (const [, term] of title.matchAll(/[“「《〈]([^”」》〉]+)[”」》〉]/gu)) {
    const clean = term.trim()
    if (clean.length > 1 && termSize(clean) <= 6 && !/[，。？！：；、?!]/u.test(clean)) return clean
  }
  return null
}

/** Width of a term in ems: Chinese characters are one, Latin letters and digits about six tenths. */
export function termSize(term: string): number {
  return [...term].reduce((sum, char) => sum + (/[\p{Script=Han}（）]/u.test(char) ? 1 : 0.62), 0)
}
