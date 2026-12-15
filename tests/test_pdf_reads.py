# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
import inspect
import json
from http import HTTPStatus
from io import BytesIO
from pathlib import Path
from typing import Any

import pytest
from pytest_httpx import HTTPXMock
from pytest_mock import MockerFixture

from gotenberg_client import AsyncGotenbergClient
from gotenberg_client import GotenbergClient
from gotenberg_client import SyncGotenbergClient
from gotenberg_client._errors import BaseClientError
from gotenberg_client._errors import HttpStatusError
from gotenberg_client._errors import InvalidResponseError
from gotenberg_client._errors import MaxRetriesExceededError
from gotenberg_client.options import PdfAFormat
from gotenberg_client.options import PdfUaFormat
from gotenberg_client.stages import Attach
from gotenberg_client.stages import BookmarkEntry
from gotenberg_client.stages import SetBookmarks
from tests.utils import verify_stream_contains

PAYLOAD = b"%PDF-1.4 not really"
JSON_HEADERS = {"Content-Type": "application/json"}

INFO = {
    "pages": 3,
    "version": "1.4",
    "encrypted": False,
    "tagged": False,
    "linearized": False,
    "formFields": True,
    "signed": False,
}
VALIDATION = {
    "profile": "PDF/A-2b",
    "compliant": False,
    "violations": [
        {
            "specification": "ISO_19005_2",
            "clause": "6.1.3",
            "testNumber": 1,
            "description": "The trailer shall contain the ID keyword",
            "context": "missing ID in trailer",
            "severity": "fatal",
        },
    ],
}
METADATA = {
    "title": "T",
    "author": "Au",
    "subject": "Su",
    "keywords": "k1,k2",
    "creator": "Cr",
    "producer": "Pr",
    "creationDate": "D:20181206175006+00'00'",
    "modDate": "D:20181206175006+00'00'",
}
BOOKMARKS = [
    {"title": "A", "pageNumber": 1, "children": [{"title": "B", "pageNumber": 2}]},
    {"title": "C", "pageNumber": 3},
]
ATTACHMENTS = [
    {"name": "a.xml", "mimeType": "text/xml", "relationship": "Data"},
    {"name": "n.txt", "mimeType": "text/plain"},
]
FORM = [
    {"name": "color", "type": "combo", "value": "red", "pages": [1], "options": ["red", "blue"]},
    {"name": "multi", "type": "list", "value": ["a", "b"], "pages": [1], "options": ["a", "b"], "multiSelect": True},
    {"name": "agree", "type": "checkbox", "value": "Yes", "pages": [1]},
]

# route name -> (endpoint path, canned value for one file)
ROUTES: dict[str, tuple[str, Any]] = {
    "info": ("/forms/pdf/info", INFO),
    "validate": ("/forms/pdf/validate", VALIDATION),
    "metadata": ("/forms/pdf/metadata", METADATA),
    "bookmarks": ("/forms/pdf/bookmarks", BOOKMARKS),
    "attachments": ("/forms/pdf/attachments", ATTACHMENTS),
    "form": ("/forms/pdf/form", FORM),
}
ROUTE_NAMES = list(ROUTES)


async def _run(route: Any, method: str = "run", **kwargs: Any) -> Any:
    """Runs a sync or async route the same way."""
    result = getattr(route, method)(**kwargs)
    if inspect.isawaitable(result):
        return await result
    return result


def _make_route(pdf_api: Any, name: str) -> Any:
    """Builds a read route, giving validate the profile it requires."""
    route = getattr(pdf_api, name)()
    if name == "validate":
        route.profile(PdfAFormat.A2b)
    return route


@pytest.fixture(params=["sync", "async"])
def pdf_api(request, mock_sync_client: SyncGotenbergClient, mock_async_client: AsyncGotenbergClient):
    """The `.pdf` group of a mock sync or async client, neither of which starts Docker."""
    return (mock_sync_client if request.param == "sync" else mock_async_client).pdf


class TestPdfReadsMocked:
    @pytest.mark.parametrize("name", ROUTE_NAMES)
    async def test_parses_value_keyed_by_upload_name(self, pdf_api, httpx_mock: HTTPXMock, name: str):
        endpoint, value = ROUTES[name]
        httpx_mock.add_response(method="POST", headers=JSON_HEADERS, json={"three.pdf": value})

        result = await _run(_make_route(pdf_api, name).add_file(PAYLOAD, name="three.pdf"))

        assert result == {"three.pdf": value}
        request = httpx_mock.get_request()
        assert request.url.path == endpoint
        verify_stream_contains(request, "three.pdf", "%PDF-1.4")

    @pytest.mark.parametrize("name", ROUTE_NAMES)
    async def test_run_with_retry_parses_after_a_503(self, pdf_api, httpx_mock: HTTPXMock, name: str):
        endpoint, value = ROUTES[name]
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.SERVICE_UNAVAILABLE)
        httpx_mock.add_response(method="POST", headers=JSON_HEADERS, json={"a.pdf": value})

        route = _make_route(pdf_api, name).add_file(PAYLOAD, name="a.pdf")
        result = await _run(route, "run_with_retry", initial_retry_wait=0)

        assert result == {"a.pdf": value}
        assert [r.url.path for r in httpx_mock.get_requests()] == [endpoint, endpoint]

    @pytest.mark.parametrize("name", ["bookmarks", "attachments", "form"])
    async def test_empty_list_value(self, pdf_api, httpx_mock: HTTPXMock, name: str):
        httpx_mock.add_response(method="POST", headers=JSON_HEADERS, json={"three.pdf": []})

        result = await _run(getattr(pdf_api, name)().add_file(PAYLOAD, name="three.pdf"))

        assert result == {"three.pdf": []}

    @pytest.mark.parametrize("name", ROUTE_NAMES)
    async def test_non_ascii_name_is_the_key(self, pdf_api, httpx_mock: HTTPXMock, name: str):
        _, value = ROUTES[name]
        key = "résumé-日本.pdf"
        httpx_mock.add_response(method="POST", headers=JSON_HEADERS, content=json.dumps({key: value}).encode())

        result = await _run(_make_route(pdf_api, name).add_file(PAYLOAD, name=key))

        assert list(result) == [key]
        assert result[key] == value
        verify_stream_contains(httpx_mock.get_request(), key, "%PDF-1.4")

    @pytest.mark.parametrize("name", ROUTE_NAMES)
    async def test_several_files_are_all_keyed(self, pdf_api, httpx_mock: HTTPXMock, sample_directory: Path, name: str):
        _, value = ROUTES[name]
        httpx_mock.add_response(
            method="POST",
            headers=JSON_HEADERS,
            json={"sample1.pdf": value, "z_first_merge.pdf": value},
        )

        route = _make_route(pdf_api, name)
        route.add_files([sample_directory / "sample1.pdf", sample_directory / "z_first_merge.pdf"])
        result = await _run(route)

        assert sorted(result) == ["sample1.pdf", "z_first_merge.pdf"]

    @pytest.mark.parametrize("name", ROUTE_NAMES)
    @pytest.mark.parametrize(
        "body",
        [
            pytest.param(b"[]", id="array"),
            pytest.param(b'"text"', id="string"),
            pytest.param(b"null", id="null"),
            pytest.param(b"not json at all", id="malformed"),
            pytest.param(b"", id="empty"),
            pytest.param(b"\xff\xfe", id="not-utf8"),
            pytest.param(b'{"a.pdf": 5}', id="scalar-value"),
            pytest.param(b'{"a.pdf": null}', id="null-value"),
        ],
    )
    async def test_unexpected_body_raises_clear_error(self, pdf_api, httpx_mock: HTTPXMock, name: str, body: bytes):
        httpx_mock.add_response(method="POST", headers=JSON_HEADERS, content=body)

        with pytest.raises(InvalidResponseError, match=r"/forms/pdf/\w+"):
            await _run(_make_route(pdf_api, name).add_file(PAYLOAD, name="a.pdf"))
        assert issubclass(InvalidResponseError, BaseClientError)

    @pytest.mark.parametrize("name", ROUTE_NAMES)
    async def test_http_error_surfaces_and_closes_handles(
        self,
        pdf_api,
        httpx_mock: HTTPXMock,
        mocker: MockerFixture,
        sample_directory: Path,
        name: str,
    ):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.BAD_REQUEST, text="no")
        spy = mocker.spy(Path, "open")

        route = _make_route(pdf_api, name).add_file(sample_directory / "sample1.pdf")
        with pytest.raises(HttpStatusError):
            await _run(route)

        assert len(spy.spy_return_list) == 1
        assert all(handle.closed for handle in spy.spy_return_list)

    async def test_exhausted_retries_close_every_handle(
        self,
        pdf_api,
        httpx_mock: HTTPXMock,
        mocker: MockerFixture,
        sample_directory: Path,
    ):
        httpx_mock.add_response(method="POST", status_code=HTTPStatus.SERVICE_UNAVAILABLE, is_reusable=True)
        spy = mocker.spy(Path, "open")

        route = pdf_api.info().add_file(sample_directory / "sample1.pdf")
        with pytest.raises(MaxRetriesExceededError):
            await _run(route, "run_with_retry", max_retry_count=2, initial_retry_wait=0)

        assert len(spy.spy_return_list) == 2
        assert all(handle.closed for handle in spy.spy_return_list)

    @pytest.mark.parametrize("name", ROUTE_NAMES)
    def test_no_stages(self, pdf_api, name: str):
        route = _make_route(pdf_api, name)
        assert not hasattr(route, "add_stage")
        assert not hasattr(route, "add_stages")

    @pytest.mark.parametrize("name", ROUTE_NAMES)
    async def test_stages_never_sent(self, pdf_api, httpx_mock: HTTPXMock, name: str):
        _, value = ROUTES[name]
        httpx_mock.add_response(method="POST", headers=JSON_HEADERS, json={"a.pdf": value})

        await _run(_make_route(pdf_api, name).add_file(PAYLOAD, name="a.pdf"))

        assert b'name="stages"' not in httpx_mock.get_request().content

    @pytest.mark.parametrize("name", ROUTE_NAMES)
    def test_input_name_rules_match_the_pipe_route(self, pdf_api, name: str):
        route = _make_route(pdf_api, name)
        route.add_file(PAYLOAD, name="a.pdf")
        with pytest.raises(ValueError, match="already"):
            route.add_file(BytesIO(PAYLOAD), name="a.pdf")
        with pytest.raises(ValueError, match="name is required"):
            route.add_file(PAYLOAD)
        with pytest.raises(ValueError, match="stage"):
            route.add_file(PAYLOAD, name="stage-1-x.pdf")
        for bad in ("a/x.pdf", "a\\x.pdf", "..", "."):
            with pytest.raises(ValueError, match="not a plain file name"):
                route.add_file(PAYLOAD, name=bad)
        with pytest.raises(ValueError, match="must not be empty"):
            route.add_file(PAYLOAD, name="  ")

    @pytest.mark.parametrize("name", ROUTE_NAMES)
    async def test_password_sent(self, pdf_api, httpx_mock: HTTPXMock, name: str):
        _, value = ROUTES[name]
        httpx_mock.add_response(method="POST", headers=JSON_HEADERS, json={"a.pdf": value})

        await _run(_make_route(pdf_api, name).password("hunter2").add_file(PAYLOAD, name="a.pdf"))

        verify_stream_contains(httpx_mock.get_request(), "password", "hunter2")

    async def test_form_pages_sent(self, pdf_api, httpx_mock: HTTPXMock):
        httpx_mock.add_response(method="POST", headers=JSON_HEADERS, json={"a.pdf": []})

        await _run(pdf_api.form().pages("1-2").add_file(PAYLOAD, name="a.pdf"))

        verify_stream_contains(httpx_mock.get_request(), "pages", "1-2")


class TestValidateProfileMocked:
    async def test_requires_a_profile(self, pdf_api, httpx_mock: HTTPXMock):
        route = pdf_api.validate().add_file(PAYLOAD, name="a.pdf")
        with pytest.raises(ValueError, match="profile"):
            await _run(route)
        with pytest.raises(ValueError, match="profile"):
            await _run(route, "run_with_retry", initial_retry_wait=0)
        assert httpx_mock.get_requests() == []

    @pytest.mark.parametrize("profile", [PdfAFormat.A2b, "PDF/A-2b"], ids=["enum", "str"])
    async def test_single_profile_sent_as_text(self, pdf_api, httpx_mock: HTTPXMock, profile):
        httpx_mock.add_response(method="POST", headers=JSON_HEADERS, json={"a.pdf": VALIDATION})

        await _run(pdf_api.validate().profile(profile).add_file(PAYLOAD, name="a.pdf"))

        verify_stream_contains(httpx_mock.get_request(), "profile", "PDF/A-2b")
        assert b'"PDF/A-2b"' not in httpx_mock.get_request().content

    async def test_profile_pair_sent_as_json_array(self, pdf_api, httpx_mock: HTTPXMock):
        httpx_mock.add_response(method="POST", headers=JSON_HEADERS, json={"a.pdf": VALIDATION})

        await _run(pdf_api.validate().profile([PdfAFormat.A2b, PdfUaFormat.UA1]).add_file(PAYLOAD, name="a.pdf"))

        verify_stream_contains(httpx_mock.get_request(), "profile", '["PDF/A-2b", "PDF/UA-1"]')


@pytest.mark.live
class TestPdfReadsLive:
    @pytest.mark.parametrize("name", ROUTE_NAMES)
    def test_sync_smoke(self, sync_client: GotenbergClient, sample_directory: Path, name: str):
        route = getattr(sync_client.pdf, name)().add_file(sample_directory / "sample1.pdf")
        if name == "validate":
            route.profile(PdfAFormat.A2b)

        result = route.run()

        assert list(result) == ["sample1.pdf"]
        self._check(name, result["sample1.pdf"])

    @pytest.mark.async_route
    @pytest.mark.parametrize("name", ROUTE_NAMES)
    async def test_async_smoke(self, async_client: AsyncGotenbergClient, sample_directory: Path, name: str):
        route = getattr(async_client.pdf, name)().add_file(sample_directory / "sample1.pdf")
        if name == "validate":
            route.profile(PdfAFormat.A2b)

        result = await route.run()

        assert list(result) == ["sample1.pdf"]
        self._check(name, result["sample1.pdf"])

    @staticmethod
    def _check(name: str, value: Any) -> None:
        if name == "info":
            assert value["pages"] == 3
            assert value["encrypted"] is False
            assert value["signed"] is False
            assert set(value) == {"pages", "version", "encrypted", "tagged", "linearized", "formFields", "signed"}
        elif name == "validate":
            assert value["profile"] == "PDF/A-2b"
            assert value["compliant"] is False
            assert value["violations"]
            assert {"specification", "clause", "testNumber", "description", "context", "severity"} <= set(
                value["violations"][0],
            )
        elif name == "metadata":
            assert value["author"] == "nicoolay"
            assert set(value) <= {
                "title",
                "author",
                "subject",
                "keywords",
                "creator",
                "producer",
                "creationDate",
                "modDate",
            }
        else:
            # The sample has no bookmarks, attachments or form fields
            assert value == []

    def test_sync_attachments_and_form_and_bookmarks_with_content(self, sync_client: GotenbergClient, tmp_path: Path):
        sample = Path(__file__).parent / "samples" / "sample1.pdf"
        note = tmp_path / "note.txt"
        note.write_text("hello")
        built = (
            sync_client.pdf.pipe()
            .add_file(sample)
            .add_stages([SetBookmarks([BookmarkEntry("A", 1, [BookmarkEntry("B", 2)])]), Attach(note)])
            .run()
            .single()
        )

        bookmarks = sync_client.pdf.bookmarks().add_file(built, name="built.pdf").run()
        attachments = sync_client.pdf.attachments().add_file(built, name="built.pdf").run()

        assert bookmarks == {
            "built.pdf": [{"title": "A", "pageNumber": 1, "children": [{"title": "B", "pageNumber": 2}]}],
        }
        assert attachments == {"built.pdf": [{"name": "note.txt", "mimeType": "text/plain"}]}
