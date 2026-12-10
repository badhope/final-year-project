import { Link } from '@tanstack/react-router'
import { Download, ExternalLink, Smartphone } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { useLang } from '@/lib/i18n'

interface AndroidClientItem {
  slug: string
  name: string
  url: string
  summary: string
  caveat: string
  github_download_url?: string | null
}

/**
 * 「全部」视图顶部那条官网客户端。
 *
 * 它不该和普通工具挤在同一行：两颗下载按钮会把第一行卡片一起撑高，分类也说不通
 * （安卓版是站点自己的客户端，不是「写作与工具」）。单独一条横带，下载、备用、
 * 安装说明都在手边。
 */
export function AndroidClientBanner({ item }: { item: AndroidClientItem }) {
  const en = useLang() === 'en'
  return (
    <section
      aria-labelledby="android-client-title"
      className="relative overflow-hidden rounded-2xl bg-[#0b3a2c] px-5 py-5 text-emerald-50 shadow-[0_16px_40px_-28px_rgba(6,42,32,0.9)]"
    >
      <span
        aria-hidden
        className="pointer-events-none absolute -right-12 -top-16 size-52 rounded-full bg-emerald-300/10 blur-2xl"
      />
      <div className="relative flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex min-w-0 items-start gap-4">
          <span className="grid size-12 shrink-0 place-items-center rounded-2xl bg-white/10 ring-1 ring-white/15">
            <Smartphone className="h-5 w-5" aria-hidden="true" />
          </span>
          <div className="min-w-0">
            <p className="text-[11px] uppercase tracking-[0.16em] text-emerald-200/70">
              {en ? 'Official app · Android' : '官方客户端 · Android'}
            </p>
            <h2 id="android-client-title" className="mt-1 text-xl font-semibold leading-snug">
              <Link
                to="/toolbox/$slug"
                params={{ slug: item.slug }}
                className="underline-offset-4 hover:underline"
              >
                {item.name}
              </Link>
            </h2>
            <p className="mt-1 max-w-xl text-sm leading-relaxed text-emerald-50/80">
              {item.summary}
            </p>
            <p className="mt-1.5 text-[11px] leading-relaxed text-emerald-200/55">{item.caveat}</p>
          </div>
        </div>
        <div className="flex shrink-0 flex-wrap items-center gap-2 sm:justify-end">
          <Button asChild className="min-h-11 bg-white text-emerald-950 hover:bg-emerald-50">
            <a href={item.url} download>
              <Download aria-hidden="true" />
              {en ? 'Download APK' : '官网下载 APK'}
            </a>
          </Button>
          {item.github_download_url ? (
            <Button
              asChild
              variant="outline"
              className="min-h-11 border-white/25 bg-transparent text-emerald-50 hover:bg-white/10 hover:text-white"
            >
              <a href={item.github_download_url} target="_blank" rel="noopener noreferrer">
                <ExternalLink aria-hidden="true" />
                {en ? 'GitHub mirror' : 'GitHub 备用下载'}
              </a>
            </Button>
          ) : null}
          <Link
            to="/toolbox/$slug"
            params={{ slug: item.slug }}
            className="inline-flex min-h-11 items-center px-1 text-xs text-emerald-200/75 underline underline-offset-4 hover:text-white"
          >
            {en ? 'Install notes' : '安装说明'}
          </Link>
        </div>
      </div>
    </section>
  )
}
