/**
 * 站内封面图库（public/covers/）的前端索引。
 *
 * 后端 `catalog/cover_defaults.py` 用同一套 slug；作者选图时必须提交
 * `/covers/<slug>-<1..6>.jpg`，后端只放行这 60 条路径。
 */
export interface CoverOption {
  path: string
  slug: CoverSlug
  topic: string
  index: 1 | 2 | 3 | 4 | 5 | 6
}

export type CoverSlug =
  | 'computer-science'
  | 'information-science'
  | 'management'
  | 'psychology'
  | 'life-science'
  | 'physics'
  | 'mathematics'
  | 'humanities'
  | 'ecology'
  | 'social-science'

export const COVER_TOPICS: { slug: CoverSlug; topic: string }[] = [
  { slug: 'computer-science', topic: '计算机' },
  { slug: 'information-science', topic: '信息科学' },
  { slug: 'management', topic: '管理' },
  { slug: 'psychology', topic: '心理' },
  { slug: 'life-science', topic: '生命科学' },
  { slug: 'physics', topic: '物理' },
  { slug: 'mathematics', topic: '数学' },
  { slug: 'humanities', topic: '人文' },
  { slug: 'ecology', topic: '生态' },
  { slug: 'social-science', topic: '社会科学' },
]

export const COVER_LIBRARY: CoverOption[] = COVER_TOPICS.flatMap(({ slug, topic }) =>
  ([1, 2, 3, 4, 5, 6] as const).map((index) => ({
    path: `/covers/${slug}-${index}.jpg`,
    slug,
    topic,
    index,
  })),
)

// 与后端 _CATEGORY_SLUGS 保持同一匹配顺序；只用于“推荐”分组，
// 不决定最终保存值，作者仍可任选全部 30 张。
const DISCIPLINE_RULES: { keywords: string[]; slug: CoverSlug }[] = [
  { keywords: ['计算机', '软件', '网络空间', '电子信', '人工智能'], slug: 'computer-science' },
  { keywords: ['图书情报', '信息资源', '新闻传播'], slug: 'information-science' },
  { keywords: ['管理', '工商', '公共管理', '会计', '图书'], slug: 'management' },
  { keywords: ['心理'], slug: 'psychology' },
  { keywords: ['医', '药', '生物', '农', '林', '食品'], slug: 'life-science' },
  { keywords: ['物理', '天文', '力学', '光学', '材料'], slug: 'physics' },
  { keywords: ['数学', '统计'], slug: 'mathematics' },
  { keywords: ['文学', '历史', '哲学', '艺术', '语言', '音乐', '美术'], slug: 'humanities' },
  { keywords: ['生态', '环境', '地理', '地质', '气象', '海洋'], slug: 'ecology' },
  { keywords: ['经济', '法', '政治', '社会', '教育', '体育', '民族', '马理'], slug: 'social-science' },
]

export function coverSlugForDiscipline(discipline: string | null | undefined): CoverSlug {
  if (!discipline) return 'social-science'
  for (const rule of DISCIPLINE_RULES) {
    if (rule.keywords.some((keyword) => discipline.includes(keyword))) {
      return rule.slug
    }
  }
  return 'social-science'
}

export function recommendedCovers(
  discipline: string | null | undefined,
): CoverOption[] {
  const slug = coverSlugForDiscipline(discipline)
  return COVER_LIBRARY.filter((cover) => cover.slug === slug)
}
