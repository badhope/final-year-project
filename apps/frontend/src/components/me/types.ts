export const ME_TABS = [
  { key: 'creator', label: '创作数据' },
  { key: 'library', label: '收藏' },
  { key: 'points', label: '经验' },
  { key: 'settings', label: '设置' },
] as const

export type MeTabKey = (typeof ME_TABS)[number]['key']

export const ME_TAB_KEYS = ME_TABS.map((tab) => tab.key)

/** 旧链接里的 overview 是旧工作台；收口后并入「创作」，不丢书签。 */
export function normalizeMeTab(value: unknown): MeTabKey | undefined {
  if (value === 'overview') return 'creator'
  return typeof value === 'string' && ME_TAB_KEYS.includes(value as MeTabKey)
    ? (value as MeTabKey)
    : undefined
}

export function isMeTab(value: unknown): value is MeTabKey {
  return normalizeMeTab(value) !== undefined
}
