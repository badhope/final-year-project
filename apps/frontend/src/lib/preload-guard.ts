// 旧页面懒加载的 chunk 在新版本上线后被替换掉时，Vite 抛 vite:preloadError。
// 这里只负责"要不要刷新"这一判断，便于单测；副作用（reload / sessionStorage）留在 main.tsx。
export const PRELOAD_GUARD_KEY = 'rubbish-preload-guard'
export const PRELOAD_WINDOW_MS = 60_000
export const PRELOAD_MAX_RETRIES = 2

export interface PreloadGuardState {
  n: number
  t: number
}

export interface PreloadDecision {
  reload: boolean
  next: PreloadGuardState
}

/**
 * 决定这次 preloadError 是否值得刷新页面。
 *
 * 首次遇到：刷新并记 1 次。
 * 60 秒窗口内再遇到：刷新并记 2 次。
 * 第三次：不再刷新，把错误留给错误边界——服务端真的坏了时，无限刷新比白屏更糟。
 * 距离上次超过 60 秒：视为新的一轮，计数重置。
 */
export function decidePreloadReload(raw: string | null, now: number): PreloadDecision {
  let state: PreloadGuardState = { n: 0, t: now }
  if (raw) {
    try {
      const parsed = JSON.parse(raw) as Partial<PreloadGuardState>
      if (typeof parsed?.n === 'number' && typeof parsed?.t === 'number') {
        state = { n: parsed.n, t: parsed.t }
      }
    } catch {
      // 存储被写坏了：从头计数，不要因为脏数据卡死
      state = { n: 0, t: now }
    }
  }

  if (now - state.t > PRELOAD_WINDOW_MS) {
    return { reload: true, next: { n: 1, t: now } }
  }
  if (state.n >= PRELOAD_MAX_RETRIES) {
    return { reload: false, next: state }
  }
  return { reload: true, next: { n: state.n + 1, t: state.t } }
}
