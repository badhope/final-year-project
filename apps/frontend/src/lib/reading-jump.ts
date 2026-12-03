/** Take the reader to a heading and mark it for a moment, so the landing is clear without any movement. */
export function jumpTo(target: Element | null) {
  if (!(target instanceof HTMLElement)) return
  target.scrollIntoView({ block: 'start', behavior: 'instant' })
  document.querySelector('[data-landed]')?.removeAttribute('data-landed')
  target.dataset.landed = ''
  window.setTimeout(() => target.removeAttribute('data-landed'), 2200)
}

/** The last heading above the upper part of the screen. */
export function headingInView(ids: string[]): string | null {
  let found: string | null = null
  for (const id of ids) {
    const node = document.getElementById(id)
    if (!node || node.getBoundingClientRect().top > window.innerHeight * 0.4) break
    found = id
  }
  return found
}
