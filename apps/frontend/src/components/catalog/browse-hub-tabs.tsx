import { Link, useLocation } from '@tanstack/react-router'
import { Search } from 'lucide-react'
import { cn } from '@/lib/utils'

const TABS = [
  { to: '/catalog', label: '作品' },
  { to: '/issues', label: '合集' },
  { to: '/explore', label: '发现' },
  { to: '/tags', label: '标签' },
] as const

/** 作品、合集、发现、标签共用一套浏览层级：同一批内容的不同读法，不再各占一个一级入口。 */
export function BrowseHubTabs({ className }: { className?: string }) {
  const pathname = useLocation().pathname
  return (
    <nav className={cn('mt-6 flex flex-wrap items-center gap-x-4 gap-y-2 border-b sm:gap-x-5', className)} aria-label="作品浏览层级">
      {TABS.map((tab) => {
        const active =
          pathname === tab.to ||
          pathname.startsWith(`${tab.to}/`) ||
          (tab.to === '/issues' && pathname.startsWith('/collections/'))
        return (
          <Link
            key={tab.to}
            to={tab.to}
            aria-current={active ? 'page' : undefined}
            className={cn(
              '-mb-px border-b-2 pb-2.5 text-[14px] transition-colors sm:text-[15px]',
              active
                ? 'border-primary font-semibold text-foreground'
                : 'border-transparent text-muted-foreground hover:text-foreground',
            )}
          >
            {tab.label}
          </Link>
        )
      })}
      <Link
        to="/search"
        className="ml-auto inline-flex items-center gap-1.5 pb-2.5 text-[12px] text-muted-foreground hover:text-primary"
      >
        <Search className="h-3.5 w-3.5" />
        搜索
      </Link>
    </nav>
  )
}
