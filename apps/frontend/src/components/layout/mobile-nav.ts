import {
  Accessibility,
  Activity,
  Bell,
  BookOpen,
  ClipboardCheck,
  Gavel,
  Home,
  Globe2,
  Building2,
  Compass,
  Sparkles,
  Kanban,
  LayoutDashboard,
  MessagesSquare,
  MessageSquareText,
  ShieldCheck,
  Scale,
  type LucideIcon,
  User,
  FileText,
  Layers3,
} from 'lucide-react'
import { CHIEF_EDITOR_ROLES } from '@/lib/editor-roles'

export interface MobileNavItem {
  to: string
  label: string
  icon: LucideIcon
}

export interface MobileMoreItem {
  to: string
  search?: Record<string, string>
  label: string
  icon: LucideIcon
  /** 仅登录用户可见 */
  auth?: boolean
  adminOnly?: boolean
  /** 任一角色命中即可见（admin 视为全角色） */
  roles?: string[]
  /** 折叠菜单里的分组标题 */
  group: string
}

// 折叠菜单分组顺序
export const MOBILE_MORE_GROUP_ORDER = ['我的空间', '工作台', '社区', '管理'] as const

// 手机端不再渲染底部固定栏：五个主入口进入左侧抽屉，
// 页面本身不再被底部多切掉一层。写作动作在抽屉顶部单独列出。
export const MOBILE_PRIMARY: MobileNavItem[] = [
  { to: '/', label: '首页', icon: Home },
  { to: '/catalog', label: '作品', icon: BookOpen },
  { to: '/issues', label: '合集', icon: Layers3 },
  { to: '/forum', label: '论坛', icon: MessagesSquare },
  { to: '/me', label: '我的', icon: User },
]

// 折叠菜单（header 右上角"⋯"弹出）：收进抽屉时代的次级入口，
// 避免删抽屉后指标/卷期/政策/关于/后台等入口失联。
export const MOBILE_MORE: MobileMoreItem[] = [
  { to: '/workbench', label: '工作台', icon: LayoutDashboard, auth: true, group: '工作台' },
  {
    to: '/submissions/pending',
    label: '内容台',
    icon: Kanban,
    auth: true,
    roles: ['editor', ...CHIEF_EDITOR_ROLES],
    group: '工作台',
  },
  {
    to: '/editor/calibration',
    label: '互评校准',
    icon: Scale,
    auth: true,
    roles: ['editor', ...CHIEF_EDITOR_ROLES],
    group: '工作台',
  },
  { to: '/submissions', label: '稿件台', icon: FileText, auth: true, group: '我的空间' },
  { to: '/me', search: { notifications: '1' }, label: '通知', icon: Bell, auth: true, group: '我的空间' },
  { to: '/review', label: '互评广场', icon: ClipboardCheck, group: '社区' },
  { to: '/explore', label: '动态', icon: Sparkles, group: '社区' },
  { to: '/issues', label: '合集', icon: Layers3, group: '社区' },
  { to: '/library', label: '读者书单', icon: Globe2, group: '社区' },
  { to: '/guide', label: '指南', icon: Compass, group: '社区' },
  { to: '/about', label: '关于此处', icon: Building2, group: '社区' },
  { to: '/status', label: '站点状态', icon: Activity, group: '社区' },
  { to: '/accessibility', label: '可访问性', icon: Accessibility, group: '社区' },
  { to: '/privacy', label: '隐私政策', icon: ShieldCheck, group: '社区' },
  { to: '/forum', search: { view: 'feedback' }, label: '反馈与建议', icon: MessageSquareText, group: '社区' },
  { to: '/admin', label: '站务管理', icon: Gavel, auth: true, roles: [...CHIEF_EDITOR_ROLES], group: '管理' },
]
