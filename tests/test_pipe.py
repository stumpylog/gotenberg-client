# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
import inspect
import re
from collections.abc import Callable
from http import HTTPStatus
from io import BytesIO
from pathlib import Path
from typing import Any

import pikepdf
import pytest
from pytest_httpx import HTTPXMock
from pytest_mock import MockerFixture

from gotenberg_client import AsyncGotenbergClient
from gotenberg_client import GotenbergClient
from gotenberg_client import SyncGotenbergClient
from gotenberg_client._errors import HttpStatusError
from gotenberg_client._errors import WrongResponseKindError
from gotenberg_client.options import DownloadFromUrl
from gotenberg_client.responses import GotenbergResponse
from gotenberg_client.stages import Attach
from gotenberg_client.stages import Insert
from gotenberg_client.stages import Merge
from gotenberg_client.stages import Render
from gotenberg_client.stages import Split
from tests.utils import extract_text
from tests.utils import verify_stream_contains

PDF_HEADERS = {"Content-Type": "application/pdf"}
PAYLOAD = b"%PDF-1.4 not really"


async def _run(route: Any, method: str = "run", **kwargs: Any) -> GotenbergResponse:
    """Runs a sync or async route the same way."""
    result = getattr(route, method)(**kwargs)
    if inspect.isawaitable(result):
        return await result
    return result


def _file_parts(request) -> list[tuple[str, str]]:
    """Every (form field name, filename) pair of the multipart body, as sent on the wire."""
    boundary = request.headers["Content-Type"].split("boundary=")[1]
    pairs = []
    for part in request.content.split(f"--{boundary}".encode()):
        match = re.search(rb'name="([^"]*)"; filename="([^"]*)"', part.split(b"\r\n\r\n", 1)[0])
        if match:
            pairs.append((match.group(1).decode(), match.group(2).decode()))
    return pairs


@pytest.fixture(params=["sync", "async"])
def pdf_api(request, mock_sync_client: SyncGotenbergClient, mock_async_client: AsyncGotenbergClient):
    """The `.pdf` group of a mock sync or async client, neither of which starts Docker."""
    return (mock_sync_client if request.param == "sync" else mock_async_client).pdf


class TestPipeMocked:
    async def test_names_pass_through_unchanged(self, pdf_api, httpx_mock: HTTPXMock, sample_directory: Path):
        httpx_mock.add_response(method="POST", headers=PDF_HEADERS)

        route = pdf_api.pipe()
        route.add_file(sample_directory / "sample1.pdf")  # path's own name
        route.add_file(sample_directory / "z_first_merge.pdf", name="1-first.pdf")
        route.add_file(PAYLOAD, name="2-bytes.pdf")
        route.add_file(BytesIO(PAYLOAD), name="3-stream.pdf")
        await _run(route.add_stage(Merge()))

        request = httpx_mock.get_request()
        assert str(request.url).endswith("/forms/pdf/pipe")
        # Exactly what the caller gave, in the order given, with nothing prefixed or reordered
        assert _file_parts(request) == [
            ("sample1.pdf", "sample1.pdf"),
            ("1-first.pdf", "1-first.pdf"),
            ("2-bytes.pdf", "2-bytes.pdf"),
            ("3-stream.pdf", "3-stream.pdf"),
        ]

    async def test_non_ascii_name_uploaded(self, pdf_api, httpx_mock: HTTPXMock, sample_directory: Path):
        httpx_mock.add_response(method="POST", headers=PDF_HEADERS)

        route = pdf_api.pipe().add_file(sample_directory / "sample1.pdf", name="résumé-日本.pdf")
        await _run(route.add_stage(Merge()))

        request = httpx_mock.get_request()
        # httpx sends the UTF-8 bytes of the name in the field name and the filename
        assert _file_parts(request) == [("résumé-日本.pdf", "résumé-日本.pdf")]

    async def test_duplicate_input_names_raise(self, pdf_api, sample_directory: Path):
        route = pdf_api.pipe().add_file(sample_directory / "sample1.pdf")

        with pytest.raises(ValueError, match=r"sample1\.pdf.*already"):
            route.add_file(sample_directory / "sample1.pdf")
        with pytest.raises(ValueError, match="already"):
            route.add_file(PAYLOAD, name="sample1.pdf")
        # The in-memory namespace is checked too
        route.add_file(PAYLOAD, name="mem.pdf")
        with pytest.raises(ValueError, match="already"):
            route.add_file(sample_directory / "z_first_merge.pdf", name="mem.pdf")

    async def test_duplicate_basenames_in_add_files_raise(self, pdf_api, tmp_path: Path, sample_directory: Path):
        (tmp_path / "a").mkdir()
        (tmp_path / "b").mkdir()
        one = tmp_path / "a" / "x.pdf"
        two = tmp_path / "b" / "x.pdf"
        one.write_bytes((sample_directory / "sample1.pdf").read_bytes())
        two.write_bytes((sample_directory / "sample1.pdf").read_bytes())

        with pytest.raises(ValueError, match="already"):
            pdf_api.pipe().add_files([one, two])

    @pytest.mark.parametrize("source", [PAYLOAD, BytesIO(PAYLOAD)], ids=["bytes", "binaryio"])
    async def test_bytes_source_requires_name(self, pdf_api, source):
        with pytest.raises(ValueError, match="name is required"):
            pdf_api.pipe().add_file(source)

    @pytest.mark.parametrize("name", ["", " ", "\t\n"])
    async def test_empty_name_rejected(self, pdf_api, name: str):
        with pytest.raises(ValueError, match="must not be empty"):
            pdf_api.pipe().add_file(PAYLOAD, name=name)

    @pytest.mark.parametrize("name", ["a/x.pdf", "../x.pdf", "a\\x.pdf", "/x.pdf", "x.pdf/", ".", ".."])
    async def test_path_like_name_rejected(self, pdf_api, name: str, sample_directory: Path):
        # The server keeps only the base name of an upload, so a/x.pdf and b/x.pdf would both arrive as x.pdf
        with pytest.raises(ValueError, match="not a plain file name"):
            pdf_api.pipe().add_file(PAYLOAD, name=name)
        with pytest.raises(ValueError, match="not a plain file name"):
            pdf_api.pipe().add_file(sample_directory / "sample1.pdf", name=name)

    @pytest.mark.parametrize("name", ["stage-1-a.pdf", "stage-12-x", "stage-0-.pdf"])
    async def test_stage_upload_name_rejected(self, pdf_api, name: str, sample_directory: Path):
        with pytest.raises(ValueError, match="stage"):
            pdf_api.pipe().add_file(PAYLOAD, name=name)
        with pytest.raises(ValueError, match="stage"):
            pdf_api.pipe().add_file(sample_directory / "sample1.pdf", name=name)

    @pytest.mark.parametrize("name", ["stage-a.pdf", "stage-1.pdf", "mystage-1-a.pdf", "stage--1-a.pdf"])
    async def test_other_stage_like_names_allowed(self, pdf_api, name: str):
        pdf_api.pipe().add_file(PAYLOAD, name=name)

    @pytest.mark.parametrize("method", ["run", "run_with_retry"])
    async def test_no_stages_raises_before_sending(
        self,
        pdf_api,
        httpx_mock: HTTPXMock,
        sample_directory: Path,
        method: str,
    ):
        route = pdf_api.pipe().add_file(sample_directory / "sample1.pdf")

        with pytest.raises(ValueError, match="at least one stage"):
            await _run(route, method)

        assert httpx_mock.get_requests() == []

    async def test_stages_and_files_in_one_request(self, pdf_api, httpx_mock: HTTPXMock, sample_directory: Path):
        httpx_mock.add_response(method="POST", headers=PDF_HEADERS)

        route = pdf_api.pipe().add_files([sample_directory / "sample1.pdf", sample_directory / "z_first_merge.pdf"])
        await _run(route.add_stages([Merge(), Split(every=1)]))

        request = httpx_mock.get_request()
        verify_stream_contains(request, "stages", '[{"op": "merge"}, {"op": "split", "every": 1}]')
        assert _file_parts(request) == [("sample1.pdf", "sample1.pdf"), ("z_first_merge.pdf", "z_first_merge.pdf")]

    async def test_stage_files_coexist_with_inputs(self, pdf_api, httpx_mock: HTTPXMock, sample_directory: Path):
        httpx_mock.add_response(method="POST", headers=PDF_HEADERS)

        # The attachment and the inserted PDF share names with the inputs, the stage prefix keeps them apart
        route = (
            pdf_api.pipe()
            .add_file(sample_directory / "sample1.pdf")
            .add_file(sample_directory / "z_first_merge.pdf")
            .add_stage(Insert(sample_directory / "sample1.pdf", at=1))
            .add_stage(Attach(sample_directory / "z_first_merge.pdf"))
        )
        await _run(route)

        request = httpx_mock.get_request()
        names = [pair[0] for pair in _file_parts(request)]
        assert names == ["sample1.pdf", "z_first_merge.pdf", "stage-1-sample1.pdf", "stage-2-z_first_merge.pdf"]
        assert len(set(names)) == len(names)
        verify_stream_contains(request, "stages", "stage-1-sample1.pdf")
        verify_stream_contains(request, "stages", "stage-2-z_first_merge.pdf")

    async def test_archives_and_download_from_reach_the_wire(
        self,
        pdf_api,
        httpx_mock: HTTPXMock,
        tmp_path: Path,
    ):
        httpx_mock.add_response(method="POST", headers=PDF_HEADERS)
        archive = tmp_path / "pdfs.zip"
        archive.write_bytes(b"PK\x05\x06" + bytes(18))

        route = (
            pdf_api.pipe()
            .archives([archive])
            .download_from([DownloadFromUrl(url="http://example.test/a.pdf")])
            .add_stage(Merge())
        )
        await _run(route)

        request = httpx_mock.get_request()
        assert _file_parts(request) == [("archives", "pdfs.zip")]
        verify_stream_contains(request, "downloadFrom", "http://example.test/a.pdf")

    async def test_in_memory_inputs_resent_on_retry(self, pdf_api, httpx_mock: HTTPXMock):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.SERVICE_UNAVAILABLE)
        httpx_mock.add_response(method="POST", headers=PDF_HEADERS)

        route = pdf_api.pipe().add_file(PAYLOAD, name="a.pdf").add_file(BytesIO(PAYLOAD), name="b.pdf")
        response = await _run(route.add_stage(Merge()), "run_with_retry", initial_retry_wait=0)

        assert response.status_code == HTTPStatus.OK
        requests = httpx_mock.get_requests()
        assert len(requests) == 2
        assert all(request.content.count(PAYLOAD) == 2 for request in requests)

    async def test_response_kind_follows_content_type(self, pdf_api, httpx_mock: HTTPXMock):
        httpx_mock.add_response(method="POST", headers=PDF_HEADERS, content=PAYLOAD)

        response = await _run(pdf_api.pipe().add_file(PAYLOAD, name="a.pdf").add_stage(Merge()))

        assert response.single() == PAYLOAD
        with pytest.raises(WrongResponseKindError):
            response.files()

    async def test_file_handles_closed_after_success(
        self,
        pdf_api,
        httpx_mock: HTTPXMock,
        mocker: MockerFixture,
        sample_directory: Path,
    ):
        httpx_mock.add_response(method="POST", headers=PDF_HEADERS)
        spy = mocker.spy(Path, "open")

        route = (
            pdf_api.pipe()
            .add_file(sample_directory / "sample1.pdf")
            .add_stage(Insert(sample_directory / "z_first_merge.pdf"))
        )
        await _run(route)

        # One input and one stage upload
        assert len(spy.spy_return_list) == 2
        assert all(handle.closed for handle in spy.spy_return_list)

    async def test_file_handles_closed_after_4xx(
        self,
        pdf_api,
        httpx_mock: HTTPXMock,
        mocker: MockerFixture,
        sample_directory: Path,
    ):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.BAD_REQUEST)
        spy = mocker.spy(Path, "open")

        route = (
            pdf_api.pipe()
            .add_file(sample_directory / "sample1.pdf")
            .add_stage(Attach(sample_directory / "z_first_merge.pdf"))
        )
        with pytest.raises(HttpStatusError):
            await _run(route, "run_with_retry", initial_retry_wait=0)

        assert len(spy.spy_return_list) == 2
        assert all(handle.closed for handle in spy.spy_return_list)


@pytest.fixture
def named_inputs(sample_directory: Path) -> Callable[[Any, bool], Any]:
    """Adds the two one-page PDFs ('first' and 'second') under names that order them first then second."""

    def _add(route, reverse: bool) -> Any:  # noqa: FBT001
        first = (sample_directory / "z_first_merge.pdf", "1-a.pdf")
        second = (sample_directory / "a_merge_second.pdf", "2-b.pdf")
        for path, name in (second, first) if reverse else (first, second):
            route.add_file(path, name=name)
        return route

    return _add


@pytest.mark.live
class TestPipeLive:
    def test_render_returns_zip_with_pdf_and_images(self, sync_client: GotenbergClient, sample_directory: Path):
        response = (
            sync_client.pdf.pipe().add_file(sample_directory / "sample1.pdf").add_stages([Merge(), Render()]).run()
        )

        members = response.files()
        assert sorted(name.rsplit(".", 1)[-1] for name in members) == ["pdf", "png", "png", "png"]
        with pytest.raises(WrongResponseKindError):
            response.single()

    @pytest.mark.parametrize("reverse", [False, True], ids=["in-order", "uploaded-reversed"])
    def test_merge_two_pdfs_returns_single(
        self,
        sync_client: GotenbergClient,
        named_inputs,
        tmp_path: Path,
        reverse: bool,  # noqa: FBT001
    ):
        response = named_inputs(sync_client.pdf.pipe(), reverse).add_stage(Merge()).run()

        merged = tmp_path / "merged.pdf"
        merged.write_bytes(response.single())
        assert extract_text(merged) == ["first PDF to be merged.", "second PDF to be merged."]
        with pytest.raises(WrongResponseKindError):
            response.files()

    def test_split_returns_zip_and_files_works(self, sync_client: GotenbergClient, sample_directory: Path):
        response = sync_client.pdf.pipe().add_file(sample_directory / "sample1.pdf").add_stage(Split(every=1)).run()

        members = response.files()
        assert len(members) == 3
        for data in members.values():
            with pikepdf.open(BytesIO(data)) as pdf:
                assert len(pdf.pages) == 1

    def test_single_on_split_raises_wrong_kind(self, sync_client: GotenbergClient, sample_directory: Path):
        response = sync_client.pdf.pipe().add_file(sample_directory / "sample1.pdf").add_stage(Split(every=1)).run()

        with pytest.raises(WrongResponseKindError):
            response.single()

    def test_non_ascii_name_merges(self, sync_client: GotenbergClient, sample_directory: Path):
        response = (
            sync_client.pdf.pipe()
            .add_file(sample_directory / "z_first_merge.pdf", name="1-résumé.pdf")
            .add_file(sample_directory / "a_merge_second.pdf", name="2-日本.pdf")
            .add_stage(Merge())
            .run()
        )

        assert response.filename == "1-résumé.pdf"
        with pikepdf.open(BytesIO(response.single())) as pdf:
            assert len(pdf.pages) == 2


@pytest.mark.live
@pytest.mark.async_route
class TestPipeLiveAsync:
    async def test_render_returns_zip_with_pdf_and_images(
        self,
        async_client: AsyncGotenbergClient,
        sample_directory: Path,
    ):
        response = await (
            async_client.pdf.pipe().add_file(sample_directory / "sample1.pdf").add_stages([Merge(), Render()]).run()
        )

        members = response.files()
        assert sorted(name.rsplit(".", 1)[-1] for name in members) == ["pdf", "png", "png", "png"]
        with pytest.raises(WrongResponseKindError):
            response.single()

    @pytest.mark.parametrize("reverse", [False, True], ids=["in-order", "uploaded-reversed"])
    async def test_merge_two_pdfs_returns_single(
        self,
        async_client: AsyncGotenbergClient,
        named_inputs,
        tmp_path: Path,
        reverse: bool,  # noqa: FBT001
    ):
        response = await named_inputs(async_client.pdf.pipe(), reverse).add_stage(Merge()).run()

        merged = tmp_path / "merged.pdf"
        merged.write_bytes(response.single())
        assert extract_text(merged) == ["first PDF to be merged.", "second PDF to be merged."]

    async def test_split_returns_zip_and_files_works(self, async_client: AsyncGotenbergClient, sample_directory: Path):
        route = async_client.pdf.pipe().add_file(sample_directory / "sample1.pdf").add_stage(Split(every=1))
        response = await route.run()

        assert len(response.files()) == 3

    async def test_single_on_split_raises_wrong_kind(self, async_client: AsyncGotenbergClient, sample_directory: Path):
        route = async_client.pdf.pipe().add_file(sample_directory / "sample1.pdf").add_stage(Split(every=1))
        response = await route.run()

        with pytest.raises(WrongResponseKindError):
            response.single()

    async def test_non_ascii_name_merges(self, async_client: AsyncGotenbergClient, sample_directory: Path):
        response = await (
            async_client.pdf.pipe()
            .add_file(sample_directory / "z_first_merge.pdf", name="1-résumé.pdf")
            .add_file(sample_directory / "a_merge_second.pdf", name="2-日本.pdf")
            .add_stage(Merge())
            .run()
        )

        assert response.filename == "1-résumé.pdf"
