import { StrictMode } from 'react'
import { isAxiosError } from 'axios'
import { createRoot } from 'react-dom/client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { RouterProvider, createRouter } from '@tanstack/react-router'
import { routeTree } from './routeTree.gen'
import { ThemeProvider } from './components/theme-provider'
import { I18nRuntime } from './components/i18n-runtime'
import { initLang } from './lib/i18n'
import { AppErrorBoundary } from './components/common/error-boundary'
import { PageOpening } from './components/common/page-opening'
import { ProblemDialogHost } from './components/common/problem-dialog'
import { initMonitoring, installGlobalErrorHandlers } from './lib/monitoring'
import { installProblemToasts } from './lib/notify'
import { installQaAuth } from './lib/qa'
// 衬线字体（自托管可变字重，中文按 unicode-range 分片按需加载）
import './index.css'

// 上线换了构建产物后，仍停在旧页面的浏览器懒加载的是旧 hash chunk。
// 那个文件已经被新版本替换掉时，Vite 会抛 vite:preloadError，表现为
// 「点注册没反应」「切页面白屏」。这里整页刷新去拿新入口，而不是把错误丢给用户。
// 60 秒内最多重试 2 次，防止服务端真的坏掉时刷新死循环。
const PRELOAD_GUARD = 'rubbish-preload-guard'
window.addEventListener('vite:preloadError', (event) => {
  try {
    event.preventDefault()
    const now = Date.now()
    const raw = sessionStorage.getItem(PRELOAD_GUARD)
    const state = raw ? (JSON.parse(raw) as { n: number; t: number }) : { n: 0, t: now }
    if (now - state.t > 60_000) {
      state.n = 0
      state.t = now
    }
    if (state.n >= 2) return
    state.n += 1
    sessionStorage.setItem(PRELOAD_GUARD, JSON.stringify(state))
    window.location.reload()
  } catch {
    window.location.reload()
  }
})

// 语言先于 React 定下来：共享的 ?lang=en 链接不应先闪一帧中文。
initLang()

// window.onerror + unhandledrejection 兜底（ErrorBoundary 只覆盖渲染期错误）
installGlobalErrorHandlers()
// Every error/warning toast also opens the compact diagnostic card.
installProblemToasts()
// QA-only machine identity; no-op in normal builds.
installQaAuth()
// 监控后端初始化。未配置 VITE_SENTRY_DSN 时为 no-op；
// 不 await —— 上报能力晚几十毫秒就绪不影响首屏，错误在此之前由 console reporter 兜住。
void initMonitoring()

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      // One retry for transient failures, but never for 429: the API
      // interceptor already does a bounded GET retry, and a second
      // query-level retry would hammer a bucket that is still full.
      retry: (failures, error) => failures < 1 && !(isAxiosError(error) && error.response?.status === 429),
      // 切回标签页/网络恢复时刷新：站点内容会更新（新发布文章、评论），
      // 关闭聚焦刷新会让用户看到过期目录（此前 5 分钟内看不到新发表）。
      refetchOnWindowFocus: true,
      refetchOnReconnect: true,
    },
  },
})

const router = createRouter({
  routeTree,
  defaultPreload: 'intent',
  // 30 秒内 hover 预取不重复打接口；0 会让每次 hover 都重新预取。
  defaultPreloadStaleTime: 30_000,
  scrollRestoration: true,
  context: { queryClient },
  defaultPendingComponent: PageOpening,
  defaultPendingMs: 120,
  // 已经显示 opening 后至少停留 280ms；否则 120–150ms 的快速路由会出现一次闪屏。
  defaultPendingMinMs: 280,
})

declare module '@tanstack/react-router' {
  interface Register {
    router: typeof router
  }
}

const root = document.getElementById('root')!
createRoot(root).render(
  <StrictMode>
    <ThemeProvider>
      <I18nRuntime />
      <ProblemDialogHost />
      <QueryClientProvider client={queryClient}>
        <AppErrorBoundary>
          <RouterProvider router={router} />
        </AppErrorBoundary>
      </QueryClientProvider>
    </ThemeProvider>
  </StrictMode>,
)
