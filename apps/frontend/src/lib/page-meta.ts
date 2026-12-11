import { useEffect } from 'react'

export interface PageMeta {
  title: string
  description: string
}

/**
 * Keep the client-side title and description in step when a route is opened
 * through the SPA rather than through the server-rendered shell. The backend
 * owns the canonical tags; this only mirrors the same text after hydration.
 */
export function usePageMeta(meta: PageMeta): void {
  useEffect(() => {
    document.title = meta.title
    let tag = document.head.querySelector<HTMLMetaElement>('meta[name="description"]')
    if (!tag) {
      tag = document.createElement('meta')
      tag.name = 'description'
      document.head.appendChild(tag)
    }
    tag.content = meta.description
  }, [meta.description, meta.title])
}

export const ACCOUNT_PAGE_META = {
  login: {
    title: '登录 — Rubbish',
    description: '回到你的桌面：继续写、回帖，或看看别人最近留下什么。阅读不需要账号。',
  },
  register: {
    title: '注册 — Rubbish',
    description: '注册一个账号，开始写作品、发主题帖和留下回应。阅读不需要账号。',
  },
  forgotPassword: {
    title: '找回密码 — Rubbish',
    description: '填注册邮箱，收一封重置密码的信；邮件里不会告诉你这个地址是否注册过。',
  },
  resetPassword: {
    title: '重设密码 — Rubbish',
    description: '设置新密码。重置链接只用一次，过期后需要重新申请。',
  },
  verifyEmail: {
    title: '验证邮箱 — Rubbish',
    description: '验证邮箱地址，完成账号的最后一步；也可以在这里重新发送验证信。',
  },
} as const

export const FIELD_INDEX_META: PageMeta = {
  title: '方向 · 按学科翻作品 — Rubbish',
  description: '按学科方向翻作品：从具体的问题进去，看看同一领域的人怎么写。',
}
