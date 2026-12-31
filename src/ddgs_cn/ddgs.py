"""国内版 DDGS 类实现。"""

from __future__ import annotations

import logging
from random import random
from time import sleep
from typing import Any

from ddgs.ddgs import DDGS as _BaseDDGS
from ddgs.exceptions import DDGSException
from ddgs.http_client import HttpClient

from .engines import ENGINES

logger = logging.getLogger(__name__)

DEFAULT_REGION = "cn-zh"


class DDGS(_BaseDDGS):
    """使用国内默认配置的 DDGS（必应中国、地区默认 cn-zh）。

    公共 API 与 :class:`ddgs.DDGS` 保持兼容。
    """

    def extract(self, url: str, fmt: str = "text_markdown") -> dict[str, str | bytes]:
        """抓取网页并提取正文（支持重试与降级回退）。"""
        client = HttpClient(
            proxy=self._proxy, timeout=self._timeout, verify=self._verify
        )
        resp = None
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                candidate = client.get(url)
                resp = candidate
                if candidate.status_code == 200 and candidate.content:
                    break
            except Exception as exc:  # noqa: BLE001
                last_error = exc
            if attempt < 2:
                sleep(0.25 * (attempt + 1))
        if resp is None:
            if last_error is not None:
                raise last_error
            msg = f"Failed to fetch {url}"
            raise DDGSException(msg)
        if resp.status_code != 200:
            msg = f"Failed to fetch {url}: HTTP {resp.status_code}"
            raise DDGSException(msg)

        if fmt == "text_plain":
            content = resp.text_plain
        elif fmt == "text_rich":
            content = resp.text_rich
        elif fmt == "text":
            content = resp.text
        elif fmt == "content":
            content = resp.content
        else:
            content = resp.text_markdown
        # primp 偶尔会返回空的 Markdown 提取结果；此时回退到纯文本（或原始文本），
        # 避免静默返回空内容。
        if not content and fmt not in {"text", "content"}:
            if resp.text_plain:
                content = resp.text_plain
            elif resp.text:
                content = resp.text
        return {"url": url, "content": content}

    def _get_engines(self, category: str, backend: str) -> list[Any]:
        if isinstance(backend, list):  # 已废弃的列表写法
            backend = ",".join(backend)
        backend_list = [x.strip() for x in (backend or "auto").split(",")]
        available = ENGINES.get(category, {})
        engine_keys = list(available.keys())

        if "auto" in backend_list or "all" in backend_list:
            keys = engine_keys
        else:
            keys = backend_list

        engine_classes = []
        invalid_keys = []
        for key in keys:
            if engine_class := available.get(key):
                engine_classes.append(engine_class)
            else:
                invalid_keys.append(key)

        if invalid_keys:
            logger.warning(
                "%s - 后端不存在或已被禁用。可用后端：%s",
                ", ".join(sorted(invalid_keys)),
                ", ".join(sorted(engine_keys)),
            )

        instances = []
        for engine_class in engine_classes:
            if engine_class in self._engines_cache:
                instances.append(self._engines_cache[engine_class])
            else:
                instance = engine_class(
                    proxy=self._proxy, timeout=self._timeout, verify=self._verify
                )
                self._engines_cache[engine_class] = instance
                instances.append(instance)

        if not instances and backend_list != ["auto"]:
            logger.warning("未设置后端，改用 'auto'")
            return self._get_engines(category, "auto")

        instances.sort(key=lambda engine: (engine.priority, random()), reverse=True)
        return instances

    def _search_sync(
        self,
        category: str,
        query: str,
        keywords: str | None = None,
        *,
        region: str = DEFAULT_REGION,
        safesearch: str = "moderate",
        timelimit: str | None = None,
        max_results: int | None = 10,
        page: int = 1,
        backend: str = "auto",
        **kwargs: str,
    ) -> list[dict[str, Any]]:
        if not region:
            region = DEFAULT_REGION
        return super()._search_sync(
            category,
            query,
            keywords,
            region=region,
            safesearch=safesearch,
            timelimit=timelimit,
            max_results=max_results,
            page=page,
            backend=backend,
            **kwargs,
        )
