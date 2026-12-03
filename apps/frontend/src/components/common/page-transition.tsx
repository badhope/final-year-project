import type { ReactNode } from 'react'
import { useRouterState } from '@tanstack/react-router'

/** Pages appear as soon as they are ready. A thin bar shows only while the next one is still on its way. */
export function PageTransition({ children }: { children: ReactNode }) {
  const pending = useRouterState({ select: (state) => state.status === 'pending' })
  return (
    <>
      {pending && <div className="pointer-events-none fixed inset-x-0 top-0 z-[80] h-0.5 overflow-hidden" aria-hidden>
        <div className="route-progress h-full w-1/3 bg-[var(--pad)]" />
      </div>}
      {children}
    </>
  )
}
