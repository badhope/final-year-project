import { createFileRoute, Link, useNavigate, useSearch } from '@tanstack/react-router'
import { ArrowLeft } from 'lucide-react'
import { useResources } from '@/hooks/api/use-modules'
import { useStructures } from '@/hooks/api/use-structures'
import { PageHeader } from '@/components/common/page-header'
import { Pagination } from '@/components/common/pagination'
import { ErrorState } from '@/components/common/state'
import { RowPlaceholders } from '@/components/catalog/catalog-query'
import { CatalogIndexRow } from '../catalog/-catalog-index-row'
import { useLang } from '@/lib/i18n'

export const Route = createFileRoute('/tags/$tag')({
  component: TagPage,
})

/** 标签没有实体，是作品上的一个词。页面把它当一条线索：谁都在这个词下写过什么。 */
function TagPage() {
  const { tag } = Route.useParams()
  const lang = useLang()
  const en = lang === 'en'
  const navigate = useNavigate()
  const search = useSearch({ strict: false }) as { page?: number }
  const page = Math.max(1, Number(search.page) || 1)

  const { data, isLoading, isError, refetch } = useResources({
    tag,
    page,
    page_size: 12,
    sort: 'created_at',
    order: 'desc',
  })

  const total = data?.meta.total ?? 0
  const { shapes, ready } = useStructures((data?.data ?? []).map((item) => item.id))

  return (
    <div className="mx-auto max-w-4xl space-y-5">
      <section className="sheet">
        <Link
          to="/tags"
          className="mb-5 inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-primary"
        >
          <ArrowLeft className="h-4 w-4" />
          {en ? 'All tags' : '全部标签'}
        </Link>

        <div className="pb-3">
          <p className="font-mono text-[11px] text-primary">{en ? 'Tag' : '标签'}</p>
          <PageHeader
            title={tag}
            description={
              en
                ? `Everything filed under “${tag}”. One word is enough to start reading.`
                : `归在「${tag}」这个名下的全部作品。从一个具体的词进去，看同一件事被不同人怎么写。`
            }
          />
          <p className="mt-3 text-xs text-muted-foreground">
            {isLoading ? (en ? 'Counting…' : '正在数…') : en ? `${total} pieces` : `${total} 篇`}
          </p>
        </div>
      </section>

      <section className="sheet">
        {isLoading ? (
          <RowPlaceholders />
        ) : isError ? (
          <ErrorState message={en ? 'This tag did not load' : '这个标签没加载出来'} onRetry={() => void refetch()} />
        ) : data?.data.length ? (
          <>
            <div className="result-list" data-testid="tag-resource-list">
              {data.data.map((item, index) => (
                <CatalogIndexRow
                  key={item.id}
                  index={index}
                  priority={index < 2}
                  resource={item}
                  structure={shapes[item.id]}
                  ready={ready}
                />
              ))}
            </div>
            <Pagination
              page={data.meta.page}
              totalPages={data.meta.total_pages}
              onPageChange={(next) =>
                void navigate({
                  to: '/tags/$tag',
                  params: { tag },
                  search: { page: next },
                })
              }
            />
          </>
        ) : (
          <div className="locator-empty" role="status">
            <h2>{en ? `Nothing under “${tag}” yet` : `「${tag}」下面还没有作品`}</h2>
            <p className="text-sm text-muted-foreground">
              {en
                ? 'Tags are written by authors, not picked from a list. When someone files a piece here, it shows up.'
                : '标签由作者自己写，不是从列表里选的。有人把这个词填进作品，它就会出现在这里。'}
            </p>
            <p className="mt-3">
              <Link to="/tags" className="text-sm text-primary hover:underline">
                {en ? 'Back to all tags' : '回到全部标签'}
              </Link>
            </p>
          </div>
        )}
      </section>
    </div>
  )
}
