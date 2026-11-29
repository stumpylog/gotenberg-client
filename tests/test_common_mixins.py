# SPDX-FileCopyrightText: 2025-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0

from pytest_httpx import HTTPXMock

from gotenberg_client import GotenbergClient
from gotenberg_client.options import DownloadFromUrl
from tests.utils import verify_stream_contains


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

    def test_download_from_field(
        self,
        mock_sync_client: GotenbergClient,
        webserver_docker_internal_url: str,
        httpx_mock: HTTPXMock,
    ):
        httpx_mock.add_response(method="POST")
        route = mock_sync_client.chromium.url_to_pdf()
        route.url(webserver_docker_internal_url).download_from(
            [
                DownloadFromUrl(url="http://example.com/file.pdf", field="watermark"),
            ],
        ).run()
        verify_stream_contains(httpx_mock.get_request(), "downloadFrom", "watermark")
