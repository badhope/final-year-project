import { describe, expect, it } from 'vitest'
import { normalizeAbstract, withoutBoldMarks } from '@/lib/abstract'
import { authorSentence } from '@/lib/evidence'

describe('bold marks in a summary', () => {
  it.each([
    ['**问题**：彩礼为何变成价格？', '问题：彩礼为何变成价格？'],
    ['这是**两处**不同的**重点**。', '这是两处不同的重点。'],
    ['用AI**工具**写作，GPT**模型**很快。', '用AI工具写作，GPT模型很快。'],
    ['A **bold claim** here.', 'A bold claim here.'],
    ['**核心是 `x**2`**，其余从略。', '核心是 `x**2`，其余从略。'],
    ['x**2 + y**2，**重点**在后。', 'x**2 + y**2，重点在后。'],
    ['收入**指数 + 成本**指数，**重点**在后。', '收入**指数 + 成本**指数，重点在后。'],
    ['**方法 A + B**：先后进行。', '方法 A + B：先后进行。'],
  ])('%s', (source, shown) => {
    expect(withoutBoldMarks(source)).toBe(shown)
  })

  it.each([
    '计算 α**β + γ**δ。',
    '计算 `α**β + γ**δ`。',
    '距离是 x**2 + y**2。',
    '用 ``x**2 + y**2`` 求距离。',
    '把 x**2 和 y**2 相加。',
    '把 (a+b)**n 与 (c+d)**m 相比。',
    '衰减为 r**-2 和 s**-3。',
    'x₁**2 + x₂**2',
    '收入**指数 + 成本**指数。',
    '（收入）**指数 = （成本）**指数',
    '星号 ** 单独出现 ** 时不动。',
    '转义的 \\**不是加粗\\**。',
    '只有一处 **没有收尾。',
  ])('leaves this exactly as typed: %s', (source) => {
    expect(withoutBoldMarks(source)).toBe(source)
  })

  it('is the same rule in a result row and on the paper page', () => {
    for (const source of ['计算 α**β + γ**δ。', '用 `x**2 + y**2` 求距离。']) {
      expect(authorSentence(source)).toBe(source)
      expect(normalizeAbstract(source)).toBe(source)
    }
    expect(normalizeAbstract('**问题**：甲。  **方法**：乙。')).not.toContain('*')
  })

  it.each([
    '计算 收入**甲-成本**乙。',
    '计算 收入**甲/成本**乙。',
    '计算 收入**甲*成本**乙。',
    '计算 x**-a/y**-b。',
  ])('preserves compact arithmetic in the list and detail views: %s', (source) => {
    expect(authorSentence(source)).toBe(source)
    expect(normalizeAbstract(source)).toBe(source)
  })

  it('keeps an unmatched opening marker in its own paragraph', () => {
    const source = '第一段**未闭。\n\n第二段**突出**。'
    expect(withoutBoldMarks(source)).toBe('第一段**未闭。\n\n第二段突出。')
  })

  it('retains CJK punctuation in bold labels and leaves explicit math intact', () => {
    expect(withoutBoldMarks('**作者：**姓名。')).toBe('作者：姓名。')
    expect(normalizeAbstract('令 $质量**甲-成本**乙$ 为定义。')).toBe('令 $质量**甲-成本**乙$ 为定义。')
  })

  it('quotes complete sentences containing code or math punctuation', () => {
    const first = '检查 `x != y` 与 $P(X!)$。'
    const second = '示例 `测试。结果：原文` 保持原样。'
    expect(authorSentence('**摘要**：' + first + second)).toBe(first)
    expect(authorSentence(first + second, '原文')).toBe(second)
  })

  it.each(['    ', '\t'])('keeps indented code intact even without markup', (indent) => {
    const code = [indent + 'print("first!")', indent + 'print("second?")'].join('\n')
    const source = '示例。\n\n' + code + '\n\n示例结束。'
    expect(normalizeAbstract(source)).toBe(source)
    expect(authorSentence(code, 'second')).toBe(code.trim())
  })

  it('preserves literal code while formatting the surrounding abstract', () => {
    const code = '~~~txt\n**literal**\n~~~'
    expect(normalizeAbstract('**方法**：如下。\n' + code + '\n**结论**：成功。'))
      .toBe('方法：如下。\n' + code + '\n结论：成功。')
    expect(normalizeAbstract('记录 `示例。结果：原文`。')).toBe('记录 `示例。结果：原文`。')
    expect(withoutBoldMarks('**核心是 ``a ` b**c``**。')).toBe('核心是 ``a ` b**c``。')
  })
})
