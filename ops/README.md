# 运维自动化

> **当前生产形态**：`/opt/rubbish-app` + systemd `rubbish-app.service` + Nginx + PostgreSQL 容器 `rubbish-db-1`。发布统一走 `release.sh`（蓝绿、零停机）；`deploy.sh` 是旧的"替换 + 重启"脚本，已弃用。仓库自带的 Docker Compose 只作本地/演练参考。

| 脚本 | 频率 | 作用 |
|---|---|---|
| `site-health.sh` | 每 5 分钟 | HTTP、HTML `no-cache`、`/api/health`、公开资源数、备份≤36h 且 `deploy` 可读、磁盘≤85%、systemd `rubbish-app` + `rubbish-db-1`、Meilisearch sidecar 状态 |
| `site-refresh.sh` | 每日 04:10 | 首页/内容库/合集/发现/论坛/关于/公开 API + 概览推荐 5 篇预热；登录墙版本不预热 sitemap/RSS |
| `db-backup.sh` | 手动/参考 | 当前生产路径的 DB + uploads + config 打包；`.partial` 校验后落盘，保留 30 天，文件 0640、目录 0750 且 `deploy` 可读 |
| `rubbish-backup.sh` | 每日 03:16（systemd timer） | **生产备份权威副本**：`db-*.dump` + `uploads-*.tar.gz` + `config-*.tar.gz`（`.env`、nginx vhost、systemd 单元与 drop-in、`/usr/local/lib/rubbish-ops`、cron 配置），保留 14 天；config 归档 0600 |
| `backup-verify.sh` | 每周日 04:30 | 解压校验、临时库恢复、resources/users 行数核对；生产安装在 `/usr/local/sbin/rubbish-backup-verify.sh`，临时库用完即删 |
| `release.sh` | 手动（唯一入口） | **发布只走这一个**：本地+远端双 `flock`；预检版本五处一致、迁移单 head、HEAD 已推到 main；构建后校验入口资源；静态增量发布；蓝绿切流；上线五项验证；失败给出回滚命令 |
| `deploy-zero.sh` | 由 `release.sh` 调用 | **后端蓝绿发版**：新代码进空闲槽、共享 venv 跑 `alembic upgrade head`、新槽自检健康与版本、nginx 切流；任一步失败都留在旧槽 |
| `deploy-static.sh` | 由 `release.sh` 调用 | 静态产物发布：线上旧 `assets/` 并进新产物（只增不删），回滚目录留 3 份 |
| `rollback.sh` | 手动 | 把流量切回另一槽，更新 `RELEASE` 与 `RELEASE-LOG`；不做反向迁移 |
| `set-version.sh` | 手动 | 把根 `VERSION` 同步到后端 `__init__`、`pyproject`、`uv.lock` 和前端两份包元数据 |
| `dkim-setup.sh` | 一次性 | 从 `/etc/rubbish-dkim/app1.key` 导出公钥并打印 DNS TXT 记录，DNS 生效后可打开 `.env` 的 DKIM 开关 |
| `deploy.sh` | **已弃用** | 旧的"静态替换 + `systemctl restart`"脚本，每次有 2–5 秒 502；只在蓝绿单元损坏时兜底，修好立刻回到 `release.sh` |
| `rubbish-offsite-backup.sh` | 每日 03:45 | **实际在用的异地备份**：按同一时间戳和校验清单取 `db-*.dump` 与 `config-*.tar.gz`，AES-256-CBC + PBKDF2（密钥 `/etc/rubbish-vault.key`，600）加密后推私有仓 `badhope/rubbish-db-vault`，保留 14 天；不含 uploads（354MB/日，超 GitHub 单文件上限） |
| `offsite-backup.sh` | 每日 04:50 | **只备份数据**（DB + uploads），不备份代码/镜像；无远端时明确 SKIP，配置 `RCLONE_REMOTE` 后自动生效 |
| `content-export.sh` | 手动 | A 方案公开内容快照：只导已发表内容，命中邮箱/内部标识即失败，不产出半成品 |
| `prune-telemetry.sh` | 每日 05:30 | 匿名统计留存：删掉 90 天前的 `page_views` / `product_events`（`/api/privacy` 承诺 90 天，统计端点窗口上限同为 90 天，不会删到报表还在读的行） |
| `install-automation.sh` | 一次性 | 把 health/refresh 安装到 `/usr/local/lib/rubbish-ops`，幂等写 `/etc/cron.d/rubbish-automation`；不重复备份演练 |

日志：`/var/log/rubbish-health.log`、`/var/log/rubbish-refresh.log`、`/var/log/rubbish-telemetry.log`、`/var/log/rubbish-backup-verify.log`（生产备份日志 `/var/log/rubbish-backup.log`）。

发布记录在 `/opt/rubbish-app/RELEASE`（当前版本、commit、静态入口、槽位）和 `/opt/rubbish-app/RELEASE-LOG`（每次发布/回滚一行）。`rubbish-health-alert.sh` 除"连续 3 次失败"外，还会在最近 300 条请求出现 ≥5 个 5xx 时告警（1 小时最多一次）；`site-health.sh` 同时校验 80 → 301、`RELEASE` 与 health 版本一致、当前入口 chunk 可访问。

## Web 层与可选依赖（生产实况）

- **生产 Web 层是宿主机 nginx**（宝塔 vhost，配置在 `/www/server/panel/vhost/nginx/`），反代 `127.0.0.1:8080`。仓库根目录的 `Caddyfile` / `Caddyfile.maintenance` 只服务 docker-compose / 本机演练，**改生产反代不要改 Caddyfile**。
- **Redis 为宿主机原生进程**（`127.0.0.1:6379`），不是容器；限流与吊销依赖它。`rubbish-db-1` 才是容器（postgres:17-alpine）。
- **Meilisearch 已部署（1.20.77）**：`rubbish-meili.service`，`/usr/local/bin/meilisearch` v1.59.0，`MEILI_DB_PATH=/var/lib/rubbish-meili/data.ms`，仅监听 `127.0.0.1:7700`，master key 在 `/etc/rubbish-meili.env`（0640 root:deploy），应用侧通过 `.env` 的 `RUBBISH_MEILISEARCH_URL/API_KEY/INDEX_PREFIX` 接入。索引是派生数据，可随时重建：
  `sudo -u deploy bash -lc 'set -a; . /www/wwwroot/rubbish.argjiemi.cn/.env; set +a; cd /opt/rubbish-app && .venv/bin/python -m app.cli.backfill_search'`
  服务不可用时 `app/core/search.py` 自动回退 DB ILIKE，搜索不会整体挂掉；`site-health.sh` 会在 sidecar 存在但状态异常时报错。
- **匿名限流**：`rate_limit_per_minute` 默认 120/分钟/IP。压测或共享 NAT（校园网）易触 429；属预期护栏，不是故障。

## 数据库角色（迁移为什么需要单独账号）

生产表的属主是 `rubbish`（容器内超级用户），应用连的是 `rubbish_app`——它只有使用权，**不是**表属主。这不是疏忽：表属主会绕过 RLS 策略，让 `rubbish_app` 当代价是行级安全失效。

所以 `deploy-zero.sh` 的 `alembic upgrade head` 用 `.env` 里的 `RUBBISH_MIGRATE_DATABASE_URL`（指向超级用户 `rubbish_dba`），没有这一项才退回应用账号（那时会在 `ALTER TABLE` 处明确报权限错误，不会静默跳过迁移）。

## 外发邮件的 DKIM 自签（1.20.88）

发信走腾讯企业邮 relay（`smtp.exmail.qq.com`，账号 `info@rubbishasci.cn`），域名的 SPF 与 `_dmarc` 都在 DNSPod 上，但 `app1._domainkey` / `default._domainkey` 都没有记录——即 DKIM 从未生效。

签名器在应用侧（`app/core/dkim.py`），所以密钥由我们自己保管，不依赖企业邮后台是否开通。私钥已在服务器 `/etc/rubbish-dkim/app1.key`，**只剩 DNS 记录和 .env 开关**——前者用一条命令拿到：

```bash
bash ops/dkim-setup.sh          # 打印可直接粘贴的 TXT，并检查 DNS 是否生效
bash ops/dkim-setup.sh --write  # DNS 生效后写 .env，再走 release 让配置生效
```

手工三步（脚本不可用时）：

1. 私钥放服务器：`/etc/rubbish-dkim/app1.key`（PEM，`0600 root:root`；已生成，直接复用即可）。
2. 在 DNSPod 加 TXT 记录：主机记录 `app1._domainkey`，值为
   `v=DKIM1; k=rsa; p=<公钥 base64 单行>`（公钥可由 `openssl rsa -in /etc/rubbish-dkim/app1.key -pubout` 导出，去掉首尾行与换行）。
3. `.env` 打开：

```
RUBBISH_EMAIL_DKIM_ENABLED=true
RUBBISH_EMAIL_DKIM_SELECTOR=app1
RUBBISH_EMAIL_DKIM_PRIVATE_KEY_PATH=/etc/rubbish-dkim/app1.key
```

选择器用 `app1` 而不是 `default`：万一以后有人去企业邮后台开腾讯自己的 DKIM，两条记录不会互相覆盖。改动只需重启 `rubbish-app`。验证方式：发一封测试信到 Gmail，看 `Authentication-Results` 里的 `dkim=pass header.d=rubbishasci.cn`；或直接 `dig +short TXT app1._domainkey.rubbishasci.cn` 确认记录已生效。

## 生产备份现状

- 每日 03:00：`/etc/cron.d/rubbish-backup` 以 root 执行 `/usr/local/sbin/rubbish-backup.sh`，产出 `db-*.sql.gz`、`uploads-*.tar.gz`、`config-*.tar.gz` 到 `/www/backups/rubbish`；目录 `0750 root:deploy`、文件 `0640 root:deploy`，应用用户可读，admin 健康检查不再误报。
- 每周日 04:30：同一 cron 文件执行 `/usr/local/sbin/rubbish-backup-verify.sh`，在临时库恢复最新 dump，核对 `resources` 与 `users` 行数后 DROP，不碰业务库。
- 恢复演练日志：`/var/log/rubbish-backup-verify.log`。

## 异地备份启用方式

生产机已安装 `rclone`。拿到对象存储或另一台服务器的凭证后，在 `offsite-backup.sh` 同目录的 `offsite.env` 写：

```bash
RCLONE_REMOTE=rubbish-cos:rubbish-backups
```

安装或更新以上备份脚本时，同时执行 `install -Dm755 ops/backup-set.py /usr/local/lib/rubbish-ops/backup-set.py`。恢复演练和异地复制按数据库文件的时间戳选取同批附件，默认接受 48 小时内的备份（`BACKUP_MAX_AGE_HOURS`）。每个新批次最后发布 SHA-256 清单，历史无清单的两种格式仍可读取。异地复制逐件回读核验，成功后才写入数据清单。rclone 通道只传数据库和附件。03:45 的加密私有仓通道从同一批次选取数据库与配置。
未配置时每日 04:50 只记录 `SKIP`，不会伪装成已备份。

## Token 吊销后端（RUBBISH_REDIS_URL）

刷新令牌/登出的细粒度吊销依赖 JTI 吊销列表（`app/core/token_denylist.py`）：

- `RUBBISH_REDIS_URL` 默认空 → **进程内内存**吊销列表。仅适合单进程 dev/test；
  重启即清空，多 worker 之间不共享，已登出的 refresh token 在别的 worker 上可能仍可用。
- 生产多 worker 部署应设为共享 Redis，例如 `RUBBISH_REDIS_URL=redis://127.0.0.1:6379/0`。
- **fail-closed（P1 #9）**：配置了 Redis 但连不上时，`is_denied`/`add` 抛
  `DenylistUnavailableError`，`/auth/refresh`、`/auth/logout` 返回 **503**，
  而不是静默放行已吊销 token。Redis 客户端按命令重连，恢复后自愈；工厂探活失败
  仍安装 Redis 候选（绝不永久降级到内存）。配置了 URL 却未装 `redis` 包视为配置错误，直接抛错。
- 批量吊销（`/auth/revoke-all`、改密）走 `token_version`/`refresh_token_version`
  自增，与 Redis 无关，始终可用。

注：当前生产已配置 `RUBBISH_REDIS_URL=redis://127.0.0.1:6379/0`，共享吊销列表正常；更换 Redis 前
请先确认 `redis` 包已安装且 URL 可达，避免吊销端点进入 503。

> 备份链路的**重建**由 `/etc/cron.d/rubbish-backup` 负责（DB/uploads/config + 每周恢复演练），
> `rubbish-automation` 只管站点健康与预热；异地复制作为独立开关，不配置时明确 SKIP。

## 发版与回滚流程

`ops/deploy.sh` 默认发布当前公网形态（`deploy@103.116.247.174:/opt/rubbish-app`，systemd `rubbish-app.service`）：

1. 本地 `npm run build` → `tar` 打包 `dist` → `scp` 到服务器 `/tmp`。
2. 服务器把旧 `static/` 复制为 `static-<stamp>` 快照，解包新构建后用 `rsync -a --delete` 整目录替换，避免旧 hash 资源残留。
3. `systemctl restart rubbish-app`，随后在 40 秒内轮询 `/api/health`、`/`、`/catalog`；任一失败就用快照回滚并重启，再验一次。
4. 成功后调用已安装的 `/usr/local/lib/rubbish-ops/site-refresh.sh` 预热，日志写 `/var/log/rubbish-refresh.log`。
5. 只保留最近 3 份 `static-<stamp>` 快照；根目录旧 `static-prev-*` 不参与自动清理。

回滚要点：

- 自动回滚源是 `/opt/rubbish-app/static-<stamp>`；手动回滚用同一目录 `rsync -a --delete` 回 `static/` 后重启服务。
- **`deploy.sh` 只发前端静态，不构建后端、不跑迁移**。后端代码与迁移走 `deploy-zero.sh`，发版前先在 scratch 库验证迁移链（见 `docs/p1-audit-garbage-tables.md` 与迁移 052–055 注释）。
