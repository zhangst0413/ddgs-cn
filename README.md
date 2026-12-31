# ddgs-cn

`ddgs` 的国内适配版，提供联网搜索与网页抓取能力。

## 特性

- 默认使用中国大陆区域 `cn-zh`，默认启用适配后的必应（`cn.bing.com`）。
- 修复必应中文搜索（如 `大朗荔香公园`）返回不相关结果的问题：
  - 正确设置 `cc=CN`、`setlang=zh-Hans`、`mkt=zh-CN` 和 `ensearch=0`；
  - 同时兼容必应新旧页面结构与跳转链接解码；
  - HTML 结果异常时自动回退到必应 RSS 接口。
- 图片、新闻使用国内必应端点；网页抓取支持重试与内容回退。
- 公共 API 与 `ddgs` 保持兼容。

## 安装

需要 Python 3.13 及以上版本。

使用 pip 安装：

```bash
pip install ddgs-cn
```

或者使用 uv：

```bash
uv add ddgs-cn
```

## 使用

### Python API

文本搜索：

```python
from ddgs_cn import DDGS

results = DDGS().text("大朗荔香公园", max_results=5)
for item in results:
    print(item["title"], item["href"], item["body"])
```

图片搜索：

```python
results = DDGS().images("大朗荔香公园", max_results=5)
for item in results:
    print(item["title"], item["image"], item["url"])
```

新闻搜索：

```python
results = DDGS().news("东莞", max_results=5)
for item in results:
    print(item["title"], item["url"])
```

网页抓取：

```python
result = DDGS().extract("https://example.com")
print(result["content"])

# 支持指定输出格式
# text_markdown（默认）、text_plain、text_rich、text、content
result = DDGS().extract("https://example.com", fmt="text_plain")
```

常用参数：

- `region`：地区代码，默认 `cn-zh`，也支持 `zh-CN`、`us-en` 等格式。
- `backend`：搜索引擎，默认 `auto`（国内版默认使用 `bing`）。
- `max_results`：返回结果数量，默认 `10`。
- `page`：结果页码，默认 `1`。
- `timelimit`：时间范围，可选 `d`、`w`、`m`、`y`。
- `safesearch`：安全搜索级别，可选 `on`、`moderate`、`off`。
- `proxy`、`verify`：代理地址和 SSL 证书校验设置。

### 命令行

```bash
# 文本搜索
ddgs-cn text -q "大朗荔香公园" -m 5

# 保存为 JSON
ddgs-cn text -q "大朗荔香公园" -o result.json

# 图片搜索
ddgs-cn images -q "大朗荔香公园" -m 5

# 新闻搜索
ddgs-cn news -q "东莞" -m 5

# 网页抓取
ddgs-cn extract -u https://example.com -f text_markdown

# 查看全部命令
ddgs-cn --help
```
