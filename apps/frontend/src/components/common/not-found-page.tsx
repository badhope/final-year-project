import { Link } from '@tanstack/react-router'
import { BookOpen, Home } from 'lucide-react'
import { PageHeader } from '@/components/common/page-header'
import { Button } from '@/components/ui/button'

/**
 * 全站 404：替换 TanStack 默认的裸 "Not Found" 文本。
 * 在壳层内渲染（保留导航），给出明确的中文说明与下一步去处。
 */
export function NotFoundPage() {
  return (
    <>
      <PageHeader title="404" description="这一页不在了。链接可能走岔了，或者这一页已经收起。回首页，或去内容库随便翻一篇。" />
      <div className="flex flex-wrap gap-2">
        <Button asChild>
          <Link to="/">
            <Home className="h-4 w-4" />
            返回首页
          </Link>
        </Button>
        <Button asChild variant="outline">
          <Link to="/catalog">
            <BookOpen className="h-4 w-4" />
            去内容库
          </Link>
        </Button>
      </div>
    </>
  )
}
