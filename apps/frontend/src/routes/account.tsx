import { createFileRoute, redirect } from '@tanstack/react-router'

/** 旧地址：账号相关全部在 /me。 */
export const Route = createFileRoute('/account')({
  beforeLoad: () => {
    throw redirect({ to: '/me' })
  },
})
