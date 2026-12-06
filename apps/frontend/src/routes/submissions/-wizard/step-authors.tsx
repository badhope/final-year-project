import { useState } from 'react'
import { History } from 'lucide-react'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { DeclCheckbox, FieldError } from './fields'
import { loadLastSubmissionConfig, type LastSubmissionConfig, type WizardForm } from './model'

export function StepAuthors({
  form,
  set,
  fieldError,
}: {
  form: WizardForm
  set: <K extends keyof WizardForm>(key: K, value: WizardForm[K]) => void
  fieldError: (key: string) => boolean
}) {
  const [lastConfig] = useState<LastSubmissionConfig | null>(() =>
    loadLastSubmissionConfig(),
  )

  const useLastConfig = () => {
    if (!lastConfig) return
    set('authors', lastConfig.authors)
    set('affiliations', lastConfig.affiliations)
    set('correspondingAuthorEmail', lastConfig.correspondingAuthorEmail)
    if (lastConfig.license) set('license', lastConfig.license)
    toast.success('已套用上次署名配置，仍可逐项修改')
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold">署名与确认</h2>
          <p className="text-sm text-muted-foreground">
            按实际署名顺序填写；确认联系人和下面的四项承诺。
          </p>
        </div>
        {lastConfig && (
          <Button type="button" variant="outline" size="sm" onClick={useLastConfig}>
            <History className="h-3.5 w-3.5" />
            使用上次署名
          </Button>
        )}
      </div>

      <div className="space-y-2">
        <Label htmlFor="w-authors">
          署名（逗号分隔，按顺序）{' '}
          <span className="text-destructive">*</span>
        </Label>
        <Input
          id="w-authors"
          value={form.authors}
          onChange={(e) => set('authors', e.target.value)}
          placeholder="张三, 李四, 王五"
          className={fieldError('authors') ? 'border-destructive' : ''}
        />
        {fieldError('authors') && <FieldError>至少填写一位署名者</FieldError>}
        <p className="text-xs text-muted-foreground">
          一篇可以有多个作者，按署名顺序用逗号分隔。发布后，其他作者登录自己的账号，
          可在文章页申领共同署名；内容整理核对通过后，这篇也会挂到对方作品列表。
        </p>
      </div>

      <div className="space-y-2">
        <Label htmlFor="w-affiliations">所在单位 / 学校（逗号分隔，选填）</Label>
        <Input
          id="w-affiliations"
          value={form.affiliations}
          onChange={(e) => set('affiliations', e.target.value)}
          placeholder="清华大学计算机系, 北京大学信息学院"
        />
        <p className="text-xs text-muted-foreground">
          多位署名者可按顺序对应填写；只用于站内联系与互评匹配，不对外展示。
        </p>
      </div>

      <div className="space-y-2">
        <Label htmlFor="w-corresp">联系邮箱（选填）</Label>
        <Input
          id="w-corresp"
          type="email"
          value={form.correspondingAuthorEmail}
          onChange={(e) => set('correspondingAuthorEmail', e.target.value)}
          placeholder="corresponding@example.com"
        />
        <p className="text-xs text-muted-foreground">
          互评意见和处理结果会发到这里；留空则用账号注册邮箱。
        </p>
      </div>

      <details className="rounded-lg border bg-muted/10 p-4">
        <summary className="cursor-pointer select-none text-sm font-medium">
          许可与补充声明（选填）
        </summary>
        <p className="mt-2 text-xs text-muted-foreground">
          逐篇保存并在作品页展示；没有的内容写“无”，不要留空冒充已声明。
        </p>
        <div className="mt-3 space-y-3">
        <div className="space-y-2">
          <Label htmlFor="w-license">许可</Label>
          <Input
            id="w-license"
            value={form.license}
            onChange={(e) => set('license', e.target.value)}
            placeholder="CC BY-NC 4.0"
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="w-contributions">署名贡献（选填）</Label>
          <Textarea
            id="w-contributions"
            value={form.authorContributions}
            onChange={(e) => set('authorContributions', e.target.value)}
            placeholder="谁做了什么；不填也行。"
            rows={3}
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="w-funding">资助与支持（选填）</Label>
          <Textarea
            id="w-funding"
            value={form.funding}
            onChange={(e) => set('funding', e.target.value)}
            placeholder="资助方、项目编号；无则写“无”"
            rows={2}
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="w-coi">利益关系说明（选填）</Label>
          <Textarea
            id="w-coi"
            value={form.coiStatement}
            onChange={(e) => set('coiStatement', e.target.value)}
            placeholder="署名者声明无利益关系"
            rows={2}
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="w-data">材料与数据位置（选填）</Label>
          <Textarea
            id="w-data"
            value={form.dataAvailability}
            onChange={(e) => set('dataAvailability', e.target.value)}
            placeholder="数据位置、获取方式或受限说明"
            rows={2}
          />
        </div>
        </div>
      </details>

      <div className="space-y-3 rounded-lg border p-4">
        <div className="text-sm font-medium">提交前确认</div>
        <DeclCheckbox
          checked={form.declOriginal}
          onChange={(v) => set('declOriginal', v)}
          label="原创性声明"
          description="本作品由我独立完成；引用他人内容已标注来源，不存在抄袭或冒充他人。"
          error={fieldError('declOriginal')}
        />
        <DeclCheckbox
          checked={form.declConfidential}
          onChange={(v) => set('declConfidential', v)}
          label="隐私与合规确认"
          description="作品不涉及未公开的涉密数据、他人隐私数据或侵权内容。"
          error={fieldError('declConfidential')}
        />
        <DeclCheckbox
          checked={form.declCopyright}
          onChange={(v) => set('declCopyright', v)}
          label="发布授权"
          description="同意本站按所选许可协议公开展示这篇作品，并做基础校对与导出。"
          error={fieldError('declCopyright')}
        />
        <DeclCheckbox
          checked={form.declRules}
          onChange={(v) => set('declRules', v)}
          label="发布规范确认"
          description="我已阅读并同意《写作与发布规范》：不冒充真实研究、不伪造材料、不侵犯他人隐私与版权。详见站内“写一篇”指南。"
          error={fieldError('declRules')}
        />
      </div>
    </div>
  )
}
