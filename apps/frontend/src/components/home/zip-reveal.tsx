import { useState, type PointerEventHandler, type ReactNode } from 'react'

/**
 * 拉链式开合。原型是 2012 年 Google 搜 "zipper" 的彩蛋：内容沿齿缝分开。
 * 这里不做拖拽——页面本身要纵向滚动，手势会打架；改成点拉柄切换，
 * 用 clip-path 的中缝收缩模拟"拉开/拉上"，尊重 reduced-motion。
 */
export function ZipReveal({ children, onPointerMove, onPointerLeave }: { children: ReactNode; onPointerMove?: PointerEventHandler<HTMLDivElement>; onPointerLeave?: PointerEventHandler<HTMLDivElement> }) {
  const [open, setOpen] = useState(false)
  return (
    <div className="zip-reveal home-zip" data-open={open}>
      <div className="zip-body" onPointerMove={onPointerMove} onPointerLeave={onPointerLeave}>{children}</div>
      <button
        type="button"
        className="zip-pull"
        aria-expanded={open}
        onClick={() => setOpen((value) => !value)}
      >
        <span className="zip-slider" aria-hidden="true" />
        <span className="sr-only">{open ? '拉上' : '拉开'}</span>
      </button>
    </div>
  )
}
