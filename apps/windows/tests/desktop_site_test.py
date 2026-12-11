"""Run the native C# acceptance client against an isolated instance of the site's backend."""

import asyncio
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess

import pytest
import uvicorn

from app.main import app
from conftest import register_user


@pytest.mark.asyncio
async def test_windows_client_with_site(client, admin_user, db_session):
    assert db_session.bind.url.database == ":memory:"
    auth = {"Authorization": "Bearer " + admin_user["token"]}
    password = secrets.token_urlsafe(30)
    for role in ("author", "reviewer", "editor"):
        account = await register_user(
            client,
            email=f"desktop-{role}@example.com",
            username="desktop_" + role,
            password=password,
        )
        if role != "author":
            grant = await client.post(
                f"/api/admin/users/{account['user_id']}/roles",
                headers=auth,
                json={"role": "section_editor" if role == "editor" else "reviewer"},
            )
            grant.raise_for_status()
    (
        await client.patch(
            "/api/admin/settings/review-mode",
            headers=auth,
            json={"review_mode": "double_blind"},
        )
    ).raise_for_status()
    (
        await client.post(
            "/api/catalog",
            headers=auth,
            json={
                "type": "paper",
                "title": "桌面端观测样本",
                "authors": ["测试"],
                "year": 2026,
                "discipline": "地理",
                "abstract": "观测结果摘要。",
                "preview": "已公开的测站记录。",
                "venue": "测站报告",
                "publication_status": "published",
            },
        )
    ).raise_for_status()
    project = Path(__file__).resolve().parents[1] / "Rubbish.Checks"
    dotnet = shutil.which("dotnet")
    assert dotnet
    server = uvicorn.Server(
        uvicorn.Config(app, lifespan="off", access_log=False, log_level="error")
    )
    with socket.socket() as bound:
        bound.bind(("127.0.0.1", 0))
        bound.listen()
        task = asyncio.create_task(server.serve(sockets=[bound]))
        try:
            for _ in range(150):
                if server.started:
                    break
                await asyncio.sleep(0.05)
            assert server.started
            result = await asyncio.to_thread(
                subprocess.run,
                [
                    dotnet,
                    "run",
                    "--no-build",
                    "--project",
                    str(project),
                    "--",
                    f"http://127.0.0.1:{bound.getsockname()[1]}/api/",
                ],
                env={**os.environ, "RUBBISH_DESKTOP_FIXTURE_PASSWORD": password},
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
            )
            assert result.returncode == 0, result.stdout + result.stderr
            print(result.stdout.strip())
        finally:
            server.should_exit = True
            await task
