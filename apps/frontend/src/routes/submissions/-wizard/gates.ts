import { parseListField } from '@/lib/utils'
import type { WizardForm } from './model'

// 提交硬门槛集中在这里，步骤条和提交按钮共用同一套判断。

export interface GateResult {
  key: string
  label: string
  step: number // 所属步骤 0..2
  ok: boolean
}

export function computeGates(f: WizardForm): GateResult[] {
  return [
    {
      key: 'content',
      label: '正文或文件',
      step: 0,
      ok: Boolean(f.file) || f.body.trim().length > 0,
    },
    { key: 'title', label: '标题', step: 1, ok: f.title.trim().length > 0 },
    {
      key: 'discipline',
      label: '话题',
      step: 1,
      // 后端 SubmissionCreate.discipline 必填（min_length=1），前端同口径拦截，避免发布时 422。
      ok: f.discipline.trim().length > 0,
    },
    {
      key: 'abstract',
      label: '开头',
      step: 1,
      ok: f.abstract.trim().length > 0,
    },
    {
      key: 'authors',
      label: '署名',
      step: 1,
      ok: parseListField(f.authors).length > 0,
    },
    {
      key: 'declOriginal',
      label: '原创性声明',
      step: 1,
      ok: f.declOriginal,
    },
    {
      key: 'declConfidential',
      label: '隐私与合规确认',
      step: 1,
      ok: f.declConfidential,
    },
    {
      key: 'declCopyright',
      label: '发布授权',
      step: 1,
      ok: f.declCopyright,
    },
    {
      key: 'declRules',
      label: '发布规范确认',
      step: 1,
      ok: f.declRules,
    },
  ]
}

