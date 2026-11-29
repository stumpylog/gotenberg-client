# SPDX-FileCopyrightText: 2025-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0

import json
from pathlib import Path

import pytest
from pytest_httpx import HTTPXMock

from gotenberg_client import GotenbergClient
from gotenberg_client.options import DownloadFromUrl
from tests.utils import verify_stream_contains


def _download_from_field(request) -> list[dict]:
    boundary = request.headers["Content-Type"].split("boundary=")[1]
    for part in request.content.split(f"--{boundary}".encode()):
        if b'name="downloadFrom"' in part:
            return json.loads(part.split(b"\r\n\r\n", 1)[1].rsplit(b"\r\n", 1)[0])
    pytest.fail("no downloadFrom field in the request")


class TestDownloadFromMixin:
    def test_download_from(
        self,
        mock_sync_client: GotenbergClient,
        webserver_docker_internal_url: str,
        httpx_mock: HTTPXMock,
    ):
        httpx_mock.add_response(method="POST")

        route = mock_sync_client.chromium.url_to_pdf()
        route.url(webserver_docker_internal_url).download_from(
            [
                DownloadFromUrl(url="http://example.com/file.pdf"),
            ],
        ).run()
        verify_stream_contains(httpx_mock.get_request(), "downloadFrom", "http://example.com/file.pdf")

    def test_download_from_extra_http_headers(
        self,
        mock_sync_client: GotenbergClient,
        webserver_docker_internal_url: str,
        httpx_mock: HTTPXMock,
    ):
        httpx_mock.add_response(method="POST")
        route = mock_sync_client.chromium.url_to_pdf()
        route.url(webserver_docker_internal_url).download_from(
            [
                DownloadFromUrl(
                    url="http://example.com/file.pdf",
                    extra_http_headers={"Authorization": "Bearer token"},
                ),
            ],
        ).run()
        verify_stream_contains(httpx_mock.get_request(), "downloadFrom", "extraHttpHeaders")

    def test_download_from_filename_wire_json(
        self,
        mock_sync_client: GotenbergClient,
        httpx_mock: HTTPXMock,
    ):
        httpx_mock.add_response(method="POST")

        route = mock_sync_client.chromium.url_to_pdf().url("http://example.test")
        route.download_from(
            [
                DownloadFromUrl(url="http://example.com/get?id=1", filename="a.pdf"),
                DownloadFromUrl(url="http://example.com/b.pdf", extra_http_headers={"X-Key": "v"}),
            ],
        ).run()

        assert _download_from_field(httpx_mock.get_request()) == [
            {"url": "http://example.com/get?id=1", "filename": "a.pdf"},
            {"url": "http://example.com/b.pdf", "extraHttpHeaders": {"X-Key": "v"}},
        ]

    def test_download_from_wire_json_libreoffice(
        self,
        mock_sync_client: GotenbergClient,
        httpx_mock: HTTPXMock,
        docx_sample_file: Path,
    ):
        httpx_mock.add_response(method="POST")

        route = mock_sync_client.libre_office.to_pdf().convert(docx_sample_file)
        route.download_from([DownloadFromUrl(url="http://example.com/doc.docx", filename="doc.docx")]).run()

        assert _download_from_field(httpx_mock.get_request()) == [
            {"url": "http://example.com/doc.docx", "filename": "doc.docx"},
        ]

    def test_download_from_has_no_field_member(self):
        assert not hasattr(DownloadFromUrl(url="http://example.com/x"), "field")
        assert DownloadFromUrl(url="http://example.com/x").asdict() == {"url": "http://example.com/x"}
