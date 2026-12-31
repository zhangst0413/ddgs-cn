"""ddgs-cn 命令行接口。"""

from __future__ import annotations

import csv
import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import click
from ddgs import __version__ as ddgs_version

from .ddgs import DDGS, DEFAULT_REGION

logger = logging.getLogger(__name__)


def _expand_proxy(proxy: str | None) -> str | None:
    return "socks5h://127.0.0.1:9150" if proxy == "tb" else proxy


def _sanitize_query(query: str) -> str:
    return (
        (query or "")
        .replace("filetype", "")
        .replace(":", "")
        .replace('"', "'")
        .replace("site", "")
        .replace(" ", "_")
        .replace("/", "_")
        .replace("\\", "_")
    )


def _save_json(jsonfile: str | Path, data: list[dict[str, str]]) -> None:
    with Path(jsonfile).open("w", encoding="utf-8") as file:
        file.write(json.dumps(data, ensure_ascii=False, indent=2))


def _save_csv(csvfile: str | Path, data: list[dict[str, str]]) -> None:
    with Path(csvfile).open("w", newline="", encoding="utf-8") as file:
        if data:
            writer = csv.DictWriter(
                file, fieldnames=data[0].keys(), quoting=csv.QUOTE_MINIMAL
            )
            writer.writeheader()
            writer.writerows(data)


def _save_data(
    query: str, data: list[dict[str, str]], function_name: str, filename: str
) -> None:
    if filename.endswith(".csv"):
        _save_csv(filename, data)
    elif filename.endswith(".json"):
        _save_json(filename, data)
    else:
        filename = f"{filename or f'{function_name}_{_sanitize_query(query)}_{datetime.now(tz=UTC):%Y%m%d_%H%M%S}'}"
        _save_json(f"{filename}.json", data)


def _print_data(data: list[dict[str, str]], *, no_color: bool = False) -> None:
    if not data:
        click.echo("未找到结果。")
        return
    for i, item in enumerate(data, start=1):
        click.echo(f"{i}.")
        for key, value in item.items():
            if value:
                click.echo(f"{key:<12}{value}")
        click.echo("")


@click.group(chain=True)
def cli() -> None:
    """DDGS 国内版命令行工具。"""


@cli.command()
def version() -> None:
    """打印 ddgs 与 ddgs-cn 的版本号。"""
    click.echo(f"ddgs-cn 0.1.1 (ddgs {ddgs_version})")


_region_help = "地区代码，例如 cn-zh（默认）、us-en"


def _add_common_options(func: Any) -> Any:
    options = [
        click.option("-q", "--query", help="搜索关键词"),
        click.option("-k", "--keywords", help="（已废弃）搜索关键词"),
        click.option("-r", "--region", default=DEFAULT_REGION, help=_region_help),
        click.option(
            "-s",
            "--safesearch",
            default="moderate",
            type=click.Choice(["on", "moderate", "off"]),
        ),
        click.option(
            "-t",
            "--timelimit",
            type=click.Choice(["d", "w", "m", "y"]),
            help="时间范围：天、周、月、年",
        ),
        click.option("-m", "--max_results", default=10, type=int, help="最大结果数量"),
        click.option("-p", "--page", default=1, type=int, help="结果页码"),
        click.option(
            "-b",
            "--backend",
            default=["auto"],
            multiple=True,
            help="搜索后端，例如 auto、bing",
        ),
        click.option("-o", "--output", help="输出为 json 或 csv 文件"),
        click.option("-pr", "--proxy", help="代理地址"),
        click.option("-v", "--verify", default=True, help="是否校验 SSL 证书"),
        click.option("-nc", "--no-color", is_flag=True, default=False),
    ]
    for option in reversed(options):
        func = option(func)
    return func


@cli.command()
@_add_common_options
def text(
    query: str | None,
    keywords: str | None,
    region: str,
    safesearch: str,
    timelimit: str | None,
    max_results: int,
    page: int,
    backend: tuple[str, ...],
    output: str | None,
    proxy: str | None,
    *,
    verify: bool,
    no_color: bool,
) -> None:
    """文本搜索。"""
    q = keywords or query
    if not q:
        raise click.UsageError("查询关键词不能为空。")
    data = DDGS(proxy=_expand_proxy(proxy), verify=verify).text(
        query=q,
        region=region,
        safesearch=safesearch,
        timelimit=timelimit,
        max_results=max_results,
        page=page,
        backend=",".join(backend),
    )
    if output:
        _save_data(q, data, "text", filename=output)
    else:
        _print_data(data, no_color=no_color)


@cli.command()
@_add_common_options
def images(
    query: str | None,
    keywords: str | None,
    region: str,
    safesearch: str,
    timelimit: str | None,
    max_results: int,
    page: int,
    backend: tuple[str, ...],
    output: str | None,
    proxy: str | None,
    *,
    verify: bool,
    no_color: bool,
) -> None:
    """图片搜索。"""
    q = keywords or query
    if not q:
        raise click.UsageError("查询关键词不能为空。")
    data = DDGS(proxy=_expand_proxy(proxy), verify=verify).images(
        query=q,
        region=region,
        safesearch=safesearch,
        timelimit=timelimit,
        max_results=max_results,
        page=page,
        backend=",".join(backend),
    )
    if output:
        _save_data(q, data, "images", filename=output)
    else:
        _print_data(data, no_color=no_color)


@cli.command()
@_add_common_options
def news(
    query: str | None,
    keywords: str | None,
    region: str,
    safesearch: str,
    timelimit: str | None,
    max_results: int,
    page: int,
    backend: tuple[str, ...],
    output: str | None,
    proxy: str | None,
    *,
    verify: bool,
    no_color: bool,
) -> None:
    """新闻搜索。"""
    q = keywords or query
    if not q:
        raise click.UsageError("查询关键词不能为空。")
    data = DDGS(proxy=_expand_proxy(proxy), verify=verify).news(
        query=q,
        region=region,
        safesearch=safesearch,
        timelimit=timelimit,
        max_results=max_results,
        page=page,
        backend=",".join(backend),
    )
    if output:
        _save_data(q, data, "news", filename=output)
    else:
        _print_data(data, no_color=no_color)


@cli.command()
@_add_common_options
def videos(
    query: str | None,
    keywords: str | None,
    region: str,
    safesearch: str,
    timelimit: str | None,
    max_results: int,
    page: int,
    backend: tuple[str, ...],
    output: str | None,
    proxy: str | None,
    *,
    verify: bool,
    no_color: bool,
) -> None:
    """视频搜索。"""
    q = keywords or query
    if not q:
        raise click.UsageError("查询关键词不能为空。")
    data = DDGS(proxy=_expand_proxy(proxy), verify=verify).videos(
        query=q,
        region=region,
        safesearch=safesearch,
        timelimit=timelimit,
        max_results=max_results,
        page=page,
        backend=",".join(backend),
    )
    if output:
        _save_data(q, data, "videos", filename=output)
    else:
        _print_data(data, no_color=no_color)


@cli.command()
@click.option("-q", "--query", help="搜索关键词")
@click.option("-k", "--keywords", help="（已废弃）搜索关键词")
@click.option("-m", "--max_results", default=10, type=int, help="最大结果数量")
@click.option("-p", "--page", default=1, type=int, help="结果页码")
@click.option("-b", "--backend", default=["auto"], multiple=True, help="搜索后端")
@click.option("-o", "--output", help="输出为 json 或 csv 文件")
@click.option("-pr", "--proxy", help="代理地址")
@click.option("-v", "--verify", default=True)
@click.option("-nc", "--no-color", is_flag=True, default=False)
def books(
    query: str | None,
    keywords: str | None,
    max_results: int,
    page: int,
    backend: tuple[str, ...],
    output: str | None,
    proxy: str | None,
    *,
    verify: bool,
    no_color: bool,
) -> None:
    """图书搜索。"""
    q = keywords or query
    if not q:
        raise click.UsageError("查询关键词不能为空。")
    data = DDGS(proxy=_expand_proxy(proxy), verify=verify).books(
        query=q,
        max_results=max_results,
        page=page,
        backend=",".join(backend),
    )
    if output:
        _save_data(q, data, "books", filename=output)
    else:
        _print_data(data, no_color=no_color)


@cli.command()
@click.option("-u", "--url", required=True, help="需要提取内容的网址")
@click.option(
    "-f",
    "--format",
    "fmt",
    default="text_markdown",
    type=click.Choice(["text_markdown", "text_plain", "text_rich", "text", "content"]),
    help="输出格式",
)
@click.option("-o", "--output", help="输出为 json 文件")
@click.option("-pr", "--proxy", help="代理地址")
@click.option("-v", "--verify", default=True, help="是否校验 SSL 证书")
def extract(
    url: str, fmt: str, output: str | None, proxy: str | None, *, verify: bool
) -> None:
    """抓取网址并提取主要内容。"""
    data = DDGS(proxy=_expand_proxy(proxy), verify=verify).extract(url=url, fmt=fmt)
    if output:
        str_data = {
            k: v.decode() if isinstance(v, bytes) else v for k, v in data.items()
        }
        _save_json(output if output.endswith(".json") else f"{output}.json", [str_data])
    else:
        click.echo(f"URL: {url}\n")
        content = data["content"]
        click.echo(content.decode() if isinstance(content, bytes) else content)


def main() -> None:
    """``ddgs-cn`` 命令行入口。"""
    logging.basicConfig(level=logging.WARNING)
    cli(prog_name="ddgs-cn")
