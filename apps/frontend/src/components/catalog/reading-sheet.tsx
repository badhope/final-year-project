import { useRef, type ReactNode } from 'react'
import { Dialog } from 'radix-ui'
import { useLang } from '@/lib/i18n'

export function ReadingSheet({ open, title, onClose, children }: { open: boolean; title: string; onClose: () => void; children: ReactNode }) {
  const opener = useRef<HTMLElement | null>(null)
  const en = useLang() === 'en'
  return <Dialog.Root open={open} onOpenChange={(next) => { if (!next) onClose() }}>
    <Dialog.Portal>
      <Dialog.Overlay className="reading-sheet-overlay" />
      <Dialog.Content className="reading-sheet" aria-describedby={undefined}
        onOpenAutoFocus={() => { opener.current = document.activeElement as HTMLElement | null }}
        onCloseAutoFocus={(event) => { event.preventDefault(); if (opener.current?.isConnected) opener.current.focus({ preventScroll: true }) }}>
        <header><Dialog.Title>{title}</Dialog.Title><Dialog.Close aria-label={en ? 'Close' : '关闭'}>×</Dialog.Close></header>
        {children}
      </Dialog.Content>
    </Dialog.Portal>
  </Dialog.Root>
}
