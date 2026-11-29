# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
from http import HTTPStatus
from json import dumps
from pathlib import Path
from typing import Any

import pytest
from pytest_httpx import HTTPXMock

from gotenberg_client import AsyncGotenbergClient
from gotenberg_client import SyncGotenbergClient

URL = "http://myapi:3000/upload"
EVENTS_URL = "http://myapi:3000/events"
URL_HEADER = "Gotenberg-Webhook-Url"
EVENTS_HEADER = "Gotenberg-Webhook-Events-Url"
METHOD_HEADER = "Gotenberg-Webhook-Method"
EXTRA_HEADER = "Gotenberg-Webhook-Extra-Http-Headers"

REMOVED_HELPERS = ["add_error_webhook_url", "set_error_webhook_http_method"]


def _sync_html(client: SyncGotenbergClient, html: Path) -> Any:
    return client.chromium.html_to_pdf().index(html)


def _async_html(client: AsyncGotenbergClient, html: Path) -> Any:
    return client.chromium.html_to_pdf().index(html)


def _sync_pipe(client: SyncGotenbergClient, pdf: Path) -> Any:
    return client.pdf.pipe().add_file(pdf)


def _wire_header_names(httpx_mock: HTTPXMock) -> set[str]:
    return {name.lower() for name in httpx_mock.get_requests()[0].headers}


class TestWebhookMocked:
    def test_events_url_header_sent(
        self,
        mock_sync_client: SyncGotenbergClient,
        basic_html_file: Path,
        httpx_mock: HTTPXMock,
    ):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.NO_CONTENT)
        mock_sync_client.add_webhook_url(URL)
        mock_sync_client.set_webhook_events_url(EVENTS_URL)

        _ = _sync_html(mock_sync_client, basic_html_file).run()

        request = httpx_mock.get_requests()[0]
        assert request.headers[URL_HEADER] == URL
        assert request.headers[EVENTS_HEADER] == EVENTS_URL

    def test_all_webhook_headers_exact_on_the_wire(
        self,
        mock_sync_client: SyncGotenbergClient,
        basic_html_file: Path,
        httpx_mock: HTTPXMock,
    ):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.NO_CONTENT)
        extra = {"Authorization": "Bearer abc"}
        mock_sync_client.add_webhook_url(URL)
        mock_sync_client.set_webhook_events_url(EVENTS_URL)
        mock_sync_client.set_webhook_http_method("PUT")
        mock_sync_client.set_webhook_extra_headers(extra)

        _ = _sync_html(mock_sync_client, basic_html_file).run()

        request = httpx_mock.get_requests()[0]
        webhook_headers = {
            name: value for name, value in request.headers.items() if name.lower().startswith("gotenberg-webhook")
        }
        assert webhook_headers == {
            URL_HEADER.lower(): URL,
            EVENTS_HEADER.lower(): EVENTS_URL,
            METHOD_HEADER.lower(): "PUT",
            EXTRA_HEADER.lower(): dumps(extra),
        }

    @pytest.mark.parametrize("name", REMOVED_HELPERS)
    def test_error_url_helpers_removed(self, mock_sync_client: SyncGotenbergClient, name: str):
        assert not hasattr(mock_sync_client, name)

    @pytest.mark.parametrize("name", REMOVED_HELPERS)
    def test_error_url_helpers_removed_async(self, mock_async_client: AsyncGotenbergClient, name: str):
        assert not hasattr(mock_async_client, name)

    def test_no_webhook_headers_is_fine(
        self,
        mock_sync_client: SyncGotenbergClient,
        basic_html_file: Path,
        httpx_mock: HTTPXMock,
    ):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.OK)

        _ = _sync_html(mock_sync_client, basic_html_file).run()

        assert not any(name.startswith("gotenberg-webhook") for name in _wire_header_names(httpx_mock))

    def test_webhook_url_without_events_url_raises(
        self,
        mock_sync_client: SyncGotenbergClient,
        basic_html_file: Path,
        httpx_mock: HTTPXMock,
    ):
        mock_sync_client.add_webhook_url(URL)

        with pytest.raises(ValueError, match="Gotenberg-Webhook-Events-Url"):
            _ = _sync_html(mock_sync_client, basic_html_file).run()
        assert httpx_mock.get_requests() == []

    @pytest.mark.parametrize("method", ["run", "run_with_retry"])
    @pytest.mark.parametrize("which", ["url_only", "events_only"])
    def test_pair_check_before_any_request_sync(
        self,
        mock_sync_client: SyncGotenbergClient,
        basic_html_file: Path,
        httpx_mock: HTTPXMock,
        method: str,
        which: str,
    ):
        if which == "url_only":
            mock_sync_client.add_webhook_url(URL)
        else:
            mock_sync_client.set_webhook_events_url(EVENTS_URL)
        route = _sync_html(mock_sync_client, basic_html_file)

        with pytest.raises(ValueError, match="header is required with"):
            getattr(route, method)()
        assert httpx_mock.get_requests() == []

    @pytest.mark.parametrize("method", ["run", "run_with_retry"])
    @pytest.mark.parametrize("which", ["url_only", "events_only"])
    async def test_pair_check_before_any_request_async(
        self,
        mock_async_client: AsyncGotenbergClient,
        basic_html_file: Path,
        httpx_mock: HTTPXMock,
        method: str,
        which: str,
    ):
        if which == "url_only":
            mock_async_client.add_webhook_url(URL)
        else:
            mock_async_client.set_webhook_events_url(EVENTS_URL)
        route = _async_html(mock_async_client, basic_html_file)

        with pytest.raises(ValueError, match="header is required with"):
            await getattr(route, method)()
        assert httpx_mock.get_requests() == []

    def test_retry_loop_does_not_swallow_the_error(
        self,
        mock_sync_client: SyncGotenbergClient,
        basic_html_file: Path,
        httpx_mock: HTTPXMock,
    ):
        mock_sync_client.add_webhook_url(URL)

        with pytest.raises(ValueError, match="Gotenberg-Webhook-Events-Url"):
            _ = _sync_html(mock_sync_client, basic_html_file).run_with_retry(initial_retry_wait=0.01)
        assert httpx_mock.get_requests() == []

    def test_check_covers_pipe_route(
        self,
        mock_sync_client: SyncGotenbergClient,
        sample_directory: Path,
        httpx_mock: HTTPXMock,
    ):
        from gotenberg_client.stages import Merge  # noqa: PLC0415

        mock_sync_client.add_webhook_url(URL)

        with pytest.raises(ValueError, match="Gotenberg-Webhook-Events-Url"):
            _ = _sync_pipe(mock_sync_client, sample_directory / "sample1.pdf").add_stage(Merge()).run()
        assert httpx_mock.get_requests() == []

    def test_check_covers_read_route(
        self,
        mock_sync_client: SyncGotenbergClient,
        sample_directory: Path,
        httpx_mock: HTTPXMock,
    ):
        mock_sync_client.add_webhook_url(URL)

        with pytest.raises(ValueError, match="Gotenberg-Webhook-Events-Url"):
            _ = mock_sync_client.pdf.info().add_file(sample_directory / "sample1.pdf").run()
        assert httpx_mock.get_requests() == []
