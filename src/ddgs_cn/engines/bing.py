"""适配中国大陆使用的必应搜索引擎。

相比上游 ddgs 的改动：
* 使用 ``cn.bing.com``，并传入正确的 ``cc`` / ``setlang`` / ``mkt`` 参数。
* 为中文查询添加 ``ensearch=0``，避免必应返回无关或个性化结果。
* 同时解析必应新旧两种搜索结果页结构。
* 当 HTML 响应为空或不包含查询相关结果时，回退到必应 RSS 接口。
"""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from collections.abc import Mapping
from time import sleep, time
from typing import Any, ClassVar
from urllib.parse import urlparse

from ddgs.base import BaseSearchEngine
from ddgs.engines.bing import unwrap_bing_url
from ddgs.engines.bing_images import BingImages as _BingImages
from ddgs.engines.bing_news import BingNews as _BingNews
from ddgs.results import ImagesResult, NewsResult, TextResult

from ..utils import has_cjk, parse_region, query_terms

logger = logging.getLogger(__name__)

__all__ = [
    "Bing",
    "BingImages",
    "BingNews",
    "unwrap_bing_url",
]


def _clean(value: str) -> str:
    return " ".join((value or "").split())


def _market_cookie(country: str, lang: str) -> str:
    market = f"{lang}-{country}".lower()
    return market


def _relevance_score(query: str, results: list[TextResult]) -> int:
    terms = query_terms(query)
    if not terms:
        return 0
    score = 0
    for result in results:
        haystack = f"{result.title} {result.body} {result.href}".lower()
        if any(term in haystack for term in terms):
            score += 1
    return score


class _BingRequestMixin:
    """请求重试辅助类：cn.bing.com 偶尔会中断 TLS 握手。"""

    http_client: Any

    def request(self, method: str, url: str, **kwargs: Any) -> str | None:
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                resp = self.http_client.request(method, url, **kwargs)
                if resp.status_code == 200 and resp.text:
                    return resp.text
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                logger.debug("必应请求失败（第 %d 次尝试）：%r", attempt + 1, exc)
            if attempt < 2:
                sleep(0.25 * (attempt + 1))
        if last_error is not None:
            raise last_error
        return None


class Bing(_BingRequestMixin, BaseSearchEngine[TextResult]):
    """必应搜索引擎（国内适配实现）。"""

    disabled = False

    name = "bing"
    category = "text"
    provider = "bing"
    priority = 10

    search_url = "https://cn.bing.com/search"
    search_method = "GET"
    headers_update: ClassVar[Mapping[str, str]] = {
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }

    items_xpath = "//li[contains(@class, 'b_algo')]"
    elements_xpath: ClassVar[Mapping[str, str]] = {
        "title": ".//h2//text()",
        "href": ".//h2/ancestor::a/@href | .//h2/a/@href | .//a[contains(@class, 'tilk')]/@href",
        "body": ".//p//text() | .//div[contains(@class, 'b_snippet')]//text()",
    }

    def build_payload(
        self,
        query: str,
        region: str = "cn-zh",
        safesearch: str = "moderate",
        timelimit: str | None = None,
        page: int = 1,
        **kwargs: str,
    ) -> dict[str, Any]:
        """构造必应搜索请求参数。"""
        country, lang = parse_region(region)
        country = country.lower()
        lang = lang.lower()

        # 中文查询或中国地区必须使用国内市场，并关闭必应的“英文搜索”模式。
        # 缺少 ensearch=0 时，必应对中文查询可能返回完全无关的结果。
        if country == "cn" or has_cjk(query) or lang == "zh":
            country = "cn" if country in {"zh", ""} else country
            cc = "CN" if country == "cn" else country.upper()
            setlang = "zh-Hans" if lang in {"zh", ""} else lang
            payload: dict[str, Any] = {
                "q": query,
                "cc": cc,
                "setlang": setlang,
                "mkt": "zh-CN" if country == "cn" else f"{lang}-{cc}",
                "ensearch": "0",
            }
            market = "zh-cn"
        else:
            cc = country.upper()
            payload = {
                "q": query,
                "cc": cc,
                "setlang": lang,
                "mkt": f"{lang}-{cc}",
                "ensearch": "0",
            }
            market = _market_cookie(country, lang)

        cookies = {
            "_EDGE_CD": f"m={market}&u={market}",
            "_EDGE_S": f"mkt={market}&ui={market}",
        }
        self.http_client.client.set_cookies("https://cn.bing.com", cookies)

        payload["pq"] = query
        # 国内搜索保持稳定的中文界面语言。
        if country == "cn":
            payload["setlang"] = "zh-Hans"

        if timelimit:
            d = int(time() // 86400)
            code = (
                f"ez5_{d - 365}_{d}"
                if timelimit == "y"
                else "ez" + {"d": "1", "w": "2", "m": "3"}[timelimit]
            )
            payload["filters"] = f'ex1:"{code}"'
        if page > 1:
            payload["first"] = f"{(page - 1) * 10}"
            payload["FORM"] = f"PERE{page - 2 if page > 2 else ''}"
        return payload

    def extract_results(self, html_text: str) -> list[TextResult]:
        """兼容必应新旧搜索结果页结构并提取结果。"""
        html_text = self.pre_process_html(html_text)
        tree = self.extract_tree(html_text)
        items = tree.xpath(self.items_xpath)
        results: list[TextResult] = []
        for item in items:
            title_parts = item.xpath(".//h2//text()")
            title = _clean("".join(title_parts))
            if not title:
                continue

            href = ""
            for xpath in (
                ".//h2/ancestor::a/@href",
                ".//h2/a/@href",
                ".//div[contains(@class, 'b_algoheader')]/a/@href",
                ".//a[contains(@class, 'tilk')]/@href",
            ):
                values = item.xpath(xpath)
                if values:
                    href = _clean("".join(values))
                    break
            if not href:
                continue

            body_parts = item.xpath(
                ".//p//text() | .//div[contains(@class, 'b_caption')]//text() | "
                ".//div[contains(@class, 'b_snippet')]//text()",
            )
            body = _clean("".join(body_parts))
            # b_caption 中可能重复包含标题或站点名，这里保持正文简洁。
            results.append(TextResult(title=title, href=href, body=body))
        return results

    def post_extract_results(self, results: list[TextResult]) -> list[TextResult]:
        """后处理搜索结果，并还原必应跳转链接。"""
        post_results: list[TextResult] = []
        seen: set[str] = set()
        for result in results:
            href = result.href
            if not href:
                continue
            if href.startswith(("/ck/a?", "/search?")):
                href = f"https://cn.bing.com{href}"
            if href.startswith(
                ("https://www.bing.com/aclick?", "https://cn.bing.com/aclick?")
            ):
                continue
            if href.startswith(
                ("https://www.bing.com/ck/a?", "https://cn.bing.com/ck/a?")
            ):
                href = unwrap_bing_url(href) or href
            if not href.startswith(("http://", "https://")):
                continue
            if href in seen:
                continue
            seen.add(href)
            result.href = href
            post_results.append(result)
        return post_results

    def _fetch_rss(
        self,
        query: str,
        payload: dict[str, Any],
    ) -> list[TextResult]:
        """从必应 RSS 接口获取搜索结果。"""
        rss_payload = dict(payload)
        rss_payload["format"] = "rss"
        rss_text = self.request(self.search_method, self.search_url, params=rss_payload)
        if not rss_text:
            return []
        try:
            root = ET.fromstring(rss_text.encode("utf-8"))
        except ET.ParseError:
            logger.debug("解析必应 RSS 响应失败")
            return []
        results: list[TextResult] = []
        for item in root.iter("item"):
            title = _clean(item.findtext("title") or "")
            link = _clean(item.findtext("link") or "")
            body = _clean(item.findtext("description") or "")
            if title and link:
                results.append(TextResult(title=title, href=link, body=body))
        return results

    def search(
        self,
        query: str,
        region: str = "cn-zh",
        safesearch: str = "moderate",
        timelimit: str | None = None,
        page: int = 1,
        **kwargs: str,
    ) -> list[TextResult] | None:
        """搜索必应；为保证中文结果可靠，必要时回退到 RSS。"""
        payload = self.build_payload(
            query=query,
            region=region,
            safesearch=safesearch,
            timelimit=timelimit,
            page=page,
            **kwargs,
        )
        html_text = self.request(self.search_method, self.search_url, params=payload)
        results: list[TextResult] = []
        if html_text:
            results = self.post_extract_results(self.extract_results(html_text))

        html_score = _relevance_score(query, results)
        if not results or html_score == 0:
            rss_results = self.post_extract_results(self._fetch_rss(query, payload))
            rss_score = _relevance_score(query, rss_results)
            if rss_results and (not results or rss_score >= html_score):
                results = rss_results
        return results


class BingImages(_BingRequestMixin, _BingImages):
    """使用国内端点的必应图片搜索。"""

    disabled = False
    priority = 10
    search_url = "https://cn.bing.com/images/async"
    headers_update: ClassVar[Mapping[str, str]] = Bing.headers_update

    def build_payload(
        self,
        query: str,
        region: str = "cn-zh",
        safesearch: str = "moderate",
        timelimit: str | None = None,
        page: int = 1,
        **kwargs: str,
    ) -> dict[str, Any]:
        payload = super().build_payload(
            query=query,
            region=region,
            safesearch=safesearch,
            timelimit=timelimit,
            page=page,
            **kwargs,
        )
        country, lang = parse_region(region)
        if country == "cn" or has_cjk(query) or lang == "zh":
            payload.update({"cc": "CN", "setlang": "zh-Hans", "ensearch": "0"})
        else:
            payload.update({"cc": country.upper(), "setlang": lang})
        market = "zh-cn" if payload.get("cc") == "CN" else f"{lang}-{country.lower()}"
        self.http_client.client.set_cookies(
            "https://cn.bing.com",
            {
                "_EDGE_CD": f"m={market}&u={market}",
                "_EDGE_S": f"mkt={market}&ui={market}",
            },
        )
        return payload

    def post_extract_results(self, results: list[ImagesResult]) -> list[ImagesResult]:
        return [r for r in results if r.image and r.url]


class BingNews(_BingRequestMixin, _BingNews):
    """使用国内端点的必应新闻搜索。"""

    disabled = False
    priority = 10
    search_url = "https://cn.bing.com/news/infinitescrollajax"
    headers_update: ClassVar[Mapping[str, str]] = Bing.headers_update

    def build_payload(
        self,
        query: str,
        region: str = "cn-zh",
        safesearch: str = "moderate",
        timelimit: str | None = None,
        page: int = 1,
        **kwargs: str,
    ) -> dict[str, Any]:
        country, lang = parse_region(region)
        if country == "cn" or has_cjk(query) or lang == "zh":
            country = "cn" if country in {"zh", ""} else country
            cc = "CN" if country == "cn" else country.upper()
            setlang = "zh-Hans" if lang in {"zh", ""} else lang
        else:
            cc = country.upper()
            setlang = lang
        payload: dict[str, Any] = {
            "q": query,
            "InfiniteScroll": "1",
            "first": f"{page * 10 + 1}",
            "SFX": f"{page}",
            "cc": cc,
            "setlang": setlang,
            "ensearch": "0" if cc == "CN" or has_cjk(query) else "1",
        }
        if cc == "CN":
            payload["mkt"] = "zh-CN"
            market = "zh-cn"
        else:
            payload["mkt"] = f"{lang}-{cc}"
            market = f"{lang}-{country.lower()}"
        self.http_client.client.set_cookies(
            "https://cn.bing.com",
            {
                "_EDGE_CD": f"m={market}&u={market}",
                "_EDGE_S": f"mkt={market}&ui={market}",
            },
        )
        if timelimit:
            payload["qft"] = {
                "d": 'interval="4"',
                "w": 'interval="7"',
                "m": 'interval="9"',
                "y": 'interval="9"',
            }[timelimit]
        return payload

    def search(
        self,
        query: str,
        region: str = "cn-zh",
        safesearch: str = "moderate",
        timelimit: str | None = None,
        page: int = 1,
        **kwargs: str,
    ) -> list[NewsResult] | None:
        """搜索必应新闻；当新闻接口不可用时回退到网页搜索结果。"""
        try:
            results = super().search(
                query,
                region=region,
                safesearch=safesearch,
                timelimit=timelimit,
                page=page,
                **kwargs,
            )
        except Exception:  # noqa: BLE001
            results = None
        if results:
            return results

        # 必应中国的新闻接口不稳定，常会重定向到首页。
        # 回退到可用的文本搜索，确保调用方仍能拿到结果。
        try:
            bing = Bing()
            bing.http_client = self.http_client
            text_results = bing.search(
                query,
                region=region,
                safesearch=safesearch,
                timelimit=timelimit,
                page=page,
                **kwargs,
            )
        except Exception:  # noqa: BLE001
            return results
        news: list[NewsResult] = []
        for item in text_results or []:
            source = urlparse(item.href).netloc
            news.append(
                NewsResult(
                    title=item.title, body=item.body, url=item.href, source=source
                )
            )
        return news

    def post_extract_results(self, results: list[NewsResult]) -> list[NewsResult]:
        processed = super().post_extract_results(results)
        post: list[NewsResult] = []
        for result in processed:
            if result.title and result.url:
                if result.url.startswith(
                    "http://www.bing.com/"
                ) or result.url.startswith("/"):
                    result.url = result.url.replace(
                        "http://www.bing.com", "https://cn.bing.com", 1
                    )
                post.append(result)
        return post
