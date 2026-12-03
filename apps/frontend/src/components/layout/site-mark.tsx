/** The R on a board: the site's letter in the board's own ink, its arrow in solder. */
export function SiteMark({ className }: { className?: string }) {
  return (
    <svg viewBox="15 6 43 46" className={className} aria-hidden="true" focusable="false">
      <path fill="currentColor" d="M17 13h18.5c8.8 0 14.3 4.6 14.3 12 0 5.6-3.2 9.6-8.6 11l11.4 15H40.4L30.5 37.2h-4.2v13.8H17V13Zm9.3 7.7v9.1h8.5c4 0 6.4-1.7 6.4-4.6 0-2.8-2.4-4.5-6.4-4.5h-8.5Z" />
      <path fill="none" stroke="var(--pad)" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" d="M45.5 8.5c4.2 1.4 7.2 4.6 8.4 8.6.5 1.7.9 4.4 1.1 6.9l-6.2-1.2" />
    </svg>
  )
}
