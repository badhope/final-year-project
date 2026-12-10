import { createFileRoute, redirect } from '@tanstack/react-router'

/** 旧地址：通知列表现在是 /me 上的一个抽屉。 */
export const Route = createFileRoute('/notifications')({
  beforeLoad: () => {
    throw redirect({ to: '/me', search: { notifications: true } })
  },
})
