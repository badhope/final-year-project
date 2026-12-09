"""Toolbox module — 官方工具与资源库（只读展示，运营维护条目）。"""

from __future__ import annotations

from app.core.modules import ModuleManifest, registry
from app.domain.toolbox import models  # noqa: F401
from app.interfaces.http.toolbox.routes import router

registry.register(
    ModuleManifest(
        name="toolbox",
        version="1.0.0",
        description="Curated toolbox: sites, tools, datasets and courses worth recommending.",
        dependencies=frozenset(),
        router=router,
    )
)
