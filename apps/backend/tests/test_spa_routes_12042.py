"""1.20.42: SPA 深层链接白名单必须覆盖新工作台。"""

from app.main import _SPA_ROUTE_PREFIXES


def test_workbench_is_a_spa_route() -> None:
    assert "workbench" in _SPA_ROUTE_PREFIXES
