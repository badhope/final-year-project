import { createFileRoute, Link } from '@tanstack/react-router'
import { ArrowLeft, MessagesSquare } from 'lucide-react'
import { PageHeader } from '@/components/common/page-header'
import { Button } from '@/components/ui/button'

export const Route = createFileRoute('/403')({
  component: ForbiddenPage,
})

function ForbiddenPage() {
  return (
    <>
      <PageHeader title="这一页需要相应权限" description="说话、回复、收藏对所有人开放。这一页属于站务或内容整理后台，需要相应角色才能进入。" />
      <p className="mb-4 max-w-prose text-sm text-muted-foreground">
        如果你只是想说话，回主题论坛即可；权限问题可以联系站务邮箱。
      </p>
      <div className="flex flex-wrap gap-2">
        <Button asChild>
          <Link to="/forum">
            <MessagesSquare className="h-4 w-4" /> 去主题论坛
          </Link>
        </Button>
        <Button asChild variant="outline">
          <Link to="/me">
            <ArrowLeft className="h-4 w-4" /> 回到我的
          </Link>
        </Button>
      </div>
    </>
  )
}
