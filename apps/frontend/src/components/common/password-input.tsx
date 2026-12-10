import { useState } from 'react'
import { Eye, EyeOff } from 'lucide-react'
import { Input } from '@/components/ui/input'
import { cn } from '@/lib/utils'
import { useLang } from '@/lib/i18n'

/**
 * 带可见切换的密码框。
 *
 * 手机键盘上输密码最容易错在难分辨的字符（l/I/1、O/0），而错误提示
 * 只告诉你「不对」，不告诉你在哪一位错。让用户自己看一眼，比加一条
 * 更长的错误文案更有用。切换按钮不提交表单，可聚焦，带可读标签。
 */
export function PasswordInput({
  className,
  ...props
}: React.ComponentProps<typeof Input>) {
  const [visible, setVisible] = useState(false)
  const lang = useLang()
  return (
    <div className="relative">
      <Input
        {...props}
        type={visible ? 'text' : 'password'}
        className={cn('pr-10', className)}
      />
      <button
        type="button"
        onClick={() => setVisible((value) => !value)}
        aria-label={
          visible
            ? lang === 'en'
              ? 'Hide password'
              : '隐藏密码'
            : lang === 'en'
              ? 'Show password'
              : '显示密码'
        }
        className="absolute inset-y-0 right-0 flex w-10 items-center justify-center rounded-r-md text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
      >
        {visible ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
      </button>
    </div>
  )
}
