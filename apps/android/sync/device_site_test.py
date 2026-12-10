"""Opt-in Android instrumentation against this checkout's isolated backend test fixture.

Run pytest from apps/backend with both that directory and tests on PYTHONPATH, -p conftest,
and this file as the target. Set RUBBISH_ANDROID_TEST_SERIAL to a disposable emulator with
the debug and androidTest APKs installed. The fixture listens only on loopback and requires TLS.
"""

import asyncio
import base64
import ipaddress
import os
import secrets
import shutil
import socket
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import uvicorn
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from sqlalchemy import select

from app.main import app
from app.models import User
from conftest import register_user


def local_tls(folder):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=1))
        .add_extension(
            x509.SubjectAlternativeName(
                [
                    x509.DNSName("localhost"),
                    x509.IPAddress(ipaddress.ip_address("127.0.0.1")),
                ]
            ),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )
    pem, crt = folder / "server.key", folder / "server.crt"
    pem.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    crt.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return (
        pem,
        crt,
        base64.b64encode(cert.public_bytes(serialization.Encoding.DER)).decode("ascii"),
    )


@pytest.mark.asyncio
async def test_native_device_against_current_backend(
    client, admin_user, db_session, tmp_path
):
    serial = os.getenv("RUBBISH_ANDROID_TEST_SERIAL", "")
    if not serial.startswith("emulator-") or not serial[9:].isdigit():
        pytest.skip("Select a disposable Android emulator explicitly")
    assert (
        db_session.bind.url.get_backend_name() == "sqlite"
        and db_session.bind.url.database == ":memory:"
    )
    adb = shutil.which("adb") or str(
        Path(os.environ["ANDROID_HOME"])
        / "platform-tools"
        / ("adb.exe" if os.name == "nt" else "adb")
    )
    auth = {"Authorization": "Bearer " + admin_user["token"]}
    password = secrets.token_urlsafe(30)
    for role in ("author", "reviewer", "editor", "admin"):
        entry = await register_user(
            client,
            email=f"mobile-{role}@example.com",
            username="mobile_" + role,
            password=password,
        )
        if role in ("reviewer", "editor"):
            grant = await client.post(
                f"/api/admin/users/{entry['user_id']}/roles",
                json={"role": "section_editor" if role == "editor" else "reviewer"},
                headers=auth,
            )
            grant.raise_for_status()
        elif role == "admin":
            admin = (
                await db_session.scalars(
                    select(User).where(User.id == entry["user_id"])
                )
            ).one()
            admin.is_admin = True
            await db_session.commit()
    mode = await client.patch(
        "/api/admin/settings/review-mode",
        json={"review_mode": "double_blind"},
        headers=auth,
    )
    mode.raise_for_status()
    key, cert, der = local_tls(tmp_path)
    server = uvicorn.Server(
        uvicorn.Config(
            app,
            lifespan="off",
            access_log=False,
            log_level="error",
            ssl_keyfile=str(key),
            ssl_certfile=str(cert),
        )
    )
    run = None
    mapped = None
    try:
        with socket.socket() as bound:
            bound.bind(("127.0.0.1", 0))
            bound.listen()
            port = bound.getsockname()[1]
            run = asyncio.create_task(server.serve(sockets=[bound]))
            for _ in range(100):
                if server.started:
                    break
                await asyncio.sleep(0.05)
            assert server.started
            prefix = [adb, "-s", serial]
            mapped = subprocess.check_output(
                prefix + ["reverse", "tcp:0", f"tcp:{port}"], text=True, timeout=15
            ).strip()
            assert mapped.isdigit()
            command = prefix + [
                "shell",
                "am",
                "instrument",
                "-w",
                "-e",
                "class",
                "cn.argjiemi.rubbish.SiteBackendDeviceTest",
                "-e",
                "journalFixturePort",
                mapped,
                "-e",
                "journalFixtureCert",
                der,
                "-e",
                "journalFixturePassword",
                password,
                "cn.argjiemi.rubbish.test/androidx.test.runner.AndroidJUnitRunner",
            ]
            result = await asyncio.to_thread(
                subprocess.run, command, capture_output=True, text=True, timeout=150
            )
            assert result.returncode == 0 and "OK (1 test)" in result.stdout, (
                result.stdout[-4000:]
            )
    finally:
        if mapped and mapped.isdigit():
            subprocess.run(
                [adb, "-s", serial, "reverse", "--remove", f"tcp:{mapped}"],
                capture_output=True,
                timeout=15,
            )
        server.should_exit = True
        if run:
            await run
        key.unlink(missing_ok=True)
        cert.unlink(missing_ok=True)
