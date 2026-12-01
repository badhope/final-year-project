// 各合集主题名：合集页、作品页与内容库按组筛选共用同一份口径。
export const ISSUE_TITLES: Record<string, string> = {
  '01': '从这里读起',
  '02': '方法与材料',
  '03': '第三版 · 日常观察',
  '04': '语言与人',
  '05': '游戏与规则',
  '06': '游戏、语言与身体',
  '07': '持续更新 · 不限主题',
  '08': '阅读与媒介',
  '09': '身体与日常',
  '10': '一年之后',
}

// 合集说明不写“卷、期、刊号”，只讲这条线收什么、适合谁。
export const ISSUE_INTROS: Record<string, string> = {
  '01': '先看几篇把问题、材料与结论都摆清楚的稿。第一次来，从这里进。',
  '02': '方法不是装饰。收的是怎么找材料、怎么复核、怎么把过程写到别人能跟着走。',
  '03': '第三版从这里收稿：食堂、宿舍、通勤、一场雨，新稿也先落在这里。日常里也有能核对的结构。',
  '04': '口头禅、翻译腔、网络热词。语言怎么改人和人的距离。',
  '05': '规则一改，行为就变。游戏、排队、平台机制，都算。',
  '06': '身体在规则里怎么动，语言又怎么把身体写出来。',
  '07': '历史入口，不再接收新稿；原先的持续更新稿已并入第三版。',
  '08': '谁在读、读什么、读完变成谁。阅读这件事本身也值得拆开看。',
  '09': '睡眠、疼痛、疲劳与注意力。身体不是背景，它一直在参与论证。',
  '10': '一年之后再回头看：哪些判断站住了，哪些只是当时的情绪。',
}

export function issueNo(issue: string): string {
  return String(Number(issue)).padStart(2, '0')
}


// English survives only where a human wrote it; unknown collections stay
// descriptive instead of being machine-translated.
const ISSUE_TITLES_EN: Record<string, string> = {
  '01': 'Read from here',
  '02': 'Methods and material',
  '03': 'Edition 3 · Everyday observations',
  '04': 'Language and people',
  '05': 'Games and rules',
  '06': 'Games, language, bodies',
  '07': 'Always open · any subject',
  '08': 'Reading and media',
  '09': 'Bodies and days',
  '10': 'A year later',
}

const ISSUE_INTROS_EN: Record<string, string> = {
  '01': 'Pieces that put the question, the material and the conclusion on the same table. First visit? Start here.',
  '02': 'Method is not decoration. How material is found, checked and written down so someone else can follow.',
  '03': 'The third edition collects here: canteens, dorms, commutes, rainstorms. New work lands here too. Ordinary days have structures you can check.',
  '04': 'Verbal tics, translationese, internet slang. How language moves the distance between people.',
  '05': 'Change the rule and behaviour changes. Games, queues, platform mechanics — all of it counts.',
  '06': 'How bodies move inside rules, and how language writes the body back out.',
  '07': 'A historical entrance; new work no longer lands here. The old rolling desk has been folded into Edition 3.',
  '08': 'Who reads, what they read, who they become. Reading itself is worth taking apart.',
  '09': 'Sleep, pain, fatigue, attention. The body is not background; it keeps joining the argument.',
  '10': 'Looking back a year on: which judgements held, and which were only the mood of the moment.',
}

export type IssueLang = 'zh' | 'en'

export function issueTitle(issue: string, lang: IssueLang = 'zh'): string {
  if (lang === 'en') return ISSUE_TITLES_EN[issue] ?? 'Current batch'
  return ISSUE_TITLES[issue] ?? '当前批次'
}

export function issueIntro(issue: string, lang: IssueLang = 'zh'): string {
  if (lang === 'en') {
    return ISSUE_INTROS_EN[issue] ?? 'No note for this collection yet. Open it and read in order.'
  }
  return ISSUE_INTROS[issue] ?? '这一组还没有写说明；先点进去，按顺序读。'
}


/** Flattened collection index: order by collection number, not by volume. */
export function sortCollections<T extends { volume: string; issue: string }>(rows: T[]): T[] {
  return rows
    .slice()
    .sort(
      (a, b) => Number(a.issue) - Number(b.issue) || Number(a.volume) - Number(b.volume),
    )
}
