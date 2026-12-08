import type { ReactNode } from 'react'
import type { LucideIcon } from 'lucide-react'

/**
 * 每个首页模块的"身份证"：编号、色带、kicker 与主题纹样。
 * 之前各段只有一行 h2，颜色还继承成了浅色，压在浅绿 wash 上几乎读不出来；
 * 现在统一在这里给出明确的层级：编号定位置，色带定模块，标题用正文墨色。
 */
export function ModuleHead({
  index,
  kicker,
  title,
  note,
  icon: Icon,
  action,
}: {
  index: string
  kicker: string
  title: string
  note?: string
  icon: LucideIcon
  action?: ReactNode
}) {
  return (
    <header className="module-head">
      <span className="module-index" aria-hidden="true">
        {index}
      </span>
      <div className="module-titles">
        <span className="module-kicker">
          <Icon className="module-icon" aria-hidden="true" />
          {kicker}
        </span>
        <h2 className="module-title" data-i18n-skip>
          {title}
        </h2>
        {note && (
          <p className="module-note" data-i18n-skip>
            {note}
          </p>
        )}
      </div>
      {action && <div className="module-action">{action}</div>}
    </header>
  )
}
