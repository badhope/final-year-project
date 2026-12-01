import { useEffect, useState } from 'react'
import { createFileRoute, redirect, useNavigate } from '@tanstack/react-router'
import { getAuthState } from '@/lib/auth'
import { useMeProfile } from '@/hooks/api/use-modules'
import { useMe } from '@/hooks/api/use-auth'
import { ErrorState, Loading } from '@/components/common/state'
import { MeIdentityHeader } from '@/components/me/me-identity-header'
import { MeTabNav } from '@/components/me/me-tab-nav'
import { MeOverview } from '@/components/me/me-overview'
import { MeLibrary } from '@/components/me/me-library'
import { MePoints } from '@/components/me/me-points'
import { MeSettings } from '@/components/me/me-settings'
import { NotificationsDialog } from '@/components/me/notifications-dialog'
import { normalizeMeTab, type MeTabKey } from '@/components/me/types'

export const Route = createFileRoute('/me')({
  validateSearch: (
    search: Record<string, unknown>,
  ): { tab?: MeTabKey; section?: string; notifications?: boolean; appeal?: number } => {
    const legacyNotifications = search.tab === 'notifications'
    const tab = legacyNotifications ? 'creator' : normalizeMeTab(search.tab)
    const section = typeof search.section === 'string' ? search.section : undefined
    const notifications =
      legacyNotifications ||
      search.notifications === true ||
      search.notifications === '1' ||
      search.notifications === 'true'
    const appeal =
      Number.isInteger(Number(search.appeal)) && Number(search.appeal) > 0
        ? Number(search.appeal)
        : undefined
    return {
      ...(tab ? { tab } : {}),
      ...(section ? { section } : {}),
      ...(notifications ? { notifications: true } : {}),
      ...(appeal ? { appeal } : {}),
    }
  },
  beforeLoad: () => {
    if (!getAuthState().isAuthenticated) throw redirect({ to: '/login', search: { redirect: '/me' } })
  },
  component: MePage,
})

function MePage() {
  const navigate = useNavigate()
  const search = Route.useSearch()
  const profile = useMeProfile()
  const account = useMe()
  const [notificationsOpen, setNotificationsOpen] = useState(Boolean(search.notifications))

  useEffect(() => {
    if (search.notifications) setNotificationsOpen(true)
  }, [search.notifications])

  const setNotificationsVisible = (open: boolean) => {
    setNotificationsOpen(open)
    if (!open && search.notifications) {
      // 关掉弹窗后把深链参数也清掉；否则再点一次铃铛，地址没变化就不会重新打开。
      void navigate({
        to: '/me',
        search: { ...search, notifications: undefined },
        replace: true,
      })
    }
  }

  if (profile.isLoading) return <Loading />
  if (profile.isError || !profile.data) {
    return <ErrorState message="加载我的空间失败" onRetry={() => profile.refetch()} />
  }

  const data = profile.data

  const activeTab: MeTabKey = search.tab ?? 'creator'
  const isCreator = activeTab === 'creator'

  const onTabChange = (tab: MeTabKey) => {
    void navigate({ to: '/me', search: { tab }, replace: true })
  }

  // 四个一级页：创作、收藏、经验、设置。
  // 旧「概览」并入创作，/me?tab=overview 的旧链接在 normalizeMeTab 里落到创作。
  const tabs = [
    { key: 'creator' as const, label: '创作' },
    { key: 'library' as const, label: '收藏' },
    { key: 'points' as const, label: '经验' },
    { key: 'settings' as const, label: '设置' },
  ]

  return (
    <div className="mx-auto w-full max-w-[1120px] space-y-5">
      {/* 头像就是资料入口；通知去顶栏，工作台去抽屉。这里只留“我是谁”和四个页签。 */}
      <section className="public-module p-5 sm:p-7">
        <MeIdentityHeader profile={data} account={account.data} compact={!isCreator} />
      </section>

      <section className="public-module p-5 sm:p-7">
        <MeTabNav tabs={tabs} active={activeTab} onChange={onTabChange} />
        <div className="pt-6 sm:pt-7">
          {activeTab === 'creator' ? (
            <MeOverview
              highlightAppealId={search.appeal}
              workStats={data.work_stats}
            />
          ) : null}
          {activeTab === 'library' ? <MeLibrary section={search.section} /> : null}
          {activeTab === 'points' ? <MePoints /> : null}
          {activeTab === 'settings' ? <MeSettings username={data.username} initialSection={search.section} /> : null}
        </div>
      </section>

      {notificationsOpen ? (
        <NotificationsDialog open={notificationsOpen} onOpenChange={setNotificationsVisible} />
      ) : null}
    </div>
  )
}
