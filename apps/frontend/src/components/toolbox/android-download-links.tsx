import { Download, ExternalLink } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { useLang } from '@/lib/i18n'

export function AndroidDownloadLinks({ officialUrl, githubUrl }: { officialUrl: string; githubUrl: string }) {
  const en = useLang() === 'en'
  return (
    <>
      <Button asChild size="sm" className="min-h-11">
        <a href={officialUrl} download>
          <Download aria-hidden="true" />
          {en ? 'Download APK' : '官网下载 APK'}
        </a>
      </Button>
      <Button asChild size="sm" variant="outline" className="min-h-11">
        <a href={githubUrl}>
          <ExternalLink aria-hidden="true" />
          {en ? 'GitHub mirror' : 'GitHub 备用下载'}
        </a>
      </Button>
    </>
  )
}
