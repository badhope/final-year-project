import { createFileRoute, redirect } from '@tanstack/react-router'

/** 旧地址：个人主页入口就是 /me。 */
export const Route = createFileRoute('/profile')({
  beforeLoad: () => {
    throw redirect({ to: '/me' })
  },
})
