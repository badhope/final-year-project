/**
 * 工具库的分类口径，首页板块、列表、详情页共用一份。
 *
 * 颜色不是装饰：分类决定卡片顶上那 2px。查文献蓝、写作与工具琥珀、数据青、
 * 课程紫——一屏十几张卡，靠颜色分堆比读文字快，也不占位置。
 */

export const TOOLBOX_CATEGORY_LABELS: Record<string, string> = {
  finder: '查文献',
  tool: '写作与工具',
  data: '数据',
  course: '课程',
}

export const TOOLBOX_CATEGORY_LABELS_EN: Record<string, string> = {
  finder: 'Finders',
  tool: 'Writing tools',
  data: 'Data',
  course: 'Courses',
}

/** 卡片顶线的颜色，与分类一一对应；不在册的分类回落站点绿。 */
export const TOOLBOX_CATEGORY_RULE: Record<string, string> = {
  finder: 'bg-sky-600/55',
  tool: 'bg-amber-600/55',
  data: 'bg-teal-600/55',
  course: 'bg-violet-600/50',
}

export function toolboxCategoryLabel(category: string, en = false): string {
  const table = en ? TOOLBOX_CATEGORY_LABELS_EN : TOOLBOX_CATEGORY_LABELS
  return table[category] ?? (en ? category : '其他')
}
