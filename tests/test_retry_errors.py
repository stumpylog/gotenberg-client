# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
"""
What `run()` and `run_with_retry()` raise: the server's message on HTTP errors, local build errors unchanged and
without a retry, and the last transport error once every attempt failed.
"""

import inspect
from http import HTTPStatus
from pathlib import Path
from typing import Any

import httpx
import pytest
from pytest_httpx import HTTPXMock
from pytest_mock import MockerFixture

from gotenberg_client import AsyncGotenbergClient
from gotenberg_client import SyncGotenbergClient
from gotenberg_client._errors import HttpStatusError
from gotenberg_client._errors import MaxRetriesExceededError
from gotenberg_client.responses import GotenbergResponse
from gotenberg_client.stages import Attach
from gotenberg_client.stages import JsonValue
from gotenberg_client.stages import Merge
from gotenberg_client.stages import StageFiles

PDF_HEADERS = {"Content-Type": "application/pdf"}
BAD_ORDER = "Invalid form data: form field 'stages' is invalid: stage 1: \"decrypt\" must be the first stage"


async def _run(route: Any, method: str = "run", **kwargs: Any) -> GotenbergResponse:
    """Runs a sync or async route the same way."""
    result = getattr(route, method)(**kwargs)
    if inspect.isawaitable(result):
        return await result
    return result


@pytest.fixture(params=["sync", "async"])
def client(request, mock_sync_client: SyncGotenbergClient, mock_async_client: AsyncGotenbergClient) -> Any:
    """A mock sync or async client, neither of which starts Docker."""
    return mock_sync_client if request.param == "sync" else mock_async_client


@pytest.fixture
def sleeps(mocker: MockerFixture) -> tuple[Any, Any]:
    """Patches out both the sync and the async sleep of the retry loop, returning (sync mock, async mock)."""
    return (
        mocker.patch("gotenberg_client._base.routes.sleep"),
        mocker.patch("gotenberg_client._base.routes.async_sleep", new_callable=mocker.AsyncMock),
    )


def _sleep_calls(sleeps: tuple[Any, Any]) -> list[float]:
    sync_sleep, async_sleep = sleeps
    return [call.args[0] for call in (*sync_sleep.call_args_list, *async_sleep.call_args_list)]


class _ExplodingStage:
    """A user stage that adds a file and then fails."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:
        files.add(self.path)
        msg = "the stage broke"
        raise RuntimeError(msg)


def _pipe(client: Any, sample_directory: Path) -> Any:
    return client.pdf.pipe().add_file(sample_directory / "sample1.pdf").add_stage(Merge())


class TestHttpStatusMessage:
    @pytest.mark.parametrize("method", ["run", "run_with_retry"])
    async def test_bad_stage_order_message(
        self,
        client: Any,
        httpx_mock: HTTPXMock,
        sample_directory: Path,
        sleeps,
        method: str,
    ):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.BAD_REQUEST, text=BAD_ORDER)

        kwargs = {"initial_retry_wait": 0} if method == "run_with_retry" else {}
        with pytest.raises(HttpStatusError, match='"decrypt" must be the first stage') as exc_info:
            await _run(_pipe(client, sample_directory), method, **kwargs)

        assert str(exc_info.value) == f"Gotenberg answered 400: {BAD_ORDER}"
        assert exc_info.value.response.status_code == HTTPStatus.BAD_REQUEST
        assert len(httpx_mock.get_requests()) == 1
        assert _sleep_calls(sleeps) == []

    async def test_read_route_message(self, client: Any, httpx_mock: HTTPXMock, sample_directory: Path):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.BAD_REQUEST, text="no webhooks here")

        with pytest.raises(HttpStatusError, match=r"^Gotenberg answered 400: no webhooks here$"):
            await _run(client.pdf.info().add_file(sample_directory / "sample1.pdf"))

    @pytest.mark.parametrize(
        ("body", "expected"),
        [
            pytest.param(b"", "Gotenberg answered 400 with an empty body", id="empty"),
            pytest.param(b"  \n ", "Gotenberg answered 400 with an empty body", id="whitespace"),
            pytest.param(b"bad \xff\xfe byte", "Gotenberg answered 400: bad �� byte", id="not-utf8"),
        ],
    )
    async def test_odd_bodies(
        self,
        client: Any,
        httpx_mock: HTTPXMock,
        sample_directory: Path,
        body: bytes,
        expected: str,
    ):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.BAD_REQUEST, content=body)

        with pytest.raises(HttpStatusError) as exc_info:
            await _run(_pipe(client, sample_directory))

        assert str(exc_info.value) == expected

    async def test_long_body_truncated(self, client: Any, httpx_mock: HTTPXMock, sample_directory: Path):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.BAD_REQUEST, text="x" * 5000)

        with pytest.raises(HttpStatusError) as exc_info:
            await _run(_pipe(client, sample_directory))

        message = str(exc_info.value)
        assert message == "Gotenberg answered 400: " + "x" * 1000 + " [truncated]"
        assert len(exc_info.value.response.content) == 5000

    @pytest.mark.usefixtures("sleeps")
    async def test_exhausted_5xx_message(
        self,
        client: Any,
        httpx_mock: HTTPXMock,
        sample_directory: Path,
    ):
        httpx_mock.add_response(
            method="POST",
            status_code=HTTPStatus.SERVICE_UNAVAILABLE,
            text="Service Unavailable: Chromium is restarting",
            is_reusable=True,
        )

        with pytest.raises(MaxRetriesExceededError) as exc_info:
            await _run(_pipe(client, sample_directory), "run_with_retry", max_retry_count=2, initial_retry_wait=0)

        assert str(exc_info.value) == (
            "Gave up after 2 attempts, Gotenberg answered 503: Service Unavailable: Chromium is restarting"
        )
        assert exc_info.value.attempts == 2
        assert exc_info.value.response.status_code == HTTPStatus.SERVICE_UNAVAILABLE
        assert isinstance(exc_info.value.__cause__, HttpStatusError)
        assert len(httpx_mock.get_requests()) == 2

    @pytest.mark.usefixtures("sleeps")
    def test_retry_log_line_has_the_message(
        self,
        mock_sync_client: SyncGotenbergClient,
        httpx_mock: HTTPXMock,
        sample_directory: Path,
        caplog: pytest.LogCaptureFixture,
    ):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.SERVICE_UNAVAILABLE, text="busy")
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.OK, headers=PDF_HEADERS)

        _pipe(mock_sync_client, sample_directory).run_with_retry(initial_retry_wait=0)

        assert "Gotenberg answered 503: busy" in caplog.text


class TestRetryErrors:
    async def test_missing_path_raises_without_request_or_sleep(
        self,
        client: Any,
        httpx_mock: HTTPXMock,
        tmp_path: Path,
        sleeps,
    ):
        route = client.pdf.pipe().add_file(tmp_path / "missing.pdf").add_stage(Merge())

        with pytest.raises(FileNotFoundError):
            await _run(route, "run_with_retry")

        assert httpx_mock.get_requests() == []
        assert _sleep_calls(sleeps) == []

    async def test_failing_stage_raises_without_request_and_closes_handles(
        self,
        client: Any,
        httpx_mock: HTTPXMock,
        mocker: MockerFixture,
        sample_directory: Path,
        sleeps,
    ):
        spy = mocker.spy(Path, "open")
        route = (
            client.pdf.pipe()
            .add_file(sample_directory / "sample1.pdf")
            .add_stage(_ExplodingStage(sample_directory / "z_first_merge.pdf"))
        )

        with pytest.raises(RuntimeError, match="the stage broke"):
            await _run(route, "run_with_retry", initial_retry_wait=0)

        assert httpx_mock.get_requests() == []
        assert _sleep_calls(sleeps) == []
        # The input and the file the stage added were both opened before it raised, and both are closed
        assert len(spy.spy_return_list) == 2
        assert all(handle.closed for handle in spy.spy_return_list)

    async def test_transport_error_exhausted_raises_the_last_one(
        self,
        client: Any,
        httpx_mock: HTTPXMock,
        mocker: MockerFixture,
        sample_directory: Path,
        sleeps,
    ):
        for attempt in range(3):
            httpx_mock.add_exception(httpx.ConnectError(f"boom {attempt}"))
        spy = mocker.spy(Path, "open")

        with pytest.raises(httpx.ConnectError, match=r"^boom 2$"):
            await _run(
                _pipe(client, sample_directory),
                "run_with_retry",
                max_retry_count=3,
                initial_retry_wait=1,
                retry_scale=2,
            )

        assert len(httpx_mock.get_requests()) == 3
        assert _sleep_calls(sleeps) == [1, 2]
        assert len(spy.spy_return_list) == 3
        assert all(handle.closed for handle in spy.spy_return_list)

    @pytest.mark.usefixtures("sleeps")
    async def test_transport_error_then_success(
        self,
        client: Any,
        httpx_mock: HTTPXMock,
        sample_directory: Path,
    ):
        httpx_mock.add_exception(httpx.ConnectTimeout("slow"))
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.OK, headers=PDF_HEADERS, content=b"%PDF")

        response = await _run(_pipe(client, sample_directory), "run_with_retry", initial_retry_wait=0)

        assert response.status_code == HTTPStatus.OK
        assert len(httpx_mock.get_requests()) == 2

    async def test_transport_error_without_retry_is_unchanged(
        self,
        client: Any,
        httpx_mock: HTTPXMock,
        sample_directory: Path,
    ):
        httpx_mock.add_exception(httpx.ConnectError("refused"))

        with pytest.raises(httpx.ConnectError, match="refused"):
            await _run(_pipe(client, sample_directory))

    async def test_exhausted_5xx_sleeps_between_attempts_only(
        self,
        client: Any,
        httpx_mock: HTTPXMock,
        sample_directory: Path,
        sleeps,
    ):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.SERVICE_UNAVAILABLE, is_reusable=True)

        with pytest.raises(MaxRetriesExceededError):
            await _run(_pipe(client, sample_directory), "run_with_retry")

        assert len(httpx_mock.get_requests()) == 5
        assert _sleep_calls(sleeps) == [5.0, 10.0, 20.0, 40.0]

    @pytest.mark.usefixtures("sleeps")
    async def test_attach_stage_mid_attempt_failure_closes_handles(
        self,
        client: Any,
        httpx_mock: HTTPXMock,
        mocker: MockerFixture,
        sample_directory: Path,
        tmp_path: Path,
    ):
        spy = mocker.spy(Path, "open")
        route = (
            client.pdf.pipe()
            .add_file(sample_directory / "sample1.pdf")
            .add_stage(Attach(sample_directory / "z_first_merge.pdf"))
            .add_stage(Attach(tmp_path / "missing.pdf"))
        )

        with pytest.raises(FileNotFoundError):
            await _run(route, "run_with_retry", initial_retry_wait=0)

        assert httpx_mock.get_requests() == []
        # The input and the first attachment opened before the missing one raised
        handles = [handle for handle in spy.spy_return_list if handle is not None]
        assert len(handles) == 2
        assert all(handle.closed for handle in handles)

    @pytest.mark.parametrize("count", [0, -1])
    async def test_max_retry_count_below_one_rejected(
        self,
        client: Any,
        httpx_mock: HTTPXMock,
        sample_directory: Path,
        count: int,
    ):
        with pytest.raises(ValueError, match="max_retry_count must be at least 1"):
            await _run(_pipe(client, sample_directory), "run_with_retry", max_retry_count=count)

        assert httpx_mock.get_requests() == []
