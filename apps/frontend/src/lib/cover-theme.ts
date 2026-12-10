/**
 * 每张封面的主题色。
 *
 * 色相不是拍脑袋定的：对 60 张封面缩到 64×36，取饱和度 >0.22 的像素做
 * 圆均值，得到各自的主色相（脚本一次性生成，运行时不读图、不碰 canvas）。
 * 页面上只把它当点缀——记录号、标题下的短线、阅读进度、卡片上的学科签——
 * 不铺成背景。封面是照片，页面是纸；同色系但不同材质，才不会互相打架。
 *
 * 落在 330–360 与 0–12 的红（警示色）统一收回 28（赭），避免一篇文章的
 * 主题色看起来像错误提示。
 */
export interface CoverTheme {
  hue: number
  /** 极浅底：标签底、hover 底 */
  soft: string
  /** 主色：卡片标签、纸面上的短线 */
  base: string
  /** 深色：压在浅色纸面上的小字 */
  ink: string
  /** 亮色：压在深绿板面上的记录号与细线 */
  onBoard: string
}

const COVER_HUES: Record<string, [number, number]> = {
  'computer-science-1': [226, 0.17],
  'computer-science-2': [211, 0.2],
  'computer-science-3': [40, 0.19],
  'computer-science-4': [214, 0.12],
  'computer-science-5': [28, 0.14],
  'computer-science-6': [211, 0.15],
  'ecology-1': [85, 0.18],
  'ecology-2': [76, 0.19],
  'ecology-3': [152, 0.29],
  'ecology-4': [68, 0.08],
  'ecology-5': [42, 0.12],
  'ecology-6': [30, 0.15],
  'humanities-1': [137, 0.07],
  'humanities-2': [26, 0.6],
  'humanities-3': [61, 0.27],
  'humanities-4': [26, 0.17],
  'humanities-5': [26, 0.13],
  'humanities-6': [29, 0.11],
  'information-science-1': [300, 0.17],
  'information-science-2': [33, 0.25],
  'information-science-3': [20, 0.31],
  'information-science-4': [31, 0.11],
  'information-science-5': [31, 0.07],
  'information-science-6': [206, 0.2],
  'life-science-1': [264, 0.39],
  'life-science-2': [316, 0.19],
  'life-science-3': [195, 0.18],
  'life-science-4': [204, 0.12],
  'life-science-5': [30, 0.11],
  'life-science-6': [93, 0.13],
  'management-1': [201, 0.1],
  'management-2': [39, 0.16],
  'management-3': [27, 0.3],
  'management-4': [26, 0.11],
  'management-5': [28, 0.1],
  'management-6': [27, 0.1],
  'mathematics-1': [34, 0.13],
  'mathematics-2': [202, 0.6],
  'mathematics-3': [190, 0.16],
  'mathematics-4': [139, 0.08],
  'mathematics-5': [27, 0.13],
  'mathematics-6': [29, 0.21],
  'physics-1': [254, 0.23],
  'physics-2': [210, 0.19],
  'physics-3': [220, 0.05],
  'physics-4': [215, 0.3],
  'physics-5': [230, 0.17],
  'physics-6': [17, 0.17],
  'psychology-1': [24, 0.35],
  'psychology-2': [50, 0.19],
  'psychology-3': [207, 0.18],
  'psychology-4': [28, 0.15],
  'psychology-5': [24, 0.1],
  'psychology-6': [59, 0.07],
  'social-science-1': [29, 0.19],
  'social-science-2': [39, 0.19],
  'social-science-3': [66, 0.21],
  'social-science-4': [210, 0.07],
  'social-science-5': [45, 0.14],
  'social-science-6': [28, 0.09],
}

function mix(hue: number, saturation: number): CoverTheme {
  // 饱和度分档：照片越灰，页面上的色越淡，避免"从灰照片里抠出鲜艳色"。
  const c = saturation < 0.12 ? 0.040 : saturation < 0.20 ? 0.055 : saturation < 0.32 ? 0.070 : 0.085
  return {
    hue,
    soft: `oklch(0.955 ${(c * 0.42).toFixed(3)} ${hue})`,
    base: `oklch(0.575 ${c.toFixed(3)} ${hue})`,
    ink: `oklch(0.355 ${(c * 0.72).toFixed(3)} ${hue})`,
    onBoard: `oklch(0.845 ${(c * 0.85).toFixed(3)} ${hue})`,
  }
}

const FALLBACK: CoverTheme = {
  hue: 163,
  soft: 'oklch(0.955 0.016 163)',
  base: 'oklch(0.575 0.070 163)',
  ink: 'oklch(0.355 0.050 163)',
  onBoard: 'oklch(0.845 0.060 163)',
}

/** 按 `/covers/<slug>-<n>.jpg` 取主题；没封面走站点绿。 */
export function coverTheme(path?: string | null): CoverTheme {
  if (!path) return FALLBACK
  const match = path.match(/covers\/([a-z0-9-]+?)-(\d)\.(?:jpg|jpeg|png|webp)/i)
  if (!match) return FALLBACK
  const row = COVER_HUES[`${match[1].toLowerCase()}-${match[2]}`]
  return row ? mix(row[0], row[1]) : FALLBACK
}

/** 详情页 inline style：把三档色挂到 CSS 变量上。 */
export function coverThemeVars(path?: string | null): Record<string, string> {
  const theme = coverTheme(path)
  return {
    '--theme-soft': theme.soft,
    '--theme-base': theme.base,
    '--theme-ink': theme.ink,
    '--theme-on-board': theme.onBoard,
  }
}

/**
 * 合集页没有封面：用「卷·期」两个字符串算一个稳定的色相。
 * 同一期永远同一色，不随刷新变；落在警示红区间就往前挪 40°。
 */
export function themeFromSeed(seed: string): CoverTheme {
  let hash = 0
  for (const ch of seed) {
    hash = (hash * 31 + (ch.codePointAt(0) ?? 0)) % 360
  }
  const hue = hash >= 330 || hash <= 12 ? (hash + 40) % 360 : hash
  return mix(hue, 0.28)
}

export function collectionTheme(volume: string, issue: string): CoverTheme {
  return themeFromSeed(`${volume}·${issue}`)
}

/** 书单没有封面、也没有期号：用标题本身算色，改名就换色，同名永远同色。 */
export function seriesTheme(title: string): CoverTheme {
  return themeFromSeed(`series·${title}`)
}
