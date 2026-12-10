import { createFileRoute, redirect } from '@tanstack/react-router'

/** 旧地址：阅读记录并进「收藏」页签。 */
export const Route = createFileRoute('/reader')({
  beforeLoad: () => {
    throw redirect({ to: '/me', search: { tab: 'library' } })
  },
})
