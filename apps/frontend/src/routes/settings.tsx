import { createFileRoute, redirect } from '@tanstack/react-router'

/**
 * 旧地址：设置页早已并入 /me 的「设置」页签。
 * 后端仍把它当作 SPA 路径，深链会 200；这里接到真实页面，别让人看到 404。
 */
export const Route = createFileRoute('/settings')({
  beforeLoad: () => {
    throw redirect({ to: '/me', search: { tab: 'settings' } })
  },
})
