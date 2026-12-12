# 全站技术栈审计（2026-12-07）

> 归档：这是历史审计/质量记录，不是当前基线。当前版本与生产状态见 [`PROJECT_BASELINE.zh-CN.md`](PROJECT_BASELINE.zh-CN.md)。


> 范围：运行时、包管理器、前端/后端框架、数据库与搜索、容器基础镜像、GitHub Actions。
> 结论口径：**已经在 1.22.2 落地的写“已升级”；需要迁移窗口的写“本批不动”，并给出原因与下一步。**

## 一、本批已升级（已通过测试）

| 层 | 项目 | 旧 | 新 | 说明 |
|---|---|---|---|---|
| 前端运行时 | Node.js | 22.23.4 / `node:20-alpine` | **26.14.0 LTS / `node:26-alpine`** | Docker 与 `engines.node >=26`、`.nvmrc` 对齐；Node 26 下构建与 382 条测试通过 |
| 前端框架 | React | 19.3.1 | 19.3.1 | 已是最新 |
| 前端构建 | Vite | 8.3.4 | **8.4.1** | 同 major 升级 |
| 前端路由/数据 | TanStack Router / Query | 1.170.45 / 5.104.4 | **1.171.0 / 5.108.6** | 同 major 升级 |
| 前端样式 | Tailwind CSS | 4.3.3 | **4.3.5** | 同 minor |
| 前端测试 | Vitest / Playwright | 5.0.5 / 1.64.1 | **5.1.2 / 1.65.2** | 382 条测试通过 |
| 前端监控 | Sentry React | 11.8.0 | **11.23.0** | 同 major |
| 前端图标 | lucide-react | 1.59.0 | **1.88.0** | 同 major |
| 后端运行时 | Python | 3.12.11 | **3.12.11（未动）** | 见“本批不动”第 1 条 |
| 后端框架 | FastAPI | 0.139.0 | **0.165.2** | 1239 条测试通过 |
| 后端 ASGI | Uvicorn | 0.51.0 | **0.55.0** | 同 major |
| 后端校验 | Pydantic / pydantic-settings | 2.13.4 / 2.14.2 | **2.14.4 / 2.16.4** | 同 major |
| 后端 ORM | SQLAlchemy | 2.0.51 | **2.0.51（未动）** | 见“本批不动”第 2 条 |
| 后端迁移 | Alembic | 1.18.5 | **1.20.1** | 同 major |
| 后端驱动 | asyncpg | 0.31.0 | **0.32.0** | 同 major |
| 后端 HTTP | httpx | 0.28.1 | **0.29.0** | 同 major |
| 后端鉴权 | Authlib / PyJWT / bcrypt | 1.9.1 / 2.15.0 / 5.0.0 | **1.9.11 / 2.15.1 / 5.1.0** | 同 major |
| 后端加密 | cryptography | 50.0.0 | **51.0.1** | 同 major |
| 后端 PDF/文档 | PyMuPDF / pymupdf4llm / mammoth | 2.0 / 2.0 / 1.13.0 | **2.2 / 2.2 / 1.13.1** | 转换测试通过 |
| 后端搜索 | meilisearch-python-sdk | 4.11.0 | **8.1.6** | 与生产 Meilisearch 1.59.0 对齐 |
| 后端对象存储 | boto3 | 1.43.60 | **1.44.19** | 同 major |
| 后端安全 | certifi / filelock | 2026.10.19 / 4.2.4 | **2026.11.20 / 4.3.3** | `pip-audit` 已清零 |
| 搜索服务 | Meilisearch | v1.12（仅开发 compose） | **v1.59.0** | 生产本来就是 1.59.0，现在开发栈对齐 |
| CI | GitHub Actions | checkout@v4 / setup-node@v4 / setup-uv@v6 / upload-artifact@v4 / Pages v5/v3/v4 / buildx@v3 / build-push@v6 | **checkout@v7 / setup-node@v6 / setup-uv@v9.0.0 / upload-artifact@v7 / Pages v6/v5/v5 / buildx@v4 / build-push@v7** | 摆脱 Node 20 运行时 |

安全审计：

- 前端 `npm audit`：**0 vulnerabilities**。升级中曾出现 `happy-dom`、`minimatch` 两个新通告，已用 overrides 固定到 `happy-dom 21.0.4`、`minimatch 11.0.10`。
- 后端 `pip-audit`：**0 known vulnerabilities**。`filelock 4.2.4` 的 30 条通告已通过锁文件升到 4.3.3。

验证结果：

- 前端：`tsc`、`eslint`、`vite build` 通过；`73 files / 382 tests passed`。
- 后端：`ruff check`、`ruff format --check`、`mypy app` 通过；`1239 passed, 3 skipped`。
- Node 26.14.0 下单独重跑前端构建与测试，结果一致。

## 二、本批不动（有明确原因）

1. **Python 3.12 → 3.15.2（最新稳定）**
   - 项目 `requires-python`、`.python-version`、Docker、CI 全部锁 3.12，是有意为之；3.12 支持到 2028。
   - 在隔离副本中用 3.14.0rc1 解析依赖成功，但 Pydantic 2.14.4 在导入阶段触发 `typing._eval_type(..., prefer_fwd_module=...)` 报错；当前 uv 下载源只提供 3.14.0rc1，无法验证 3.14.10 / 3.15.2 稳定版。
   - 结论：不拿生产站点赌未验证的解释器。下一批单独开分支，用官方 3.15.2 镜像跑全量测试与 PDF/Word 转换，再切 Docker/CI。

2. **SQLAlchemy 2.0.51 → 2.1.10**
   - 运行测试可通过，但 2.1 的 `select()` 类型变化让现有代码出现 64 个 mypy 错误（`Select[tuple[Model]]`、`rows` 注解、`paginate` 泛型）。
   - 这是类型层迁移，不是运行时 bug；混在依赖升级里会让 diff 不可读。单独做“SQLAlchemy 2.1 类型迁移”批次。

3. **Sentry SDK 2.64.0 → 3.0.2**
   - 3.0 移除了 `send_default_pii`、`profiles_sample_rate`，默认采集比 2.x 的 `send_default_pii=False` 更激进；本站有未公开稿件与盲审身份，不能直接升。
   - 需要先把 `data_collection` 按类别逐项关掉（user_info / http_bodies / stack_frame_variables / gen_ai 等），再做隐私回归。

4. **TypeScript 5.9.3 → 7.0.2**
   - 跨两个 major，`typescript-eslint`、Vite 插件、TanStack 代码分割都要一起验证；当前 5.9 仍是 7.0 之前的稳定线。

5. **测试栈大版本：jsdom 30 → 31、@testing-library/jest-dom 7 → 8**
   - jsdom 31 要求 Node `^22.22.2 || ^24.15.0 || >=26`，Node 26 已满足；但 jest-dom 8 是 major，需单独跑断言兼容。

6. **后端工具链大版本：mypy 1.20 → 2.4、pip-licenses 5 → 6、bibtexparser 1.4 → 2.1、webauthn 2.8 → 3.0**
   - mypy 2.x 会引入新的类型规则；bibtexparser 2.x 改 API；webauthn 3 涉及认证凭据格式。都必须独立迁移。

7. **PostgreSQL 17 → 19.0**
   - 生产是 17 系列（`17-alpine` 会随 pull 取到 17.12），支持到 2029；19.0 刚发布，跨两个 major 需要 dump/restore 与 RLS/扩展回归，不能在应用发布里顺手做。

8. **Caddy / Nginx / PostgreSQL 镜像 tag**
   - `caddy:2-alpine`、`nginx:alpine`、`postgres:17-alpine` 都是浮动 patch tag，pull 即取当前线最新；本次不改成硬 pin，避免以后忘记安全补丁。

9. **Ruff 0.17.6**
   - 0.17 的 formatter 会重排 24 个既有文件；本批只保留 0.15.21，另开纯格式化提交，避免依赖升级 diff 被格式噪音淹没。

## 三、上线前仍需确认

- `infra/docker-compose.prod.yml` 的 Meilisearch 已改成 `v1.59.0`；生产实际是 systemd 二进制 `meilisearch 1.59.0`，两者对齐。
- 生产的 `rubbish-app` 仍是 Python 3.12 运行时；本次只换依赖，不换解释器，蓝绿发布不受影响。
- 前端生产是预构建静态文件，Node 26 只影响构建机与 Docker builder，不影响运行中的浏览器。
- PostgreSQL 生产版本未在容器内直接读取（docker socket 对部署账号不可见）；按 compose 与 `ps` 的 uid 70 判断仍是 `postgres:17-alpine`，发布前用 `docker compose ps` 再核一次。

## 四、1.22.2 上线验收

- 生产 `https://rubbish.argjiemi.cn/api/health` 返回 `{"status":"ok","version":"1.22.2"}`，`active=blue`。
- 新槽 `rubbish-app` 使用独立 venv `/opt/rubbish-app/venvs/1.22.2`：FastAPI 0.165.2、SQLAlchemy 2.0.51、Pydantic 2.14.4、Meilisearch SDK 8.1.6；旧槽排空后已停止。
- 首页、目录、论坛、搜索、状态页均返回 200；`/api/catalog?q=test` 返回 200，搜索链路正常。
- 部署脚本已改为“按版本建 venv + 目标槽 systemd drop-in”，不再原地升级共享 venv；`uv` 需在 `/usr/local/bin/uv` 可用。

## 五、下一批建议顺序

1. SQLAlchemy 2.1 类型迁移（纯类型，先绿 mypy，再升运行时）。
2. Python 3.15.2 隔离分支（全量测试 + PDF/DOCX 转换 + 生产镜像构建）。
3. Sentry 3 的 `data_collection` 隐私迁移。
4. TypeScript 7 + 测试栈大版本一起做，单独前端分支。
5. PostgreSQL 19 的 dump/restore 演练，放在维护窗口。
