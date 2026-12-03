import type { ReactNode } from 'react'
import { Masthead } from './masthead'

/** Sign-in, registration and recovery: the site's board with the question on it, the form on paper. */
export function AccountPage({ title, note, children }: { title: string; note?: ReactNode; children: ReactNode }) {
  return (
    <>
      <Masthead className="account-board" title={title} note={note} />
      <div className="account-page">{children}</div>
    </>
  )
}
