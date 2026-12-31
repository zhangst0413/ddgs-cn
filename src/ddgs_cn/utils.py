"""国内搜索引擎共用的辅助函数。"""

from __future__ import annotations

import re

# 常见语言和国家代码，用于同时兼容 ddgs 的“国家-语言”格式（cn-zh）
# 以及更常见的“语言-国家”格式（zh-CN）。
_LANGS = {
    "zh",
    "en",
    "ja",
    "ko",
    "fr",
    "de",
    "es",
    "pt",
    "ru",
    "it",
    "nl",
    "ar",
    "hi",
    "th",
    "vi",
    "id",
    "ms",
    "tr",
    "pl",
    "sv",
    "da",
    "fi",
    "no",
    "cs",
}
_COUNTRIES = {
    "cn",
    "us",
    "uk",
    "gb",
    "jp",
    "kr",
    "fr",
    "de",
    "es",
    "pt",
    "ru",
    "it",
    "nl",
    "ca",
    "au",
    "nz",
    "in",
    "sg",
    "my",
    "th",
    "vn",
    "id",
    "hk",
    "tw",
    "mo",
    "br",
    "mx",
    "ar",
    "tr",
    "pl",
    "se",
    "dk",
    "fi",
    "no",
    "ch",
    "at",
    "be",
    "ie",
    "il",
    "sa",
    "ae",
    "za",
    "eg",
}

_CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
_TERM_RE = re.compile(r"[a-zA-Z0-9_]+|[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]+")


def parse_region(region: str | None) -> tuple[str, str]:
    """将地区字符串规范化为 ``(国家, 语言)``。

    ``ddgs`` 使用 ``国家-语言`` 格式（如 ``cn-zh`` / ``us-en``），但很多用户会传入
    ``zh-CN``。两种格式都支持；缺失部分默认按中国大陆/中文处理。
    """
    value = (region or "cn-zh").strip().lower().replace("_", "-")
    parts = [part for part in value.split("-") if part]
    if not parts:
        return "cn", "zh"

    if len(parts) == 1:
        part = parts[0]
        if part in _LANGS:
            return ("cn", part) if part == "zh" else ("us", part)
        return part, "zh"

    first, second = parts[0], parts[1]

    # zh-CN / zh-Hans-CN 这类“语言在前”的格式
    if first in _LANGS and (second in _COUNTRIES or second in {"hans", "hant"}):
        # zh-hans / zh-cn：如果第二部分是文字脚本，则默认地区为中国。
        country = second if second in _COUNTRIES else "cn"
        return country, first

    # cn-zh / us-en 这类 ddgs 约定的“国家在前”格式
    if first in _COUNTRIES:
        return first, second if second in _LANGS else "zh"

    # 未知组合：保留 ddgs 的“国家-语言”解释，但只要任一侧看起来像中文，
    # 就优先按中文处理。
    if first == "zh":
        return "cn", "zh"
    return first, second


def is_chinese_region(region: str | None) -> bool:
    """当地区指向中国大陆时返回 True。"""
    country, lang = parse_region(region)
    return country in {"cn", "zh"} or lang == "zh"


def has_cjk(text: str) -> bool:
    """当 *text* 包含中日韩统一表意文字时返回 True。"""
    return bool(_CJK_RE.search(text or ""))


def query_terms(query: str) -> list[str]:
    """从查询中提取可比较的词项（中文二元组 + 拉丁词组）。"""
    terms: list[str] = []
    for match in _TERM_RE.finditer(query or ""):
        token = match.group(0).lower()
        if _CJK_RE.match(token):
            if len(token) == 1:
                terms.append(token)
            else:
                # 在没有分词器的情况下，二元组对中文查询效果较好。
                terms.extend(token[i : i + 2] for i in range(len(token) - 1))
        elif len(token) >= 2:
            terms.append(token)
    # 保持顺序并去重
    return list(dict.fromkeys(terms))
