import { createFileRoute, Link } from '@tanstack/react-router'
import { ArrowUpRight } from 'lucide-react'
import { useDisciplines } from '@/hooks/api/use-modules'
import { PageHeader } from '@/components/common/page-header'
import { ErrorState, LoadingSkeleton } from '@/components/common/state'
import { FIELD_INDEX_META, usePageMeta } from '@/lib/page-meta'

export const Route = createFileRoute('/fields/')({
  component: FieldsIndexPage,
})

function FieldsIndexPage() {
  usePageMeta(FIELD_INDEX_META)
  const disciplines = useDisciplines()

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <PageHeader
        title="方向"
        description="按学科方向翻作品。每个方向都不是分类柜，只是一条可以顺着走的线索。"
      />
      {disciplines.isPending ? (
        <LoadingSkeleton rows={6} />
      ) : disciplines.isError ? (
        <ErrorState message="学科方向没加载出来" onRetry={() => void disciplines.refetch()} />
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {(disciplines.data ?? []).map((discipline) => (
            <Link
              key={discipline.slug}
              to="/fields/$slug"
              params={{ slug: discipline.slug }}
              className="group flex min-h-36 flex-col justify-between rounded-lg border bg-card p-4 transition-colors hover:border-primary/40"
            >
              <span>
                <span className="flex items-start justify-between gap-3">
                  <span className="text-[17px] font-semibold leading-snug group-hover:text-primary">
                    {discipline.name}
                  </span>
                  <ArrowUpRight className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground/40 group-hover:text-primary" />
                </span>
                {discipline.description ? (
                  <span className="mt-2 line-clamp-2 block text-[13px] leading-6 text-muted-foreground">
                    {discipline.description}
                  </span>
                ) : null}
              </span>
              <span className="mt-4 block text-[11px] text-muted-foreground">
                {discipline.subdisciplines.length > 0
                  ? `${discipline.subdisciplines.length} 个细分方向`
                  : '从这里进去'}
              </span>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
