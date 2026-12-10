import { createFileRoute, redirect } from '@tanstack/react-router'

/**
 * 合集没有「全部」列表页，索引就是 /issues。
 * 之前这里没有任何页面，路径却在 SPA 前缀里，深链打开是 200 配一张前端 404。
 */
export const Route = createFileRoute('/collections/')({
  beforeLoad: () => {
    throw redirect({ to: '/issues' })
  },
})
