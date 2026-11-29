# SPDX-FileCopyrightText: 2025-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
"""
Routes are plain builders: every run closes the file handles it opened, and each retry attempt re-opens path inputs
and re-sends in-memory data.
"""

from http import HTTPStatus
from io import BytesIO
from pathlib import Path

import pytest
from pytest_httpx import HTTPXMock
from pytest_mock import MockerFixture

from gotenberg_client import AsyncGotenbergClient
from gotenberg_client import SyncGotenbergClient
from gotenberg_client._errors import HttpStatusError
from gotenberg_client._errors import MaxRetriesExceededError

PAYLOAD = b"in-memory-docx-bytes"


def _assert_all_closed(spy, expected_opens: int) -> None:
    handles = spy.spy_return_list
    assert len(handles) == expected_opens
    assert all(handle.closed for handle in handles)


class TestSyncRouteLifetime:
    def test_route_is_not_a_context_manager(self, mock_sync_client: SyncGotenbergClient):
        route = mock_sync_client.chromium.html_to_pdf()
        assert not hasattr(route, "__enter__")
        assert not hasattr(route, "__exit__")
        assert not hasattr(route, "reset")
        assert not hasattr(route, "close")

    def test_file_handle_closed_after_success(
        self,
        mock_sync_client: SyncGotenbergClient,
        basic_html_file: Path,
        httpx_mock: HTTPXMock,
        mocker: MockerFixture,
    ):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.OK, headers={"Content-Type": "application/pdf"})
        spy = mocker.spy(Path, "open")

        response = mock_sync_client.chromium.html_to_pdf().index(basic_html_file).run()

        assert response.status_code == HTTPStatus.OK
        _assert_all_closed(spy, 1)

    def test_file_handle_closed_after_4xx(
        self,
        mock_sync_client: SyncGotenbergClient,
        basic_html_file: Path,
        httpx_mock: HTTPXMock,
        mocker: MockerFixture,
    ):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.BAD_REQUEST)
        spy = mocker.spy(Path, "open")

        with pytest.raises(HttpStatusError):
            mock_sync_client.chromium.html_to_pdf().index(basic_html_file).run_with_retry(initial_retry_wait=0)

        _assert_all_closed(spy, 1)

    def test_file_handle_closed_after_exhausted_retries(
        self,
        mock_sync_client: SyncGotenbergClient,
        basic_html_file: Path,
        httpx_mock: HTTPXMock,
        mocker: MockerFixture,
    ):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.SERVICE_UNAVAILABLE, is_reusable=True)
        spy = mocker.spy(Path, "open")

        with pytest.raises(MaxRetriesExceededError):
            mock_sync_client.chromium.html_to_pdf().index(basic_html_file).run_with_retry(
                max_retry_count=3,
                initial_retry_wait=0,
            )

        # Each attempt re-opens the path input
        _assert_all_closed(spy, 3)

    def test_in_memory_bytes_resent_on_retry(
        self,
        mock_sync_client: SyncGotenbergClient,
        httpx_mock: HTTPXMock,
    ):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.SERVICE_UNAVAILABLE)
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.OK, headers={"Content-Type": "application/pdf"})

        response = (
            mock_sync_client.libre_office.to_pdf()
            .convert_in_memory_file(BytesIO(PAYLOAD), name="a.docx")
            .run_with_retry(initial_retry_wait=0)
        )

        assert response.status_code == HTTPStatus.OK
        requests = httpx_mock.get_requests()
        assert len(requests) == 2
        assert PAYLOAD in requests[1].content


@pytest.mark.async_route
class TestAsyncRouteLifetime:
    async def test_route_is_not_a_context_manager(self, mock_async_client: AsyncGotenbergClient):
        route = mock_async_client.chromium.html_to_pdf()
        assert not hasattr(route, "__aenter__")
        assert not hasattr(route, "__aexit__")
        assert not hasattr(route, "reset")
        assert not hasattr(route, "close")

    async def test_file_handle_closed_after_success(
        self,
        mock_async_client: AsyncGotenbergClient,
        basic_html_file: Path,
        httpx_mock: HTTPXMock,
        mocker: MockerFixture,
    ):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.OK, headers={"Content-Type": "application/pdf"})
        spy = mocker.spy(Path, "open")

        response = await mock_async_client.chromium.html_to_pdf().index(basic_html_file).run()

        assert response.status_code == HTTPStatus.OK
        _assert_all_closed(spy, 1)

    async def test_file_handle_closed_after_4xx(
        self,
        mock_async_client: AsyncGotenbergClient,
        basic_html_file: Path,
        httpx_mock: HTTPXMock,
        mocker: MockerFixture,
    ):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.BAD_REQUEST)
        spy = mocker.spy(Path, "open")

        with pytest.raises(HttpStatusError):
            await mock_async_client.chromium.html_to_pdf().index(basic_html_file).run_with_retry(initial_retry_wait=0)

        _assert_all_closed(spy, 1)

    async def test_file_handle_closed_after_exhausted_retries(
        self,
        mock_async_client: AsyncGotenbergClient,
        basic_html_file: Path,
        httpx_mock: HTTPXMock,
        mocker: MockerFixture,
    ):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.SERVICE_UNAVAILABLE, is_reusable=True)
        spy = mocker.spy(Path, "open")

        with pytest.raises(MaxRetriesExceededError):
            await (
                mock_async_client.chromium.html_to_pdf()
                .index(basic_html_file)
                .run_with_retry(
                    max_retry_count=3,
                    initial_retry_wait=0,
                )
            )

        # Each attempt re-opens the path input
        _assert_all_closed(spy, 3)

    async def test_in_memory_bytes_resent_on_retry(
        self,
        mock_async_client: AsyncGotenbergClient,
        httpx_mock: HTTPXMock,
    ):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.SERVICE_UNAVAILABLE)
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.OK, headers={"Content-Type": "application/pdf"})

        response = (
            await mock_async_client.libre_office.to_pdf()
            .convert_in_memory_file(BytesIO(PAYLOAD), name="a.docx")
            .run_with_retry(initial_retry_wait=0)
        )

        assert response.status_code == HTTPStatus.OK
        requests = httpx_mock.get_requests()
        assert len(requests) == 2
        assert PAYLOAD in requests[1].content
