"""End to end smoke test: the API client against a real ovenbird service on localhost.

The test starts ovenbird from a local checkout (``OVENBIRD_SOURCE``, a uv project with
its environment already synced) without a broker: HeishaMon counts as dead, so the
service runs, decides and refuses to control. It is skipped without ``OVENBIRD_SOURCE``.
"""

from __future__ import annotations

import os
import socket
import subprocess
import time
import urllib.request
from collections.abc import AsyncIterator, Iterator
from datetime import timedelta
from pathlib import Path

import aiohttp
import pytest
from homeassistant.util import dt as dt_util

from custom_components.ovenbird.api import (
    OvenbirdAuthError,
    OvenbirdClient,
    OvenbirdConflictError,
)

pytestmark = pytest.mark.e2e

SOURCE_ENV = "OVENBIRD_SOURCE"
TOKEN = "fake-operate-token-0000000000000000000000"
START_TIMEOUT_S = 60.0


def _free_port() -> int:
    """Return a TCP port on localhost that is free right now."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        port: int = probe.getsockname()[1]
        return port


def _wait_until_live(url: str, process: subprocess.Popen[bytes]) -> None:
    """Poll the health route until it answers, failing when the service exits."""
    deadline = time.monotonic() + START_TIMEOUT_S
    while time.monotonic() < deadline:
        if process.poll() is not None:
            pytest.fail("ovenbird exited during start")
        try:
            with urllib.request.urlopen(f"{url}/api/v1/health", timeout=1):
                return
        except OSError:
            time.sleep(0.25)
    pytest.fail("ovenbird did not start in time")


@pytest.fixture
def ovenbird_url(socket_enabled: None, tmp_path: Path) -> Iterator[str]:
    """Start ovenbird from the local checkout and return its base URL."""
    source = os.environ.get(SOURCE_ENV)
    if not source:
        pytest.skip(f"set {SOURCE_ENV} to an ovenbird checkout to run the end to end test")
    http_port, mqtt_port = _free_port(), _free_port()
    env = {
        **os.environ,
        "PYTHONDONTWRITEBYTECODE": "1",
        "OVENBIRD_DATA_DIR": str(tmp_path),
        "OVENBIRD_HTTP_HOST": "127.0.0.1",
        "OVENBIRD_HTTP_PORT": str(http_port),
        "OVENBIRD_MQTT_HOST": "127.0.0.1",
        "OVENBIRD_MQTT_PORT": str(mqtt_port),
        "OVENBIRD_OPERATE_TOKEN": TOKEN,
        "OVENBIRD_CONTROL_MODE": "auto",
        "OVENBIRD_CONTROL_STOVE_ENABLED": "true",
        "OVENBIRD_CONTROL_STOVE_AUTO": "false",
    }
    command = ["uv", "run", "--project", source, "--frozen", "--no-sync"]
    process = subprocess.Popen(
        [*command, "python", "-m", "ovenbird"],
        cwd=tmp_path,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    url = f"http://127.0.0.1:{http_port}"
    try:
        _wait_until_live(url, process)
        yield url
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


@pytest.fixture
async def session() -> AsyncIterator[aiohttp.ClientSession]:
    """Return a real aiohttp session."""
    async with aiohttp.ClientSession() as client_session:
        yield client_session


async def test_client_against_real_service(
    ovenbird_url: str, session: aiohttp.ClientSession
) -> None:
    """Every read and every operate action works against the real service."""
    client = OvenbirdClient(session, ovenbird_url, TOKEN)
    health = await client.health()
    assert health["api_version"] == 1
    assert health["ready"] is False
    assert (await client.about())["api_version"] == 1
    assert "control" in await client.latest_decision()
    assert "signals" in await client.snapshot()
    assert "configured" in await client.notifications()
    await client.check_operate()

    boost = await client.start_boost(offset_k=1.0, duration_s=1800)
    assert boost["boost"]["active"] is True
    assert (await client.end_boost())["boost"]["active"] is False

    until = dt_util.utcnow() + timedelta(days=2)
    away = await client.set_away(until=until, target_c=16.0)
    assert away["away"]["active"] is True
    assert (await client.end_away())["away"]["active"] is False

    assert (await client.wood_stove(on=True))["request"]["on"] is True
    assert (await client.wood_stove(on=False))["request"]["on"] is False

    paused = await client.pause("end to end test")
    assert paused["mode"]["paused"] is True

    with pytest.raises(OvenbirdConflictError):
        await client.test_notification()

    with pytest.raises(OvenbirdAuthError):
        await OvenbirdClient(session, ovenbird_url, "wrong-token").about()
