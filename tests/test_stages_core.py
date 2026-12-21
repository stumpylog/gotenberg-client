# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
import io
import json
from collections.abc import Sequence
from dataclasses import dataclass
from dataclasses import field
from pathlib import Path
from typing import BinaryIO

import pytest
from pytest_httpx import HTTPXMock
from pytest_mock import MockerFixture

from gotenberg_client import AsyncGotenbergClient
from gotenberg_client import SyncGotenbergClient
from gotenberg_client._base.routes import AsyncBaseRoute
from gotenberg_client._base.routes import StagesMixin
from gotenberg_client._base.routes import SyncBaseRoute
from gotenberg_client._http_backends._protocols import AsyncClientProtocol
from gotenberg_client._http_backends._protocols import SyncClientProtocol
from gotenberg_client.stages import JsonValue
from gotenberg_client.stages import Stage
from gotenberg_client.stages import StageFiles
from tests.utils import verify_stream_contains

ROUTE_URL = "/forms/pdf/pipe"


class SyncStageRoute(StagesMixin[SyncClientProtocol], SyncBaseRoute):
    pass


class AsyncStageRoute(StagesMixin[AsyncClientProtocol], AsyncBaseRoute):
    pass


@dataclass
class DummyStage:
    """A stage that does not inherit from anything, proving the Protocol is structural."""

    op: str
    sources: Sequence[Path | bytes | BinaryIO] = ()
    calls: list[list[str]] = field(default_factory=list)

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:
        names = [files.add(source) for source in self.sources]
        self.calls.append(names)
        result: dict[str, JsonValue] = {"op": self.op}
        if names:
            result["sources"] = list(names)
        return result


def make_sync_route(client: SyncGotenbergClient) -> SyncStageRoute:
    return SyncStageRoute(client._client, ROUTE_URL, client._log)


def make_async_route(client: AsyncGotenbergClient) -> AsyncStageRoute:
    return AsyncStageRoute(client._client, ROUTE_URL, client._log)


def sent_stages(httpx_mock: HTTPXMock) -> list[dict[str, JsonValue]]:
    request = httpx_mock.get_request()
    assert request is not None
    boundary = request.headers["Content-Type"].split("boundary=")[1]
    for part in request.content.split(f"--{boundary}".encode()):
        if b'name="stages"' in part:
            return json.loads(part.split(b"\r\n\r\n", 1)[1].rstrip(b"\r\n"))
    pytest.fail("No stages field in the request")


def upload_part_names(request) -> list[str]:
    boundary = request.headers["Content-Type"].split("boundary=")[1]
    names = []
    for part in request.content.split(f"--{boundary}".encode()):
        if b"filename=" in part:
            header = part.split(b"\r\n\r\n", 1)[0].decode()
            names.append(header.split('name="', 1)[1].split('"', 1)[0])
    return names


def test_dummy_stage_satisfies_protocol() -> None:
    stage: Stage = DummyStage("merge")
    assert stage.to_stage is not None


class TestStagesMocked:
    def test_stages_serialized_in_order(
        self,
        mock_sync_client: SyncGotenbergClient,
        httpx_mock: HTTPXMock,
        tmp_path: Path,
    ) -> None:
        source = tmp_path / "input.pdf"
        source.write_bytes(b"%PDF-input")
        httpx_mock.add_response(method="POST")

        route = make_sync_route(mock_sync_client)
        route._add_file_map(source)
        route.add_stage(DummyStage("merge")).add_stages([DummyStage("rotate"), DummyStage("optimize")]).run()

        assert sent_stages(httpx_mock) == [{"op": "merge"}, {"op": "rotate"}, {"op": "optimize"}]

    @pytest.mark.parametrize("use_empty_add_stages", [True, False])
    def test_no_stages_field_when_empty(
        self,
        mock_sync_client: SyncGotenbergClient,
        httpx_mock: HTTPXMock,
        *,
        use_empty_add_stages: bool,
    ) -> None:
        httpx_mock.add_response(method="POST")

        route = make_sync_route(mock_sync_client)
        if use_empty_add_stages:
            route.add_stages([])
        route.run()

        request = httpx_mock.get_request()
        assert request is not None
        assert b'name="stages"' not in request.content

    def test_stages_without_any_upload_are_sent_as_multipart(
        self,
        mock_sync_client: SyncGotenbergClient,
        httpx_mock: HTTPXMock,
    ) -> None:
        httpx_mock.add_response(method="POST")

        make_sync_route(mock_sync_client).add_stage(DummyStage("flatten-form")).run()

        request = httpx_mock.get_request()
        assert request is not None
        assert request.headers["Content-Type"].startswith("multipart/form-data")
        assert sent_stages(httpx_mock) == [{"op": "flatten-form"}]

    def test_stage_file_uploaded_with_unique_name_in_json(
        self,
        mock_sync_client: SyncGotenbergClient,
        httpx_mock: HTTPXMock,
        tmp_path: Path,
    ) -> None:
        annex = tmp_path / "annex.pdf"
        annex.write_bytes(b"%PDF-annex")
        httpx_mock.add_response(method="POST")

        make_sync_route(mock_sync_client).add_stage(DummyStage("insert", [annex])).run()

        assert sent_stages(httpx_mock) == [{"op": "insert", "sources": ["stage-1-annex.pdf"]}]
        request = httpx_mock.get_request()
        verify_stream_contains(request, "stage-1-annex.pdf", "%PDF-annex")
        assert b'filename="stage-1-annex.pdf"' in request.content

    def test_two_files_same_basename_get_distinct_names(
        self,
        mock_sync_client: SyncGotenbergClient,
        httpx_mock: HTTPXMock,
        tmp_path: Path,
    ) -> None:
        first = tmp_path / "a" / "note.txt"
        second = tmp_path / "b" / "note.txt"
        for path, content in ((first, "first note"), (second, "second note")):
            path.parent.mkdir()
            path.write_text(content)
        httpx_mock.add_response(method="POST")

        make_sync_route(mock_sync_client).add_stages(
            [DummyStage("attach", [first]), DummyStage("attach", [second])],
        ).run()

        assert sent_stages(httpx_mock) == [
            {"op": "attach", "sources": ["stage-1-note.txt"]},
            {"op": "attach", "sources": ["stage-2-note.txt"]},
        ]
        request = httpx_mock.get_request()
        verify_stream_contains(request, "stage-1-note.txt", "first note")
        verify_stream_contains(request, "stage-2-note.txt", "second note")

    def test_same_file_twice_in_one_stage_gets_distinct_names(
        self,
        mock_sync_client: SyncGotenbergClient,
        httpx_mock: HTTPXMock,
        tmp_path: Path,
    ) -> None:
        image = tmp_path / "logo.png"
        image.write_bytes(b"png-bytes")
        httpx_mock.add_response(method="POST")

        make_sync_route(mock_sync_client).add_stage(DummyStage("stamp", [image, image, b"raw", b"raw"])).run()

        assert sent_stages(httpx_mock) == [
            {"op": "stamp", "sources": ["stage-1-logo.png", "stage-2-logo.png", "stage-3-file", "stage-4-file"]},
        ]
        request = httpx_mock.get_request()
        assert sorted(upload_part_names(request)) == [
            "stage-1-logo.png",
            "stage-2-logo.png",
            "stage-3-file",
            "stage-4-file",
        ]

    def test_bytes_source_uploaded(self, mock_sync_client: SyncGotenbergClient, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST")

        make_sync_route(mock_sync_client).add_stage(DummyStage("attach", [b"in memory bytes"])).run()

        assert sent_stages(httpx_mock) == [{"op": "attach", "sources": ["stage-1-file"]}]
        verify_stream_contains(httpx_mock.get_request(), "stage-1-file", "in memory bytes")

    def test_stream_source_uploaded_and_named(
        self,
        mock_sync_client: SyncGotenbergClient,
        httpx_mock: HTTPXMock,
    ) -> None:
        class NamedStage:
            def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:
                return {"op": "attach", "source": files.add(io.BytesIO(b"streamed"), name="data.xml")}

        httpx_mock.add_response(method="POST")

        make_sync_route(mock_sync_client).add_stage(NamedStage()).run()

        assert sent_stages(httpx_mock) == [{"op": "attach", "source": "stage-1-data.xml"}]
        verify_stream_contains(httpx_mock.get_request(), "stage-1-data.xml", "streamed")

    @pytest.mark.parametrize("name", ["dir/data.xml", "dir\\data.xml"])
    def test_stage_name_with_path_separator_rejected(
        self,
        mock_sync_client: SyncGotenbergClient,
        httpx_mock: HTTPXMock,
        name: str,
    ) -> None:
        class NamedStage:
            def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:
                return {"op": "attach", "source": files.add(io.BytesIO(b"streamed"), name=name)}

        with pytest.raises(ValueError, match="not a plain file name"):
            make_sync_route(mock_sync_client).add_stage(NamedStage()).run()

        assert httpx_mock.get_requests() == []

    def test_stage_files_closed_after_run(
        self,
        mock_sync_client: SyncGotenbergClient,
        httpx_mock: HTTPXMock,
        mocker: MockerFixture,
        tmp_path: Path,
    ) -> None:
        annex = tmp_path / "annex.pdf"
        annex.write_bytes(b"%PDF-annex")
        httpx_mock.add_response(method="POST")
        open_spy = mocker.spy(Path, "open")

        make_sync_route(mock_sync_client).add_stage(DummyStage("insert", [annex])).run()

        assert open_spy.call_count == 1
        assert open_spy.spy_return.closed

    def test_retry_reruns_stages_with_stable_names_and_reopens_files(
        self,
        mock_sync_client: SyncGotenbergClient,
        httpx_mock: HTTPXMock,
        mocker: MockerFixture,
        tmp_path: Path,
    ) -> None:
        annex = tmp_path / "annex.pdf"
        annex.write_bytes(b"%PDF-annex")
        stream = io.BytesIO(b"streamed")
        httpx_mock.add_response(method="POST", status_code=503)
        httpx_mock.add_response(method="POST")
        open_spy = mocker.spy(Path, "open")
        stage = DummyStage("insert", [annex, stream])

        make_sync_route(mock_sync_client).add_stage(stage).run_with_retry(initial_retry_wait=0, retry_scale=0)

        assert stage.calls == [["stage-1-annex.pdf", "stage-2-file"], ["stage-1-annex.pdf", "stage-2-file"]]
        requests = httpx_mock.get_requests()
        assert len(requests) == 2
        for request in requests:
            verify_stream_contains(request, "stage-1-annex.pdf", "%PDF-annex")
            verify_stream_contains(request, "stage-2-file", "streamed")
            verify_stream_contains(request, "stages", "stage-1-annex.pdf")
        assert open_spy.call_count == 2
        assert all(handle.closed for handle in open_spy.spy_return_list)

    def test_stage_files_join_route_files(
        self,
        mock_sync_client: SyncGotenbergClient,
        httpx_mock: HTTPXMock,
        tmp_path: Path,
    ) -> None:
        source = tmp_path / "input.pdf"
        source.write_bytes(b"%PDF-input")
        httpx_mock.add_response(method="POST")

        route = make_sync_route(mock_sync_client)
        route._add_file_map(source)
        route.add_stage(DummyStage("attach", [b"x"])).run()

        request = httpx_mock.get_request()
        assert sorted(upload_part_names(request)) == ["input.pdf", "stage-1-file"]
        assert route._form_data == {}


@pytest.mark.async_route
class TestStagesAsyncMocked:
    async def test_stages_and_files_sent(
        self,
        mock_async_client: AsyncGotenbergClient,
        httpx_mock: HTTPXMock,
        tmp_path: Path,
    ) -> None:
        annex = tmp_path / "annex.pdf"
        annex.write_bytes(b"%PDF-annex")
        httpx_mock.add_response(method="POST")

        await make_async_route(mock_async_client).add_stages([DummyStage("merge"), DummyStage("insert", [annex])]).run()

        assert sent_stages(httpx_mock) == [{"op": "merge"}, {"op": "insert", "sources": ["stage-1-annex.pdf"]}]
        verify_stream_contains(httpx_mock.get_request(), "stage-1-annex.pdf", "%PDF-annex")

    async def test_stages_without_any_upload_are_sent_as_multipart(
        self,
        mock_async_client: AsyncGotenbergClient,
        httpx_mock: HTTPXMock,
    ) -> None:
        httpx_mock.add_response(method="POST")

        await make_async_route(mock_async_client).add_stage(DummyStage("flatten-form")).run()

        request = httpx_mock.get_request()
        assert request is not None
        assert request.headers["Content-Type"].startswith("multipart/form-data")
        assert sent_stages(httpx_mock) == [{"op": "flatten-form"}]

    async def test_no_stages_field_when_empty(
        self,
        mock_async_client: AsyncGotenbergClient,
        httpx_mock: HTTPXMock,
    ) -> None:
        httpx_mock.add_response(method="POST")

        await make_async_route(mock_async_client).add_stages([]).run()

        request = httpx_mock.get_request()
        assert request is not None
        assert b'name="stages"' not in request.content
