import remarkMath from 'remark-math'
import remarkParse from 'remark-parse'
import { unified } from 'unified'

const parser = unified().use(remarkParse).use(remarkMath)
type AbstractNode = ReturnType<typeof parser.parse>['children'][number]
const CJK = /[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Hangul}]/u
const operandEnd = /[\p{L}\p{M}\p{N}_)\]]$/u
const operandStart = /^[+\-−]?([\p{L}\p{M}\p{N}_([])/u
const adjacentLeft = /[\p{L}\p{M}\p{N}_)\]）】]$/u
const adjacentRight = /^[\p{L}\p{M}\p{N}_([（【+\-−]/u

// Adjacent identifiers can use ** as exponentiation. Chinese text also uses
// unspaced emphasis, so keep an ambiguous pair when it encloses arithmetic.
function exponentAt(text: string, offset: number): boolean {
  const before = operandEnd.exec(text.slice(0, offset))
  const after = operandStart.exec(text.slice(offset + 2))
  return Boolean(before && after && !CJK.test(before[0]) && !CJK.test(after[1]))
}

function canUnwrap(text: string, start: number, end: number): boolean {
  if (exponentAt(text, start) || exponentAt(text, end - 2)) return false
  return !(adjacentLeft.test(text.slice(0, start))
    && adjacentRight.test(text.slice(end))
    && /[+=×÷^<>%*/−-]/u.test(text.slice(start + 2, end - 2)))
}

// Use source positions, rather than serializing Markdown. Every other character
// belongs to the author, including delimiters and line breaks in code or math.
export function abstractParts(source: string): { text: string; literal: boolean }[] {
  // Four spaces or a tab can introduce a code block without any delimiters.
  if (!/\*\*|[`$~\t]| {4}/u.test(source)) return [{ text: source, literal: false }]
  let cursor = 0
  let prose = ''
  const parts: { text: string; literal: boolean }[] = []

  function omit(start: number, end: number) {
    prose += source.slice(cursor, start)
    cursor = end
  }

  function visit(node: AbstractNode) {
    let start = node.position?.start.offset
    let end = node.position?.end.offset
    if (start === undefined || end === undefined) return
    const block = node.type === 'code' || node.type === 'math'
    if (block || node.type === 'inlineCode' || node.type === 'inlineMath') {
      if (block) {
        // Keep the fence on its own line when the surrounding prose is reflowed.
        while (start > cursor && source[start - 1] === '\n') start--
        while (end < source.length && source[end] === '\n') end++
        start = Math.max(cursor, start)
      }
      prose += source.slice(cursor, start)
      if (prose) parts.push({ text: prose, literal: false })
      parts.push({ text: source.slice(start, end), literal: true })
      prose = ''
      cursor = end
      return
    }
    const bold = node.type === 'strong' && source.startsWith('**', start) && canUnwrap(source, start, end)
    if (bold) omit(start, start + 2)
    if ('children' in node) node.children.forEach(visit)
    if (bold) omit(end - 2, end)

    // CommonMark leaves **作者：**姓名 as text because of the CJK punctuation.
    if (node.type === 'text') {
      const raw = source.slice(start, end)
      for (const match of raw.matchAll(/(?<![\\*])\*\*(?![\s*])([^*\n]+?)(?<![\\\s*])\*\*(?!\*)/gu)) {
        if (!CJK.test(match[1]) || !/\p{P}/u.test(match[1])) continue
        const open = start + match.index
        const close = open + match[0].length
        if (canUnwrap(source, open, close)) {
          omit(open, open + 2)
          omit(close - 2, close)
        }
      }
    }
  }
  parser.parse(source).children.forEach(visit)
  prose += source.slice(cursor)
  if (prose) parts.push({ text: prose, literal: false })
  return parts
}

export function withoutBoldMarks(text: string): string {
  return abstractParts(text).map((part) => part.text).join('')
}

const STRUCTURED_ABSTRACT_LABEL = '(?:背景|目的|方法学补充|方法|主要拓展|结果|结论|本文的自我限制|局限)'

// Join hard-wrapped lines in prose and keep each structured abstract label in its own paragraph.
function reflowProse(text: string): string {
  return text
    .replace(new RegExp(`\\n(?=${STRUCTURED_ABSTRACT_LABEL}[。：])`, 'g'), '\u0000')
    .replace(/\n{2,}/g, '\u0000')
    .replace(/(?<=[\u4e00-\u9fff])\n(?=[\u4e00-\u9fff])/g, '')
    .replace(/\n/g, ' ')
    .replace(new RegExp(`(?<=[。；])\\s*${STRUCTURED_ABSTRACT_LABEL}[。：]`, 'g'), (m) => `\n\n${m.trim()}`)
    // eslint-disable-next-line no-control-regex
    .replace(/\u0000/g, '\n\n')
}

export function normalizeAbstract(text: string): string {
  return abstractParts(text.replace(/\r/g, '')).map((part) => part.literal ? part.text : reflowProse(part.text)).join('')
}
