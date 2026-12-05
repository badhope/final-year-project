"""启动导入预算：重依赖只能在函数内导入，不能挂在模块顶层。

pymupdf（1.8s）、python-docx+lxml（0.5s）、bibtexparser+rispy（0.4s）三个包
加起来约 2.7s。它们都只在「真要用」的路径上才需要（PDF 转 Markdown、出
DOCX 预览、导入文献），挂在模块顶层等于让每次重启、每次发布都白付一遍。

这条测试用 AST 检查源码，而不是跑子进程 import：快、稳定，也不会被
测试自身的 import 顺序影响。
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
APP_ROOT = BACKEND_ROOT / "app"

# 文件 → 不允许出现在顶层的模块（函数内导入不受限制）
BANNED_TOP_LEVEL = {
    "domain/submission/manuscript.py": {"pymupdf", "pymupdf4llm"},
    "domain/catalog/preview_render.py": {"app.domain.submission.docx_template"},
    "domain/ingest/parsers.py": {"bibtexparser", "rispy"},
}


def _top_level_imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out: set[str] = set()
    for node in tree.body:  # 只看模块体，函数体不进来
        if isinstance(node, ast.Import):
            out.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            out.add(node.module)
    return out


@pytest.mark.parametrize(("rel_path", "banned"), sorted(BANNED_TOP_LEVEL.items()))
def test_heavy_imports_stay_lazy(rel_path: str, banned: set[str]) -> None:
    path = APP_ROOT / rel_path
    assert path.is_file(), f"missing file {path}"
    found = _top_level_imports(path)
    hits = {name for name in banned if any(m == name or m.startswith(name + ".") for m in found)}
    assert not hits, f"{rel_path} 又在模块顶层导入了 {sorted(hits)}，启动成本会回来"
