"""国内搜索引擎注册表。"""

from __future__ import annotations

from typing import Any

from ddgs.base import BaseSearchEngine

from .bing import Bing, BingImages, BingNews

# ENGINES[分类][名称] = 引擎类
ENGINES: dict[str, dict[str, type[BaseSearchEngine[Any]]]] = {
    "text": {"bing": Bing},
    "images": {"bing": BingImages},
    "news": {"bing": BingNews},
    "videos": {},
    "books": {},
}

__all__ = ["ENGINES", "Bing", "BingImages", "BingNews"]
