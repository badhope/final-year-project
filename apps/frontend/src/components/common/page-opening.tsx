import { useLang } from '@/lib/i18n'

export function PageOpening() {
  const lang = useLang()
  return (
    <div className="page-opening" role="status" data-i18n-skip>
      <div className="page-opening-line">
        <span className="page-opening-name" aria-hidden="true">Rubbish</span>
        <span>{lang === 'en' ? 'Opening page…' : '正在打开页面…'}</span>
      </div>
    </div>
  )
}
