import { createFileRoute, redirect } from '@tanstack/react-router'

// 老提醒邮件里写的是 /review/assignments?status=accepted，那时互评台还是路径式。
// 后来互评台收进 /review 的页签，这个地址就变成 404，邮件里的链接全废。
// 这里把它映射回 /review?tab=assignments，其余参数（status 等）原样带过去。
export const Route = createFileRoute('/review/assignments')({
  validateSearch: (search: Record<string, unknown>) => search,
  beforeLoad: ({ search }) => {
    const { tab: _ignored, ...rest } = search
    throw redirect({
      to: '/review',
      search: { ...rest, tab: 'assignments' },
    })
  },
})
