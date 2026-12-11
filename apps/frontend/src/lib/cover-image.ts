/**
 * Responsive candidates for the bundled 1600×900 topic covers.
 *
 * Every public cover is one of `/covers/<slug>-<n>.jpg` (submission uploads
 * only allow that shape). The 320/800 WebP variants are generated alongside
 * the originals by `scripts/make-cover-variants.sh`; anything else falls back
 * to the original URL, so uploaded/related images do not get a broken srcset.
 */
const BUNDLED_COVER = /^(\/covers\/[^/?#]+)\.jpg(?:[?#].*)?$/

export function coverImageSrcSet(src: string | null | undefined): string | undefined {
  if (!src) return undefined
  const match = BUNDLED_COVER.exec(src)
  if (!match) return undefined
  return `${match[1]}-320.webp 320w, ${match[1]}-800.webp 800w, ${src} 1600w`
}
