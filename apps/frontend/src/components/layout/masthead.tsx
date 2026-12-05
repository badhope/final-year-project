import { createContext, useContext, useState, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { GroundPlates } from '@/components/layers/ground-plates'
import { cn } from '@/lib/utils'

const Slot = createContext<HTMLElement | null>(null)
/** Inside a page that already has its masthead, a page header is a section heading. */
const Nested = createContext(false)

/** The place under the site bar where every page puts its title, so no page can invent its own. */
export function MastheadFrame({ children, className }: { children: ReactNode; className?: string }) {
  const [slot, setSlot] = useState<HTMLElement | null>(null)
  return (
    <Slot.Provider value={slot}>
      <div ref={setSlot} className="masthead-slot" />
      <div className={className}>{children}</div>
    </Slot.Provider>
  )
}

export function NestedPage({ children }: { children: ReactNode }) {
  return <Nested.Provider value>{children}</Nested.Provider>
}

export function useNestedPage() {
  return useContext(Nested)
}

/** The board that opens a page. Give it a title and, where the page has them, its tools and its tabs. */
export function Masthead({ title, note, actions, back, children, cover, className }: {
  title?: ReactNode
  note?: ReactNode
  actions?: ReactNode
  back?: ReactNode
  children?: ReactNode
  /** A single picture that belongs to this page (a topic cover), pinned to the board's corner. */
  cover?: ReactNode
  className?: string
}) {
  const slot = useContext(Slot)
  const board = (
    <section className={cn('masthead board', cover && 'has-cover', className)}>
      <GroundPlates />
      <div className="masthead-in">
        {back}
        {(title || actions) && <div className="masthead-row">
          <div>
            {title && <h1>{title}</h1>}
            {note && <p className="masthead-note">{note}</p>}
          </div>
          {actions && <div className="masthead-actions">{actions}</div>}
        </div>}
        {children}
      </div>
      {cover && <div className="masthead-cover">{cover}</div>}
    </section>
  )
  return slot ? createPortal(board, slot) : board
}
