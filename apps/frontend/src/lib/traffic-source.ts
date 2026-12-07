export type TrafficSource =
  | 'home'
  | 'search'
  | 'following'
  | 'series'
  | 'internal'
  | 'external'
  | 'direct'

export const TRAFFIC_SOURCE_LABELS: Record<TrafficSource, string> = {
  home: '首页',
  search: '搜索',
  following: '关注',
  series: '系列',
  internal: '站内其他',
  external: '外链',
  direct: '直接访问',
}

/** Classify the internal route a reader came from. */
export function pathSource(value: string): TrafficSource {
  const clean = value.trim()
  if (!clean.startsWith('/')) return 'internal'
  const [route, query = ''] = clean.split('#')[0].split('?')
  if (route === '/') return 'home'
  if (route.startsWith('/search')) return 'search'
  if (route.startsWith('/explore')) {
    return new URLSearchParams(query).get('tab') === 'following' ? 'following' : 'internal'
  }
  if (route.startsWith('/series')) return 'series'
  return 'internal'
}

/**
 * Decide the source for one public page view.
 *
 * `previousPath` is the last route seen by the mounted tracker, so same-tab
 * navigation from home/search/following beats the browser's original
 * document.referrer (which does not change during SPA navigation). With no
 * previous route we fall back to the browser referrer.
 */
export function resolveTrafficSource(
  previousPath: string | null,
  referrer: string | null,
  origin = typeof window === 'undefined' ? '' : window.location.origin,
): TrafficSource {
  if (previousPath) return pathSource(previousPath)
  if (!referrer) return 'direct'
  try {
    const url = new URL(referrer)
    if (origin && url.origin === origin) return pathSource(url.pathname + url.search)
    return 'external'
  } catch {
    return 'direct'
  }
}
