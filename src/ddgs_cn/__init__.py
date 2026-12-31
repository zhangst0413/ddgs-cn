"""ddgs-cn：ddgs 搜索库的国内适配版。"""

from __future__ import annotations

from .cli import cli, main
from .ddgs import DDGS, DEFAULT_REGION

__version__ = "0.1.0"
__all__ = ("DDGS", "DEFAULT_REGION", "__version__", "cli", "main")


def _patch_upstream_ddgs() -> None:
    """让上游 ``ddgs`` 也能使用适配后的国内版必应引擎。

    尽力而为：先导入 ``ddgs_cn`` 再导入 ``ddgs`` 时，上游引擎注册表中会包含
    已启用的国内版必应引擎。
    """
    try:
        import ddgs.engines as upstream_engines
        from ddgs import ddgs as upstream_ddgs_mod  # type: ignore[attr-defined]

        from .engines import ENGINES as cn_engines
    except Exception:  # noqa: BLE001
        return

    for category, engines in cn_engines.items():
        upstream_engines.ENGINES.setdefault(category, {}).update(engines)
        registry = getattr(upstream_ddgs_mod, "ENGINES", None)
        if isinstance(registry, dict):
            registry.setdefault(category, {}).update(engines)


_patch_upstream_ddgs()
