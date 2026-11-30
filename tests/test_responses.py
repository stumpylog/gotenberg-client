# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
import zipfile
from io import BytesIO
from pathlib import Path

import pytest

from gotenberg_client import CannotExtractHereError
from gotenberg_client import GotenbergResponse
from gotenberg_client import InvalidResponseError
from gotenberg_client import WrongResponseKindError

_PDF = b"%PDF-1.7\n%fake pdf\n"
_PNG = b"\x89PNG\r\n\x1a\nfake png"


def _zip_bytes(members: dict[str, bytes]) -> bytes:
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, mode="w") as zf:
        for name, data in members.items():
            zf.writestr(name, data)
    return buffer.getvalue()


def _pdf_response(headers: dict[str, str] | None = None) -> GotenbergResponse:
    return GotenbergResponse(200, {"Content-Type": "application/pdf", **(headers or {})}, _PDF)


def _zip_response(members: dict[str, bytes]) -> GotenbergResponse:
    return GotenbergResponse(200, {"Content-Type": "application/zip"}, _zip_bytes(members))


def test_single_on_pdf_returns_bytes() -> None:
    resp = _pdf_response()

    assert not resp.is_zip
    assert resp.single() == _PDF


def test_single_on_zip_raises_wrong_kind_with_file_count_in_message() -> None:
    resp = _zip_response({"a.pdf": _PDF, "b.pdf": _PDF, "c.png": _PNG})

    assert resp.is_zip
    with pytest.raises(WrongResponseKindError, match=r"\b3 files\b"):
        resp.single()


@pytest.mark.parametrize(
    "body",
    [
        pytest.param(b"", id="empty-body"),
        pytest.param(b"not a zip at all", id="garbage-bytes"),
    ],
)
def test_single_on_unreadable_zip_still_raises_wrong_kind(body: bytes) -> None:
    resp = GotenbergResponse(200, {"Content-Type": "application/zip"}, body)

    with pytest.raises(WrongResponseKindError):
        resp.single()


def test_files_on_zip_returns_name_to_bytes() -> None:
    resp = _zip_response({"three.pdf": _PDF, "three_1.png": _PNG})

    assert resp.files() == {"three.pdf": _PDF, "three_1.png": _PNG}


def test_files_on_pdf_raises() -> None:
    with pytest.raises(WrongResponseKindError):
        _pdf_response().files()


@pytest.mark.parametrize(
    "body",
    [
        pytest.param(b"", id="empty-body"),
        pytest.param(b"not a zip at all", id="garbage-bytes"),
    ],
)
def test_files_on_corrupt_zip_raises_invalid_response(body: bytes) -> None:
    resp = GotenbergResponse(200, {"Content-Type": "application/zip"}, body)

    with pytest.raises(InvalidResponseError, match="not a readable ZIP archive") as exc_info:
        resp.files()
    assert isinstance(exc_info.value.__cause__, zipfile.BadZipFile)


def test_files_with_duplicate_member_names_raises() -> None:
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, mode="w") as zf:
        zf.writestr("part.pdf", b"first")
        with pytest.warns(UserWarning, match="Duplicate name"):
            zf.writestr("part.pdf", b"second")
    resp = GotenbergResponse(200, {"Content-Type": "application/zip"}, buffer.getvalue())

    with pytest.raises(InvalidResponseError, match=r"'part\.pdf'"):
        resp.files()


@pytest.mark.parametrize(
    ("disposition", "expected"),
    [
        pytest.param(
            "attachment; filename=\"0001-r_sum_.pdf\"; filename*=UTF-8''0001-r%C3%A9sum%C3%A9.pdf",
            "0001-résumé.pdf",
            id="filename-star-wins-over-ascii-fallback",
        ),
        pytest.param(
            "attachment; filename*=UTF-8''%D0%9A%D0%B0%D1%80%D1%82%D0%B0.pdf; filename=\"_____.pdf\"",
            "Карта.pdf",
            id="filename-star-first-in-header",
        ),
        pytest.param('attachment; filename="plain.pdf"', "plain.pdf", id="quoted-ascii-only"),
        pytest.param("attachment; filename=bare.pdf", "bare.pdf", id="unquoted-ascii-only"),
        pytest.param("attachment", None, id="no-filename"),
    ],
)
def test_filename_parses_rfc6266_non_ascii(disposition: str, expected: str | None) -> None:
    resp = _pdf_response({"Content-Disposition": disposition})

    assert resp.filename == expected


def test_filename_none_without_content_disposition() -> None:
    assert _pdf_response().filename is None


@pytest.mark.parametrize(
    ("headers", "residual", "rolled_back"),
    [
        pytest.param(
            {"Gotenberg-Remediation-Residual": "0", "Gotenberg-Remediation-Rolled-Back": "0"},
            0,
            0,
            id="both-zero",
        ),
        pytest.param(
            {"Gotenberg-Remediation-Residual": "4", "Gotenberg-Remediation-Rolled-Back": "2"},
            4,
            2,
            id="both-set",
        ),
        pytest.param({}, None, None, id="absent"),
        pytest.param({"Gotenberg-Remediation-Residual": "nope"}, None, None, id="not-an-int"),
    ],
)
def test_remediation_headers_parsed_to_ints_or_none(
    headers: dict[str, str],
    residual: int | None,
    rolled_back: int | None,
) -> None:
    resp = _pdf_response(headers)

    assert resp.remediation_residual == residual
    assert resp.remediation_rolled_back == rolled_back


def test_image_content_type_is_single() -> None:
    resp = GotenbergResponse(200, {"Content-Type": "image/png"}, _PNG)

    assert not resp.is_zip
    assert resp.single() == _PNG
    with pytest.raises(WrongResponseKindError):
        resp.files()


def test_is_zip_ignores_header_case_and_parameters() -> None:
    resp = GotenbergResponse(200, {"content-type": "Application/Zip; charset=binary"}, _zip_bytes({}))

    assert resp.is_zip


def test_to_file_writes_single(tmp_path: Path) -> None:
    output = tmp_path / "out.pdf"

    _pdf_response().to_file(output)

    assert output.read_bytes() == _PDF


def test_to_file_on_zip_raises(tmp_path: Path) -> None:
    with pytest.raises(WrongResponseKindError):
        _zip_response({"a.pdf": _PDF}).to_file(tmp_path / "out.zip")


def test_extract_to_writes_zip_members(tmp_path: Path) -> None:
    _zip_response({"a.pdf": _PDF, "b.png": _PNG}).extract_to(tmp_path)

    assert (tmp_path / "a.pdf").read_bytes() == _PDF
    assert (tmp_path / "b.png").read_bytes() == _PNG


def test_extract_to_missing_directory_raises(tmp_path: Path) -> None:
    with pytest.raises(CannotExtractHereError):
        _zip_response({"a.pdf": _PDF}).extract_to(tmp_path / "does-not-exist")


def test_extract_to_on_single_raises(tmp_path: Path) -> None:
    with pytest.raises(WrongResponseKindError):
        _pdf_response().extract_to(tmp_path)
