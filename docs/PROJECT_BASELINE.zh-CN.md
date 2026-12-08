# Rubbish 项目基线

> 版本：1.35.3（2026-12-08）
> 仓库：`badhope/rubbish`，主分支 `main`
> 生产入口：`https://rubbish.argjiemi.cn`

这份文档只记录当前可验证的事实。功能是否上线，以生产健康接口和页面验收为准；不以代码存在、测试通过或提交记录代替上线状态。

## 一、产品定位

Rubbish 是自托管的公开写作与主题交流社区。长文进入内容库，短讨论进入主题论坛；不提供学术评价，也不出具职称、学分、学历等机构证明。

## 二、生产状态

| 项目 | 当前口径 |
|---|---|
| 前端 | 纯静态，`ops/deploy.sh` 发布；入口 `https://rubbish.argjiemi.cn` |
| 后端 | 蓝绿双槽，`ops/deploy-zero.sh` 切流；健康接口 `/api/health` 返回当前版本 |
| 当前生产 | `1.35.3`，`active=blue`，迁移 `099_page_view_source`（2026-12-08 验收） |
| 主机 | Ubuntu 24.04 LTS；Python 3.12.3；前端为预构建静态文件 |
| 数据库 | PostgreSQL 17 系列；迁移从 `001` 到 `099_page_view_source` |
| 搜索 | Meilisearch 1.59.0（systemd 本机服务）；不可用时回退数据库检索 |
| 发信 | SMTP 出站队列；控制台回退只在开发环境使用 |
| 权限 | 租户隔离 + RLS；管理员/编辑/互评/作者角色链 |

生产验收以当前 active 槽健康、`/api/health` 版本号、关键页面可打开为准。

搜索收录入口：`/robots.txt`、`/sitemap.xml`、`/feed.xml`、`/feed.atom`、`/llms.txt`、`/ai.txt`、`/opensearch.xml`、`/browserconfig.xml`；首页已带百度 HTML 标签验证 `codeva-Eg1a92YhCj` 与 Google 标签验证 `c2hOadWo4T8httEHUI7jrs4n64_joDCr1rw751U64ig`。sitemap 当前含 285 篇公开作品与 28 个公开论坛主题；`/forum/{id}`、`/u/{username}` 各自生成标题、描述、canonical；讨论帖使用 `DiscussionForumPosting`，问题帖使用 `QAPage`，作者页使用 `ProfilePage`，作品页使用 `Article`。Bing、360、搜狗、神马仍需各自控制台签发 token 后验证。

## 三、当前信息架构

### 阅读与内容库

- `/`：首页与最新研究
- `/catalog`：内容库，按 `paper / essay` 赛道筛选
- `/works/$id`：作品详情、引用、下载与关联讨论
- `/issues`：合集与书单，`?tab=reader` 为公开书单
- `/search`：全文检索，失败时自动回退
- `/tags`、`/collections`、`/discover`：标签、合集、发现
- `/series/$id`：公开系列页，按作者顺序读；登录读者可订阅更新，作者新增公开作品时发站内通知
- `/me?tab=library&section=following`：关注与订阅，新增“我订阅的系列”标签，可打开系列或取消订阅
- `/workbench`：创作台首屏，含阅读、收藏、回应、关注者、访问趋势、来源占比、完读率、待办与系列表现

### 写作与评审

- `/submissions/new`：三步投稿向导（给稿 → 校对信息 → 预览并确认）；最后一步可预约公开时间，通过审稿后到点公开
- 作品类型由 `lib/submission-kinds.ts` 配置，当前为研究长文、荒诞写作、自由创作；新增赛道只加一条配置
- 封面按 10 个主题合集选图，也支持按学科自动配图；大图预览默认收起
- `/submissions`：我的投稿与状态；已通过且排期的稿件显示“已排期，将于 … 自动公开”
- `/review`：互评台、评审任务与编辑终决
- `/editor`：编辑工作台、分派、终决与内容整理

### 主题论坛

- `/forum`：版块树、主题列表、发帖与草稿；可按「全部 / 问题 / 讨论」筛选，问题支持「待回答」
- `/forum/$topicId`：讨论帖按时间楼层阅读；问题帖按「已采纳 → 质量分 → 时间」排回答，提问者可采纳一个顶层回答
- 问答复用主题/楼层：`forum_topics.kind` 区分 `discussion` / `question`，`answer_count` 只统计顶层回答，`accepted_reply_id` 指向被采纳回答
- 版块归属只认 `forum_topics.board_id`；`category` 冗余列已在迁移 093 删除
- 历史帖图片走只读 `GET /api/forum/images/{name}`，不再接受新上传

### 个人与运营

- `/me`：个人主页、作品、收藏、通知、设置
- `/u/$username`：公开作者页
- `/admin`：成员、内容、举报、审核、运营与系统设置
- `/levels`：等级与身份说明；5 / 8 / 10 档解锁「铜线」「银线」「灯环」头像框，可在身份装扮切换
- `/status`：公开可用性状态

## 四、当前工程约束

- 后端入口在 `apps/backend/app`，HTTP 路由在 `interfaces/http`，领域规则在 `domain`，基础设施在 `core`。
- 前端为 Vite + React + TanStack Router；路由文件即页面，共享组件在 `components`，请求 hooks 在 `hooks/api`。
- 迁移只前进，不靠删历史迁移“整理”数据库；不可逆的数据修复在 `downgrade` 中明确说明。
- 旧接口、旧字段、旧入口不保留“仅旧客户端命中”的分支；历史内容必需的只读路径单独标注。
- 运行时：Node.js 26.14 LTS（Docker/CI 同版本）；Python 3.12 系列（有意锁定，升级见技术栈审计）。
- 前端：React 19.3、Vite 8.4、TanStack Router 1.171、TanStack Query 5.108、Tailwind CSS 4.3。
- 后端：FastAPI 0.165、Pydantic 2.14、SQLAlchemy 2.0、Alembic 1.20。
- 发布前至少跑后端全量测试、前端类型检查、ESLint、构建与前端单测。

## 五、版本与发布

版本采用 `MAJOR.MINOR.PATCH`：

| 位 | 什么时候动 |
|---|---|
| `MAJOR` | 公共协议、认证方式或数据模型发生外部不可兼容变化，且需要外部调用方迁移 |
| `MINOR` | 新增用户可见能力、阶段性体验重构、需要数据迁移的功能批次 |
| `PATCH` | 只修 bug、文案、样式或小范围兼容问题，不新增能力 |

规则：

1. 一个阶段至少升 `MINOR`，不允许几十个功能批次都挤在同一个 `1.20.x` 里只涨末位。
2. 同一批次只用一个版本号；代码、迁移、CHANGELOG、部署同批完成。
3. `VERSION`、`apps/backend/pyproject.toml`、`apps/backend/app/__init__.py`、`apps/backend/uv.lock`、`apps/frontend/package.json`、`apps/frontend/package-lock.json`、`CHANGELOG.md` 必须一致。

## 六、当前收尾结论

- 1.20.110 已完成旧接口、旧路由、旧字段别名的代码清理。
- 1.21.0 完成发布类型下拉化、封面合集化、论坛 `category` 冗余列下线、投稿 `approved` 别名下线，以及一次性运维脚本与旧基线文档的收尾。
- 1.21.1 修补封面主题胶囊截断与桌面缩略图过小：主题自动换行，封面改为桌面 3×2、移动 2×3。
- 生产已核对论坛 `board_id` 无空值、投稿状态无 `approved`、遗留垃圾表与 `review_scores` 均不存在。
