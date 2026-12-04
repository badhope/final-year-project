import { existsSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { TRACK_IMAGES, topicImage } from '../section-images'

const TOPICS = [
  '心理学', '生命科学', '信息科学', '管理学', '人文与文化研究', '数学与统计',
  '社会科学', '物理与宇宙学', '生态与环境科学', '计算机科学', '哲学', '社会学',
  '地球科学', '新闻传播学', '中国语言文学', '临床医学', '交通运输工程', '民族学', '生物学',
]

describe('section images', () => {
  it('maps each writing track to an existing image', () => {
    for (const path of Object.values(TRACK_IMAGES)) {
      expect(existsSync(join(process.cwd(), 'public', path))).toBe(true)
    }
  })

  it('maps all current topics to distinct existing images', () => {
    const paths = TOPICS.map((name) => topicImage(name))
    expect(paths.every(Boolean)).toBe(true)
    expect(new Set(paths).size).toBe(TOPICS.length)
    for (const path of paths) {
      expect(existsSync(join(process.cwd(), 'public', path!))).toBe(true)
    }
  })
})
