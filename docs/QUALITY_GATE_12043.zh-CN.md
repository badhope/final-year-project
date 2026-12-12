# 1.20.43 收口质量门槛

> 归档：这是历史审计/质量记录，不是当前基线。当前版本与生产状态见 [`PROJECT_BASELINE.zh-CN.md`](PROJECT_BASELINE.zh-CN.md)。


这一版不再往后留“下次再说”的残留。验收只看下面这些硬指标；任何一项不达标就回退重做，不以“大部分通过”放行。

| # | 指标 | 门槛 | 验证方式 |
|---|---|---|---|
| 1 | 阻断缺陷 | P0/P1 = 0 | 全量回归 + 生产冒烟；发现即修 |
| 2 | 后端测试 | 失败 0，跳过 ≤ 3 | `apps/backend` 全量 `pytest -q` |
| 3 | 后端静态检查 | `apps/backend/.venv/bin/ruff check apps/backend scripts` 错误 0 | 仓库根执行，固定项目 venv 的 ruff 0.15.21 |
| 4 | 前端类型/规范/构建 | `tsc -b`、`eslint --max-warnings=0`、`vite build` 均退出 0 | `apps/frontend` |
| 5 | 前端全量测试 | 失败 0；4 worker 下 ≤ 600 秒 | `npx vitest run` |
| 6 | 生产路由 | `/`、`/catalog`、`/explore`、`/tags`、`/workbench`、`/submissions`、`/review`、`/login` 均 200；乱路径 404 | `curl` + 浏览器 |
| 7 | 移动端 | 390px 与 360px 均无横向溢出；360px 品牌名完整，不出现 `Rub...`；关键操作可点 | 浏览器截图/量宽 |
| 8 | 作者数据 | `claimed=true` 且缺 `username` 或 `email` 的作者位 = 0 | 生产 SQL 复核 |
| 9 | 作者 ORCID | 管理端可新增/修正；非法值 422；公开详情只对已认领位透出 | 后端测试 + 生产抽查 |
| 10 | 加载与预取 | hover 预取 30 秒内不重复请求；列表/内容图默认懒加载 | 代码审查 + 浏览器 Network |
| 11 | 正文归档 | 276 篇已发布 / 13 篇在审 / 15 条重复录用；304 条记录逐条字节数与 SHA256 自校验通过 | `python3 scripts/check_content_archive.py` |

## 收口范围

- 数据：历史 `authors_meta` 认领位身份回填；脚本 dry-run、小样本、批量、复验四步。
- 文档：`AuthorDetail` 隐私口径与实现一致；本文件与 CHANGELOG 同步。
- 脚本：`scripts` 全量 ruff 清零；回填脚本可审计、可回滚、默认 dry-run。
- 入口：`/submissions` 统一叫“我的稿件 / 稿件台”；`/me?tab=creator` 叫“创作数据”；工作台保留跨入口。
- 操作：资源编辑弹窗统一作者编辑器，支持 ORCID、单位、排序、第一/通讯作者；列表行只负责导航，操作集中详情页，避免双重语义。
- 性能：预取缓存、图片懒加载、测试环境复用。
- 测试：vitest 固定 4 worker + `vmThreads`，保留文件隔离；全量必须跑完。
- 归档：`content/articles` 与生产公开面同步（276 篇已发布、13 篇在审、15 条重复录用记录）；`manifest.json` 的字节数与 SHA256 必须逐条自校验通过。

## 本地基线（2026-12-01）

- 后端全量：`1081 passed, 3 skipped`，耗时 10 分 25 秒。
- 前端全量：63 个测试文件、302 项用例全部通过，耗时 2 分 30 秒（`vmThreads`，4 worker）。
- `apps/backend/.venv/bin/ruff check apps/backend scripts`：0 错误；`eslint --max-warnings=0`：0 错误。
- `npm run build`：通过；主包 gzip 约 100 kB，构建仅保留 chunk 体积提示，无失败。
- 生产作者身份：47 个认领位，缺 `username/email` 的为 0。

## 回退条件

- 任一硬指标失败；
- 生产关键路由 5xx 或登录跳转异常；
- 回填后列表、详情、下载三条链路任一异常；
- 出现新的 P1 交互问题（例如折叠面板链接同时触发展开与跳转）。

回退使用部署时保留的 `app-prev-12043-*` / `static-prev-12043-*`，重启 `rubbish-app.service` 后复验 `/healthz`。
