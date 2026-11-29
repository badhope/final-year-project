import { createFileRoute, redirect } from '@tanstack/react-router'

// 公开书单列表已经并入 /issues?tab=reader；/library 作为旧入口保留跳转。
// /library/$listId 仍是公开书单详情，深链不破。
export const Route = createFileRoute('/library/')({
  beforeLoad: () => {
    throw redirect({ to: '/issues', search: { tab: 'reader' } })
  },
})
