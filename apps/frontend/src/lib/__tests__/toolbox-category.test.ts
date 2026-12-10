import { describe, expect, it } from 'vitest'

import {
  TOOLBOX_OFFICIAL_SLUG,
  toolboxCategoryLabel,
  toolboxItemLabel,
} from '../toolbox-category'

describe('toolboxItemLabel', () => {
  it('官网客户端单独叫「官方客户端」，不跟着分类叫写作工具', () => {
    expect(toolboxItemLabel(TOOLBOX_OFFICIAL_SLUG, 'tool')).toBe('官方客户端')
    expect(toolboxItemLabel(TOOLBOX_OFFICIAL_SLUG, 'tool', true)).toBe('Official app')
  })

  it('普通条目仍按分类走', () => {
    expect(toolboxItemLabel('zotero', 'tool')).toBe(toolboxCategoryLabel('tool'))
    expect(toolboxItemLabel('zotero', 'tool', true)).toBe('Writing tools')
  })
})
