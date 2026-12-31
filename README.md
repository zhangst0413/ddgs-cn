# ddgs-cn

`ddgs` 的国内适配版，提供联网搜索与网页抓取能力。

## 特性

- 默认使用中国大陆区域 `cn-zh`，默认启用适配后的必应（`cn.bing.com`）。
- 修复必应中文搜索（如 `大朗荔香公园`）返回不相关结果的问题：
  - 正确设置 `cc=CN`、`setlang=zh-Hans`、`mkt=zh-CN` 和 `ensearch=0`；
  - 同时兼容必应新旧页面结构与跳转链接解码；
  - HTML 结果异常时自动回退到必应 RSS 接口。
- 图片、新闻使用国内必应端点；网页抓取支持重试与内容回退。

## 使用

```python
from ddgs_cn import DDGS

results = DDGS().text("大朗荔香公园", max_results=5)
for item in results:
    print(item["title"], item["href"])

content = DDGS().extract("https://example.com")["content"]
```

命令行：

```bash
ddgs-cn text -q "大朗荔香公园" -m 5
ddgs-cn text -q "大朗荔香公园" -o result.json
ddgs-cn extract -u https://example.com -f text_markdown
```
