export interface TrafficSourceRow {
  key: string
  label: string
  views: number
  percent: number
}

/** 近 30 天阅读入口占比。只展示聚合数，不展示任何读者身份。 */
export function TrafficSources({
  sources,
  total,
}: {
  sources: TrafficSourceRow[]
  total: number
}) {
  return (
    <div className="mt-4 border-t pt-4">
      <div className="flex items-end justify-between gap-3">
        <div>
          <h3 className="text-[13px] font-semibold">读者从哪里来</h3>
          <p className="mt-0.5 text-[10px] text-muted-foreground">
            近 30 天 · 同一会话只计一次，匿名访客也计入
          </p>
        </div>
        <span className="font-mono text-[11px] tabular-nums text-muted-foreground">
          {total} 次打开
        </span>
      </div>

      {sources.length ? (
        <div className="mt-3 space-y-2">
          {sources.map((item) => (
            <div key={item.key} className="grid grid-cols-[4.5rem_minmax(0,1fr)_4.5rem] items-center gap-2">
              <span className="text-[11px] text-muted-foreground">{item.label}</span>
              <span className="h-1.5 overflow-hidden rounded-full bg-muted">
                <span
                  className="block h-full rounded-full bg-primary/60"
                  style={{ width: `${Math.max(2, Math.min(100, item.percent))}%` }}
                />
              </span>
              <span className="text-right font-mono text-[10px] tabular-nums text-muted-foreground">
                {item.percent}% · {item.views}
              </span>
            </div>
          ))}
        </div>
      ) : (
        <p className="mt-3 rounded-md border border-dashed px-3 py-2 text-[11px] text-muted-foreground">
          还没有可归类的访问。首页、搜索、关注页或站外链接打开作品后，这里会出现占比。
        </p>
      )}
    </div>
  )
}
