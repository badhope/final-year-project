import type { ReactNode } from 'react'
import { AlertCircle, Check } from 'lucide-react'
import { Badge } from '@/components/ui/badge'

// 向导内复用的小字段：错误提示、声明勾选、声明状态徽章。
export function FieldError({ children }: { children: ReactNode }) {
  return (
    <p className="flex items-center gap-1 text-xs text-destructive">
      <AlertCircle className="h-3 w-3" />
      {children}
    </p>
  )
}

export function DeclCheckbox({
  checked,
  onChange,
  label,
  description,
  error,
}: {
  checked: boolean
  onChange: (v: boolean) => void
  label: string
  description: string
  error?: boolean
}) {
  return (
    <label
      className={[
        'flex cursor-pointer items-start gap-3 rounded-md p-2',
        error ? 'bg-destructive/5' : 'hover:bg-muted/40',
      ].join(' ')}
    >
      <input
        type="checkbox"
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
        className="mt-0.5 h-4 w-4"
      />
      <span>
        <span className="block text-sm font-medium">{label}</span>
        <span className="block text-xs text-muted-foreground">
          {description}
        </span>
      </span>
    </label>
  )
}

export function DeclBadge({ ok, label }: { ok: boolean; label: string }) {
  return ok ? (
    <Badge className="bg-emerald-500/15 text-emerald-700 dark:text-emerald-300">
      <Check className="mr-1 h-3 w-3" />
      {label}已确认
    </Badge>
  ) : (
    <Badge variant="outline" className="border-destructive/50 text-destructive">
      {label}未勾选
    </Badge>
  )
}
