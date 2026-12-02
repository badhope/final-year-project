# 线上旧结构快照（legacy）

- 版本：1.20.33
- 采集时间：2026-12-02
- 来源：生产机 `/opt/rubbish-app`（systemd `rubbish-app.service`，监听 127.0.0.1:8080）
- 内容：`app/`（FastAPI 后端）、`static/`（已构建 SPA）、`alembic/`、`scripts/`、`content/`、`deploy_server.py`
- 不包含：`.venv` 运行环境、`.env` 环境变量、`uploads/` 用户上传数据、数据库

新结构（`apps/backend` + `apps/frontend`）见 `main` 分支；本分支仅用于保留线上旧结构，便于回滚与对照。
