/**
 * 发布类型（赛道）配置。
 *
 * 下一步会增加远多于当前三项的赛道；这里保持“数据在前、界面在后”：
 * 新增赛道只加一条配置，选择器、预览摘要、提交映射都自动跟着走。
 * `type` / `paperKind` 是后端现有的投稿协议字段，不要在界面里散写魔法值。
 */
export type SubmissionTypeValue = 'paper' | 'tutorial' | 'book' | 'dataset'
export type SubmissionPaperKind = 'serious' | 'absurd'

export interface SubmissionKind {
  id: string
  label: string
  summary: string
  description: string
  type: SubmissionTypeValue
  paperKind: SubmissionPaperKind
  /** 选择器里的短标签，例如“可互评”。 */
  badge?: string
}

export const SUBMISSION_KINDS: SubmissionKind[] = [
  {
    id: 'research',
    label: '研究长文',
    summary: '把真问题写实，材料能对上，论证走完',
    description:
      '适合论文、研究报告与方法复盘。按研究骨架排版，可申请互评；命题与材料必须经得起追问。',
    type: 'paper',
    paperKind: 'serious',
    badge: '可互评',
  },
  {
    id: 'absurd',
    label: '荒诞写作',
    summary: '用正经文章格式，论证一个荒诞命题',
    description:
      '适合以论文格式写荒诞命题、反讽或思想实验。格式与研究长文一致，但允许命题本身是荒诞的。',
    type: 'paper',
    paperKind: 'absurd',
    badge: '可互评',
  },
  {
    id: 'free',
    label: '自由创作',
    summary: '小说、随笔、评论、指南、吐槽，不套研究骨架',
    description:
      '适合小说、散文、评论、教程、吐槽与实验性写作。不要求摘要、关键词或参考文献，按创作版式发布。',
    type: 'tutorial',
    paperKind: 'serious',
    badge: '自由版式',
  },
]

export function submissionKindId(
  type: string,
  paperKind: string,
): string {
  if (type === 'tutorial') return 'free'
  return paperKind === 'absurd' ? 'absurd' : 'research'
}

export function findSubmissionKind(id: string): SubmissionKind {
  return SUBMISSION_KINDS.find((kind) => kind.id === id) ?? SUBMISSION_KINDS[0]
}

export function submissionKindLabel(
  type: string,
  paperKind: string,
): string {
  return findSubmissionKind(submissionKindId(type, paperKind)).label
}
