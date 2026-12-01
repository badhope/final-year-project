import { useEffect } from 'react'
import { createFileRoute, Link, useSearch } from '@tanstack/react-router'
import {
  ArrowRight,
  BookOpen,
  Flag,
  Lock,
  MessageSquare,
  PenLine,
  ShieldAlert,
  Sparkles,
} from 'lucide-react'
import { PageHeader } from '@/components/common/page-header'
import { SectionHeading } from '@/components/common/section-heading'
import { Reveal } from '@/components/motion/reveal'
import { ResearchGuide } from '@/components/guide/research-guide'
import { CommunityGuide } from '@/components/guide/community-guide'
import { CommunityRules } from '@/components/guide/community-rules'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

export const Route = createFileRoute('/guide')({
  validateSearch: (search: Record<string, unknown>) => ({
    tab:
      search.tab === 'help'
        ? 'help'
        : search.tab === 'policies'
          ? 'policies'
          : search.tab === 'authors'
            ? 'authors'
            : 'start',
  }),
  component: GuidePage,
})

const STEPS = [
  {
    no: '01',
    icon: BookOpen,
    title: '读什么',
    body: '不必注册也能读。挑一篇被标出的，或按合集、分区慢慢翻；每篇都从一句开头开始。',
    action: '去作品',
    to: '/catalog' as const,
  },
  {
    no: '02',
    icon: PenLine,
    title: '怎么写',
    body: '长文放进作品，短话留在主题论坛。登录即可发布，不收费用，也不必先攒经验。',
    action: '写第一篇',
    to: '/submissions/new' as const,
  },
  {
    no: '03',
    icon: MessageSquare,
    title: '怎么聊',
    body: '读到想接的话，去主题论坛留一句；发问题、找同伴、约一场讨论，也在那里。',
    action: '去论坛',
    to: '/forum' as const,
  },
]

const BOUNDARIES = [
  {
    icon: Sparkles,
    title: '虚构要标注',
    body: '荒诞、讽刺、思想实验，在标题区或正文开头写清“虚构创作”。别让读者把设定当事实。',
    link: '看完整边界',
    to: '/guide?tab=policies',
  },
  {
    icon: Lock,
    title: '隐私留在门外',
    body: '公开帖不写手机号、身份证、住址、病历和聊天记录。真实姓名与单位，都不是必填。',
    link: '读隐私政策',
    to: '/privacy',
  },
  {
    icon: Flag,
    title: '举报与申诉',
    body: '主题帖、楼层和成员主页都有举报入口；被处理的内容，可以写信到 info@rubbishasci.cn 申诉一次。',
    link: '去反馈墙',
    to: '/forum?view=feedback',
  },
  {
    icon: ShieldAlert,
    title: '这里不做什么',
    body: '不做学术评价，不出具职称、学分、学历或公开证明；站内编号只用于定位，不是正式凭证。',
    link: '看站点边界',
    to: '/about',
  },
]

const FAQ = [
  {
    q: '发东西需要申请吗？',
    a: '不用。注册并登录后就能写作品、发主题帖；审核只处理违规和明显风险，不是入门门槛。',
  },
  {
    q: '不登录能看多少？',
    a: '公开作品和主题帖可以直接读。收藏、关注、发帖与看自己的进度需要登录。',
  },
  {
    q: '写完能改吗？',
    a: '草稿随时改；已公开作品可以在稿件台提交修改。被退回的内容，按意见改完再交一次。',
  },
  {
    q: '为什么有些内容看不到？',
    a: '审核中、已下架或仅作者与运营可见的内容不会出现在公开列表。遇到坏链，可以在反馈墙留一句。',
  },
]

function GuidePage() {
  const { tab } = useSearch({ from: '/guide' })
  useEffect(() => {
    document.title =
      tab === 'authors'
        ? '写一篇 · 怎么用 — Rubbish'
        : tab === 'help'
          ? '说话 · 怎么用 — Rubbish'
          : tab === 'policies'
            ? '边界与处理 · 怎么用 — Rubbish'
            : '怎么用 — Rubbish'
  }, [tab])

  const detail =
    tab === 'authors' ? (
      <ResearchGuide />
    ) : tab === 'help' ? (
      <CommunityGuide />
    ) : tab === 'policies' ? (
      <CommunityRules />
    ) : null

  return (
    <div className="guide-page">
      <div className="public-flow mx-auto w-full max-w-[1100px] space-y-5 sm:space-y-7">
        <section className="public-module public-intro p-5 sm:p-7">
          <PageHeader
            title="指南"
            description="第一次来，先把读、写、聊三条路走一遍；其余规则，遇到再看。"
          />
        </section>

        <section className="public-module p-5 sm:p-7" aria-label="三步上手">
          <SectionHeading
            index="01"
            eyebrow="START HERE"
            title="先走这三步"
            description="读、写、聊，各有一条最短路径；先走一遍，再决定从哪篇开始。"
          />
          <div className="mt-6 grid gap-px overflow-hidden rounded-xl border bg-border sm:grid-cols-3">
          {STEPS.map(({ no, icon: Icon, title, body, action, to }, index) => (
            <Reveal key={no} index={index} className="flex flex-col bg-card p-5 sm:p-6">
              <div className="flex items-start justify-between gap-3">
                <span className="font-serif text-[2.5rem] leading-none tracking-tight text-primary/80">{no}</span>
                <Icon className="mt-1 h-5 w-5 text-muted-foreground" />
              </div>
              <h2 className="mt-4 font-serif text-[1.35rem] tracking-tight">{title}</h2>
              <p className="mt-2 flex-1 text-[14px] leading-6 text-muted-foreground sm:text-[15px] sm:leading-7">{body}</p>
              <Button variant="outline" size="sm" className="mt-5 self-start" asChild>
                <Link to={to}>
                  {action}
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </Button>
            </Reveal>
          ))}
          </div>
        </section>

        <section className="public-module p-5 sm:p-7" aria-label="写之前，先看四条边界">
          <SectionHeading
            index="02"
            eyebrow="BOUNDARIES"
            title="写之前，先看四条边界"
            description="虚构、隐私、举报和站方边界，四件事先说清楚；遇到具体问题再回来查。"
          />
          <div className="mt-6 grid gap-3 sm:grid-cols-2">
            {BOUNDARIES.map(({ icon: Icon, title, body, link, to }) => (
              <div key={title} className="rounded-xl border bg-muted/15 p-4 sm:p-5">
                <h3 className="flex items-center gap-1.5 text-[15px] font-medium">
                  <Icon className="h-4 w-4 text-primary" />
                  {title}
                </h3>
                <p className="mt-2 text-[13px] leading-6 text-muted-foreground">{body}</p>
                <a href={to} className="mt-3 inline-flex items-center gap-0.5 text-[12px] text-primary hover:underline">
                  {link}
                  <ArrowRight className="h-3 w-3" />
                </a>
              </div>
            ))}
          </div>
        </section>

        <section className="public-module p-5 sm:p-7" aria-label="常见问题">
          <SectionHeading
            index="03"
            eyebrow="FAQ"
            title="常见问题"
            description="进门之前最常被问到的四件事；答案短，够用。"
          />
          <div className="mt-2 divide-y">
            {FAQ.map((item) => (
              <details key={item.q} className="group py-4">
                <summary className="flex cursor-pointer list-none items-center justify-between gap-3 text-[15px] font-medium">
                  {item.q}
                  <ArrowRight className="h-4 w-4 shrink-0 text-muted-foreground transition-transform group-open:rotate-90" />
                </summary>
                <p className="mt-2 text-[13px] leading-6 text-muted-foreground">{item.a}</p>
              </details>
            ))}
          </div>
        </section>

        <section className="flex flex-wrap items-center gap-x-4 gap-y-2 px-1 text-[12px] text-muted-foreground">
          <span className="font-medium text-foreground">再走深一点</span>
          <Link
            to="/guide"
            search={{ tab: 'authors' }}
            className={cn('hover:text-primary', tab === 'authors' && 'text-primary')}
          >
            写一篇的流程
          </Link>
          <Link
            to="/guide"
            search={{ tab: 'help' }}
            className={cn('hover:text-primary', tab === 'help' && 'text-primary')}
          >
            说话的流程
          </Link>
          <Link
            to="/guide"
            search={{ tab: 'policies' }}
            className={cn('hover:text-primary', tab === 'policies' && 'text-primary')}
          >
            边界与处理
          </Link>
        </section>

        {detail ? (
          <div className="mt-12 border-t pt-6">
            <Link to="/guide" search={{ tab: 'start' }} className="mb-2 inline-flex items-center gap-1 text-xs text-muted-foreground hover:text-primary">
              ← 回到三步
            </Link>
            {detail}
          </div>
        ) : null}
      </div>
    </div>
  )
}
