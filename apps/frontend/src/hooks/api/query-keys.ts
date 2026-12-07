import type { ResourceListParams } from '@/lib/types'

// query key 工厂，避免散落字符串
export const keys = {
  catalog: {
    list: (params: ResourceListParams) => ['catalog', 'list', params] as const,
    detail: (id: number) => ['catalog', 'detail', id] as const,
    stats: () => ['catalog', 'stats'] as const,
  },
  reader: {
    progress: (id: number) => ['reader', 'progress', id] as const,
    history: (page = 1, pageSize = 5) => ['reader', 'history', page, pageSize] as const,
  },
  submission: {
    // page 必须进 key：queryFn 用了它，key 里没有就会出现「翻页后 60 秒内
    // 仍显示上一页」（staleTime 内命中同一 key 不会 refetch）。
    mine: (status?: string, page = 1, pageSize = 20) =>
      ['submissions', 'mine', status ?? 'all', page, pageSize] as const,
    all: (status?: string, page = 1, pageSize = 20) =>
      ['submissions', 'all', status ?? 'all', page, pageSize] as const,
    pending: (page = 1, pageSize = 20) =>
      ['submissions', 'pending', page, pageSize] as const,
    detail: (id: number) => ['submissions', 'detail', id] as const,
    assignments: (id: number) => ['submissions', id, 'assignments'] as const,
    reports: (id: number) => ['submissions', id, 'reports'] as const,
    versions: (id: number) => ['submissions', id, 'versions'] as const,
  },
  review: {
    myAssignments: (status?: string, page = 1, pageSize = 20, overdue = false) =>
      ['review', 'my-assignments', status ?? 'all', page, pageSize, overdue] as const,
    assignment: (id: number) => ['review', 'assignment', id] as const,
    // 审稿人查看分配稿件的完整内容
    submission: (assignmentId: number) =>
      ['review', 'assignment', assignmentId, 'submission'] as const,
  },
  library: {
    list: (page = 1, pageSize = 20) => ['library', 'list', page, pageSize] as const,
    public: (page = 1, pageSize = 12) => ['library', 'public', page, pageSize] as const,
    subscribed: (page = 1, pageSize = 12) => ['library', 'subscribed', page, pageSize] as const,
    detail: (id: number) => ['library', 'detail', id] as const,
    subscription: (id: number) => ['library', 'subscription', id] as const,
  },
  forum: {
    starter: () => ['forum', 'starter'] as const,
    credit: () => ['forum', 'credit'] as const,
  },
  notifications: {
    // pageSize 也要进 key：仪表盘取 (1,5)、通知页取 (1,20)，
    // 只带 page 会让两者共用一个缓存条目、互相污染数据。
    list: (page = 1, pageSize = 20) =>
      ['notifications', 'list', page, pageSize] as const,
    unread: () => ['notifications', 'unread'] as const,
  },
  recommendations: {
    me: (limit = 10) => ['recommendations', 'me', limit] as const,
  },
  admin: {
    users: (limit = 50, offset = 0) => ['admin', 'users', limit, offset] as const,
    usersSearch: (limit = 50, offset = 0, query = '') =>
      ['admin', 'users', limit, offset, query] as const,
    audit: (limit = 50, offset = 0) => ['admin', 'audit', limit, offset] as const,
    siteSettings: () => ['admin', 'site-settings'] as const,
    reviewMode: () => ['admin', 'review-mode'] as const,
    claims: (status: string) => ['admin', 'claims', status] as const,
    releaseIssues: () => ['admin', 'release-issues'] as const,
    releaseManifests: (volume: string, issue: string) =>
      ['admin', 'release-manifests', volume, issue] as const,
  },
  claims: {
    status: (resourceId: number) => ['claims', 'status', resourceId] as const,
  },
  follows: {
    author: (name: string) => ['follows', 'author', name] as const,
    discipline: (slug: string) => ['follows', 'discipline', slug] as const,
    myAuthors: (page = 1, pageSize = 20) => ['follows', 'my-authors', page, pageSize] as const,
    myDisciplines: () => ['follows', 'my-disciplines'] as const,
  },
  gamification: {
    profile: () => ['gamification', 'profile'] as const,
    ladder: () => ['gamification', 'ladder'] as const,
  },
  announcements: {
    active: () => ['announcements', 'active'] as const,
    all: () => ['announcements', 'all'] as const,
  },
  quality: {
    rubric: () => ['quality', 'rubric'] as const,
  },
  issuePlan: () => ['catalog', 'issue-plan'] as const,
} as const
