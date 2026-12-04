import { Link, createFileRoute } from '@tanstack/react-router'
import { ArrowLeft } from 'lucide-react'
import { AgreementReader } from '@/components/auth/registration-agreement'
import { PageHeader } from '@/components/common/page-header'

export const Route = createFileRoute('/privacy')({
  component: PrivacyPage,
})

function PrivacyPage() {
  return (
    <div className="mx-auto max-w-3xl">
      <Link to="/" className="mb-4 inline-flex items-center text-sm text-muted-foreground hover:text-primary">
        <ArrowLeft className="mr-1 h-4 w-4" />返回首页
      </Link>
      <PageHeader title="隐私政策及用户服务协议" />
      <AgreementReader />
      <a href="/api/privacy#site-details" className="mt-8 inline-block text-sm text-primary underline">本站数据处理说明</a>
    </div>
  )
}
