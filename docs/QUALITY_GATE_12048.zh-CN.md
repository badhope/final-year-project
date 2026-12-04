# 1.20.48 质量门与发布清单

> 归档：这是 1.20.48 的历史发布记录，不是当前门禁；当前版本与检查结果见 `docs/PROJECT_BASELINE.zh-CN.md`。
> 版本：1.20.48（2026-12-02）
> 目标：第三版归入 `2/03`、GitHub Star 奖励、勋章/称号/装扮/兑换、仓库门面与工程收口。

## 一、代码门

| 检查 | 命令 | 通过标准 |
|---|---|---|
| 版本一致 | `./scripts/check-version.sh` | 四处均为 `1.20.48` |
| 后端静态检查 | `cd apps/backend && ruff check .` | 0 错误 |
| 后端类型 | `uv run mypy app --exclude ...` | `Success: no issues found in 248 source files` |
| 后端回归 | `uv run pytest -q` | 全绿；新增 Star/装扮用例单独通过 |
| 前端类型 | `cd apps/frontend && npm run typecheck` | 0 错误 |
| 前端规范 | `npm run lint` | 0 错误 |
| 前端单测 | `npm test` | 63 文件 / 302 项全绿 |
| 前端构建 | `npm run build` | `dist` 生成，入口可加载 |

## 二、迁移门

- 迁移：`080_third_edition_gamification`，`down_revision=079_author_claim_name`。
- 先在可回滚的数据库副本或生产备份后执行；执行前确认 `2/03` 的 `issues` 行存在。
- 执行后核对：
  - `resources` 中 `volume='1' AND issue IN ('07','7')` 为 0；
  - `volume='2' AND issue='03'` 为 74；
  - 总已公开数仍为 277；
  - `github_star_claims`、`users.profile_frame/custom_title/owned_frames/owned_titles` 存在；
  - 四件装扮商品各租户各一条。
- 回滚只回滚应用与静态；数据库列和表按向前兼容保留，不自动删。

## 三、安全与滥用门

- Star 校验 token 只放服务端环境变量，不进仓库、不进前端、不进响应；当前为临时 owner PAT，后续替换为只读 fine-grained token。
- 无 token 时接口返回 503，页面仍显示入口但不发经验。
- 一个站内账号只发一次 25 XP；一个 GitHub 账号只绑定一个站内账号；并发双击由唯一约束兜底。
- 称号/头像框只改展示字段，不参与 `require_role` 或任何权限判断。
- 兑换判断按 `owned_frames` / `owned_titles`，不按当前佩戴状态，防止重复扣费。

## 四、发布门

1. 备份生产应用目录与静态目录，命名带 `12048` 与时间戳。
2. 上传后端代码、迁移、前端 `dist`；先跑迁移，再重启服务。
3. 生产 `.env` 写入 `RUBBISH_GITHUB_STAR_TOKEN`（服务端 token，建议只读 fine-grained），不要写进仓库。
4. 健康接口返回 `1.20.48`；首页、`/issues`、`/levels`、`/me?tab=points`、页脚 Star 卡可加载。
5. 抽查 `GET /api/catalog/volumes/stats` 的 `2/03=74`、`1/07=0`。
6. 用测试账号验证：Star 未配置时 503；配置后未点 Star 为 400；点 Star 后 +25；重复领取不重复加分。
7. 验证购买头像框/称号后立即出现在“身份装扮”，换回默认再买同一件返回 400。
8. 五远端 `main` 与 `v1.20.48` 同步，tag 指向同一提交。

## 五、回滚门

- 应用：恢复 `app-prev-12048-*`，重启 `rubbish-app.service`。
- 静态：恢复 `static-prev-12048-*`，`rsync --delete` 回 static。
- 数据库：不自动 downgrade；保留 `080` 的列和表，应用回滚到 1.20.47 时旧代码忽略新列即可。
- 回滚后健康接口必须回到 `1.20.47`，并抽查首页与 `/issues`。
