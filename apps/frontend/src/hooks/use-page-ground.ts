import { useLayoutEffect } from 'react'

/** Lets the site header share the colour of the field under it while a page shows one. */
export function usePageGround(family: string | undefined) {
  useLayoutEffect(() => {
    if (!family) return
    document.body.dataset.family = family
    return () => { delete document.body.dataset.family }
  }, [family])
}
