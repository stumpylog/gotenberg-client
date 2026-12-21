# SPDX-FileCopyrightText: 2025-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
"""
Integration tests for the niquests backend against a real Gotenberg server (Docker).
These run a representative subset of routes — just enough to prove end-to-end connectivity.
"""

import logging
from collections.abc import AsyncGenerator
from collections.abc import Generator
from http import HTTPStatus
from pathlib import Path

import pytest

from gotenberg_client import AsyncGotenbergClient
from gotenberg_client import HealthStatus
from gotenberg_client import SyncGotenbergClient
from gotenberg_client.stages import Merge


@pytest.fixture
def sync_niquests_client(gotenberg_host: str) -> Generator[SyncGotenbergClient, None, None]:
    with SyncGotenbergClient(host=gotenberg_host, backend="niquests", log_level=logging.INFO) as c:
        yield c


@pytest.fixture
async def async_niquests_client(gotenberg_host: str) -> AsyncGenerator[AsyncGotenbergClient, None]:
    async with AsyncGotenbergClient(host=gotenberg_host, backend="niquests", log_level=logging.INFO) as c:
        yield c


@pytest.mark.live
@pytest.mark.niquests
class TestNiquestsBackendSync:
    @pytest.mark.usefixtures("gotenberg_healthy")
    @pytest.mark.flaky(reruns=5, rerun_delay=5)
    def test_health_check(self, sync_niquests_client: SyncGotenbergClient):
        with sync_niquests_client.health as api:
            status = api.health()
        assert isinstance(status, HealthStatus)

    def test_chromium_html_to_pdf(self, sync_niquests_client: SyncGotenbergClient, basic_html_file: Path):
        route = sync_niquests_client.chromium.html_to_pdf()
        resp = route.index(basic_html_file).run()
        assert resp.status_code == HTTPStatus.OK
        assert resp.headers["Content-Type"] == "application/pdf"

    def test_libre_office_to_pdf(self, sync_niquests_client: SyncGotenbergClient, odt_sample_file: Path):
        route = sync_niquests_client.libre_office.to_pdf()
        resp = route.convert(odt_sample_file).run()
        assert resp.status_code == HTTPStatus.OK
        assert resp.headers["Content-Type"] == "application/pdf"

    def test_pipe_merge_pdfs(self, sync_niquests_client: SyncGotenbergClient, sample_directory: Path):
        resp = (
            sync_niquests_client.pdf.pipe()
            .add_file(sample_directory / "z_first_merge.pdf", name="1-first.pdf")
            .add_file(sample_directory / "a_merge_second.pdf", name="2-second.pdf")
            .add_stage(Merge())
            .run()
        )
        assert resp.status_code == HTTPStatus.OK
        assert resp.headers["Content-Type"] == "application/pdf"


@pytest.mark.live
@pytest.mark.niquests
@pytest.mark.async_route
class TestNiquestsBackendAsync:
    @pytest.mark.usefixtures("gotenberg_healthy")
    @pytest.mark.flaky(reruns=5, rerun_delay=5)
    async def test_health_check(self, async_niquests_client: AsyncGotenbergClient):
        async with async_niquests_client.health as api:
            status = await api.health()
        assert isinstance(status, HealthStatus)

    async def test_chromium_html_to_pdf(self, async_niquests_client: AsyncGotenbergClient, basic_html_file: Path):
        route = async_niquests_client.chromium.html_to_pdf()
        resp = await route.index(basic_html_file).run()
        assert resp.status_code == HTTPStatus.OK
        assert resp.headers["Content-Type"] == "application/pdf"
