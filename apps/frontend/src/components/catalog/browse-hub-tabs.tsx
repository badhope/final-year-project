import { Link, useLocation } from '@tanstack/react-router'
import { Search } from 'lucide-react'
import { cn } from '@/lib/utils'

const TABS = [
  { to: '/catalog', label: '作品目录' },
  { to: '/explore', label: '发现' },
  { to: '/tags', label: '标签与归档' },
] as const

/** 作品/发现/标签共用的浏览层级：它们是同一套内容的不同视图，不再各长一套入口。 */
export function BrowseHubTabs({ className }: { className?: string }) {
  const pathname = useLocation().pathname
  return (
    <nav className={cn('mt-7 flex flex-wrap items-center gap-x-6 gap-y-2 border-b', className)}>
      {TABS.map((tab) => {
        const active = pathname === tab.to || pathname.startsWith(`${tab.to}/`)
        return (
          <Link
            key={tab.to}
            to={tab.to}
            aria-current={active ? 'page' : undefined}
            className={cn(
              '-mb-px border-b-2 pb-2.5 text-[15px] transition-colors',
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
        className="ml-auto inline-flex items-center gap-1.5 pb-2.5 text-[13px] text-muted-foreground hover:text-primary"
      >
        <Search className="h-4 w-4" />
        全站搜索
      </Link>
    </nav>
  )
}
