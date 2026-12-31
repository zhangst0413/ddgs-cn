# AGENTS.md

## 发布流程

当前仓库通过 GitHub Actions 自动发布到 PyPI，工作流文件为 `.github/workflows/publish-pypi.yml`。

### 发布步骤

1. 确保 `pyproject.toml` 中的版本号与即将推送的 tag 一致，例如版本为 `0.1.0` 时使用 `v0.1.0`。
2. 提交并推送代码：
   ```bash
   git add .
   git commit -m "release: v0.1.0"
   git push
   ```
3. 创建并推送 tag：
   ```bash
   git tag v0.1.0
   git push origin v0.1.0
   ```
4. 推送 tag 后，GitHub Actions 会自动执行 `ruff`/`ty` 检查、构建分发包并发布到 PyPI。

### 前置配置

- 在 PyPI 项目设置中配置 Trusted Publisher（GitHub Actions）。
- 在 GitHub 仓库中创建名为 `pypi` 的 Environment。
- 工作流文件需要 `id-token: write` 权限，该权限已在工作流中配置。

### 手动发布（备用）

如需本地构建并发布：

```bash
uv build
uv publish
```

本地发布需要在环境中配置 PyPI Token（如 `UV_PUBLISH_TOKEN`）。
