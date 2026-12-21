# SPDX-FileCopyrightText: 2023-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
import dataclasses
import zipfile
from collections.abc import Mapping
from io import BytesIO
from pathlib import Path
from typing import NotRequired
from typing import TypedDict
from urllib.parse import unquote

from gotenberg_client._errors import CannotExtractHereError
from gotenberg_client._errors import InvalidResponseError
from gotenberg_client._errors import WrongResponseKindError


class PdfInfo(TypedDict):
    """
    The facts `client.pdf.info()` reports about one PDF.

    `signed` says whether the PDF carries a digital signature. Gotenberg does not check the signature, and an
    empty signature field does not count. Gotenberg 9.5.0 added it, so an older 9.x server leaves it out.
    """

    pages: int
    version: str
    encrypted: bool
    tagged: bool
    linearized: bool
    formFields: bool
    signed: NotRequired[bool]


class PdfViolation(TypedDict):
    """
    One way a PDF fails a profile, as reported by `client.pdf.validate()`.
    """

    specification: str
    clause: str
    testNumber: int
    description: str
    context: str
    severity: str


class PdfValidation(TypedDict):
    """
    The result of `client.pdf.validate()` for one PDF.

    `profile` is the text that was asked for, or a list of the two texts when a pair was asked for.
    """

    profile: str | list[str]
    compliant: bool
    violations: list[PdfViolation]


class PdfMetadata(TypedDict, total=False):
    """
    The document information `client.pdf.metadata()` reads from one PDF.

    A key is absent when the PDF does not set it. The dates are PDF dates with a numeric offset, such as
    `D:20261105215923+00'00'`.
    """

    title: str
    author: str
    subject: str
    keywords: str
    creator: str
    producer: str
    creationDate: str
    modDate: str


class _PdfBookmarkRequired(TypedDict):
    title: str
    pageNumber: int


class PdfBookmark(_PdfBookmarkRequired, total=False):
    """
    One bookmark `client.pdf.bookmarks()` reads from one PDF. `children` is absent for a bookmark without any.
    """

    children: list["PdfBookmark"]


class _PdfAttachmentRequired(TypedDict):
    name: str
    mimeType: str


class PdfAttachment(_PdfAttachmentRequired, total=False):
    """
    One embedded file `client.pdf.attachments()` lists for one PDF.

    `relationship` is present only for an associated file, such as `Data` or `Source`.
    """

    relationship: str


class _PdfFormFieldRequired(TypedDict):
    name: str
    type: str
    value: str | list[str]
    pages: list[int]


class PdfFormField(_PdfFormFieldRequired, total=False):
    """
    One form field `client.pdf.form()` lists for one PDF.

    `name` is the fully qualified name to use with `SetForm`. `type` is such as `text`, `checkbox`, `combo` or
    `list`. `value` is a list for a list field that selects several. `options` is present for fields that offer
    a choice, and `multiSelect` for list fields.
    """

    options: list[str]
    multiSelect: bool


_ZIP_MEDIA_TYPE = "application/zip"


def _content_disposition_params(value: str) -> dict[str, str]:
    """
    Split the parameters of a Content-Disposition header value into lowercased name -> value.

    Values may be quoted strings (with backslash escapes) or bare tokens. The first occurrence of a name wins.
    """
    params: dict[str, str] = {}
    length = len(value)
    semi = value.find(";")
    pos = length if semi < 0 else semi + 1
    while pos < length:
        eq = value.find("=", pos)
        semi = value.find(";", pos)
        if eq < 0:
            break
        if 0 <= semi < eq:
            # A parameter without a value, skip it
            pos = semi + 1
            continue
        name = value[pos:eq].strip().lower()
        pos = eq + 1
        while pos < length and value[pos] in " \t":
            pos += 1
        if pos < length and value[pos] == '"':
            pos += 1
            chars: list[str] = []
            while pos < length and value[pos] != '"':
                if value[pos] == "\\" and pos + 1 < length:
                    pos += 1
                chars.append(value[pos])
                pos += 1
            raw = "".join(chars)
            semi = value.find(";", pos)
            pos = length if semi < 0 else semi + 1
        else:
            semi = value.find(";", pos)
            stop = length if semi < 0 else semi
            raw = value[pos:stop].strip()
            pos = stop + 1
        params.setdefault(name, raw)
    return params


def _parse_content_disposition_filename(value: str) -> str | None:
    """
    Extract the filename from a Content-Disposition header value, per RFC 6266.

    The extended ``filename*`` parameter (RFC 5987, ``charset'lang'percent-encoded``) is preferred
    over the plain ``filename`` parameter, which Gotenberg sends as an ASCII fallback.
    """
    params = _content_disposition_params(value)

    extended = params.get("filename*")
    if extended is not None:
        charset, sep, rest = extended.partition("'")
        _, sep2, encoded = rest.partition("'")
        if sep and sep2:
            try:
                return unquote(encoded, encoding=charset or "utf-8", errors="strict")
            except (LookupError, UnicodeDecodeError):
                pass

    return params.get("filename")


@dataclasses.dataclass(frozen=True, slots=True)
class GotenbergResponse:
    """
    A response from the Gotenberg API.

    Gotenberg answers either a single file (a PDF, or an image when the only stage is ``render``) or a ZIP
    archive holding several files. Which one is decided only by the response's ``Content-Type``, never by
    the request: for example a split that yields one part answers a PDF.

    Use ``single()`` to get the bytes of a single file, ``files()`` to get the members of a ZIP, or
    ``is_zip`` to check which kind this is.

    Attributes:
        status_code: HTTP status code returned by the Gotenberg API.
        headers: HTTP headers included in the response.
        content: Raw binary content of the response.
    """

    status_code: int
    headers: Mapping[str, str]
    content: bytes | bytearray

    def _header(self, name: str) -> str | None:
        """
        Look up a header case-insensitively.
        """
        value = self.headers.get(name)
        if value is not None:
            return value
        lowered = name.lower()
        for key, candidate in self.headers.items():
            if key.lower() == lowered:
                return candidate
        return None

    def _int_header(self, name: str) -> int | None:
        value = self._header(name)
        if value is None:
            return None
        try:
            return int(value.strip())
        except ValueError:
            return None

    @property
    def is_zip(self) -> bool:
        """
        Whether the response is a ZIP archive, from its ``Content-Type``.
        """
        content_type = self._header("Content-Type")
        if content_type is None:
            return False
        return content_type.split(";", 1)[0].strip().lower() == _ZIP_MEDIA_TYPE

    @property
    def filename(self) -> str | None:
        """
        The filename Gotenberg gave the response, parsed from ``Content-Disposition`` (RFC 6266).

        The UTF-8 ``filename*`` parameter is preferred over the ASCII ``filename`` fallback.
        Returns None when the header or the filename is absent.

        The name comes from the server and is not sanitized: do not join it onto a directory path without checking it.
        """
        disposition = self._header("Content-Disposition")
        if disposition is None:
            return None
        return _parse_content_disposition_filename(disposition)

    @property
    def remediation_residual(self) -> int | None:
        """
        The ``Gotenberg-Remediation-Residual`` header as an integer, or None when absent or not an integer.
        """
        return self._int_header("Gotenberg-Remediation-Residual")

    @property
    def remediation_rolled_back(self) -> int | None:
        """
        The ``Gotenberg-Remediation-Rolled-Back`` header as an integer, or None when absent or not an integer.
        """
        return self._int_header("Gotenberg-Remediation-Rolled-Back")

    def single(self) -> bytes:
        """
        Return the bytes of the single file (a PDF or an image) this response holds.

        Raises:
            WrongResponseKindError: If the response is a ZIP archive.
        """
        if self.is_zip:
            try:
                with zipfile.ZipFile(BytesIO(self.content), mode="r") as zipref:
                    count = sum(1 for info in zipref.infolist() if not info.is_dir())
            except zipfile.BadZipFile:
                # The member count is only for the message; an unreadable body is still the wrong kind
                msg = "Response is a ZIP archive (unreadable), not a single file; use files() instead"
            else:
                msg = f"Response is a ZIP archive of {count} files, not a single file; use files() instead"
            raise WrongResponseKindError(msg)
        return bytes(self.content)

    def files(self) -> dict[str, bytes]:
        """
        Return the members of the ZIP archive this response holds, as filename -> bytes.

        The member names come from the server and are not sanitized: do not join them onto a directory path without
        checking them first.

        Raises:
            WrongResponseKindError: If the response is a single file, not a ZIP archive.
            InvalidResponseError: If the body is not a readable ZIP archive, or two members share a name.
        """
        if not self.is_zip:
            msg = "Response is a single file, not a ZIP archive; use single() instead"
            raise WrongResponseKindError(msg)
        try:
            with zipfile.ZipFile(BytesIO(self.content), mode="r") as zipref:
                members: dict[str, bytes] = {}
                for info in zipref.infolist():
                    if info.is_dir():
                        continue
                    if info.filename in members:
                        msg = f"The ZIP archive holds more than one member named {info.filename!r}"
                        raise InvalidResponseError(msg)
                    members[info.filename] = zipref.read(info)
                return members
        except zipfile.BadZipFile as e:
            msg = f"The response says it is a ZIP archive but its body is not a readable ZIP archive: {e}"
            raise InvalidResponseError(msg) from e

    def to_file(self, file_path: Path) -> None:
        """
        Write the single file this response holds to ``file_path``.

        Args:
            file_path: Path where the content should be saved.

        Raises:
            WrongResponseKindError: If the response is a ZIP archive.
        """
        file_path.write_bytes(self.single())

    def extract_to(self, directory: Path) -> None:
        """
        Extract all files from the ZIP archive this response holds into ``directory``.

        Args:
            directory: The target directory where files should be extracted.

        Raises:
            WrongResponseKindError: If the response is a single file, not a ZIP archive.
            CannotExtractHereError: If the directory doesn't exist or isn't a directory.
        """
        if not self.is_zip:
            msg = "Response is a single file, not a ZIP archive; use to_file() instead"
            raise WrongResponseKindError(msg)
        if not directory.exists() or not directory.is_dir():
            raise CannotExtractHereError

        with zipfile.ZipFile(BytesIO(self.content), mode="r") as zipref:
            zipref.extractall(directory)
