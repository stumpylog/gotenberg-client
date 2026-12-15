# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
import json
import re
from collections.abc import Iterable
from collections.abc import Sequence
from io import BytesIO
from pathlib import Path
from typing import BinaryIO
from typing import Final
from typing import Generic
from typing import TypeVar
from typing import cast

from gotenberg_client._base import AsyncBaseRoute
from gotenberg_client._base import SyncBaseRoute
from gotenberg_client._base.routes import BaseRoute
from gotenberg_client._base.routes import StagesMixin
from gotenberg_client._base.routes import _require_plain_file_name
from gotenberg_client._common import ArchivesMixin
from gotenberg_client._common import ClientT
from gotenberg_client._common import DownloadFromMixin
from gotenberg_client._errors import InvalidResponseError
from gotenberg_client._http_backends._protocols import AsyncClientProtocol
from gotenberg_client._http_backends._protocols import SyncClientProtocol
from gotenberg_client._typing_compat import Self
from gotenberg_client.responses import GotenbergResponse
from gotenberg_client.responses import PdfFormField
from gotenberg_client.responses import PdfValidation
from gotenberg_client.stages._remediate import RemediationProfile

# The names StagesMixin gives the files the stages reference
_STAGE_UPLOAD_NAME: Final = re.compile(r"stage-\d+-")
_NO_STAGES: Final = "The pipe route needs at least one stage, add one with add_stage() or add_stages()"
_NO_PROFILE: Final = "The validate route needs a profile, set one with profile()"

# What each read route answers per PDF, the value type of its result
ValueT = TypeVar("ValueT")


class _PdfInputsMixin(BaseRoute[ClientT]):
    """
    Adds the input PDFs to a route, each uploaded under exactly the name you give it.

    A path's own file name is the upload name unless `name` is set, and `bytes` and `BinaryIO` sources need
    `name`. Names must be unique, and a name that begins with `stage-`, a number and a dash is rejected, as
    the files stages upload use those. A name must be a plain file name: Gotenberg keeps only the base name of an
    upload, so a name with `/` or `\\`, or the name `.` or `..`, is rejected.
    """

    def add_file(self, source: Path | bytes | BinaryIO, *, name: str | None = None) -> Self:
        """
        Adds an input PDF.

        Args:
            source (Path | bytes | BinaryIO): The PDF, as a path, its bytes or a binary stream.
            name (str | None, optional): The upload name, which sets the order of the inputs. Required for
                `bytes` and `BinaryIO` sources. A path's own file name is used when omitted.

        Returns:
            Self: This object itself for method chaining.

        Raises:
            ValueError: If `name` is missing for a `bytes` or `BinaryIO` source, is empty or only whitespace,
                contains `/` or `\\`, is `.` or `..`, begins with `stage-`, a number and a dash, or another input
                already uses it.
        """
        if name is None:
            if not isinstance(source, Path):
                msg = "name is required when the source is bytes or a binary stream"
                raise ValueError(msg)
            name = source.name
        if not name.strip():
            msg = "name must not be empty"
            raise ValueError(msg)
        _require_plain_file_name(name)
        if _STAGE_UPLOAD_NAME.match(name):
            msg = f"{name!r} looks like the upload of a file a stage references, choose another name"
            raise ValueError(msg)
        if name in self._file_map or name in self._in_memory_resources:
            msg = f"An input named {name!r} was already added, upload names must be unique"
            raise ValueError(msg)

        if isinstance(source, Path):
            self._add_file_map(source, name=name)
        else:
            data = BytesIO(source) if isinstance(source, bytes) else source
            self._add_in_memory_file(data, name=name, mime_type="application/pdf")
        return self

    def add_files(self, sources: Iterable[Path]) -> Self:
        """
        Adds several input PDFs, each under its own file name.

        Args:
            sources (Iterable[Path]): The paths of the PDFs.

        Returns:
            Self: This object itself for method chaining.

        Raises:
            ValueError: If two inputs share a file name. Use `add_file` with `name` for those.
        """
        for source in sources:
            self.add_file(source)
        return self


class _BasePipeRoute(_PdfInputsMixin[ClientT], StagesMixin[ClientT], ArchivesMixin, DownloadFromMixin):
    """
    Represents the Gotenberg route that runs stages on PDFs you already have.

    Add the input PDFs with `add_file` or `add_files` and the stages with `add_stage` or `add_stages`.
    Gotenberg requires at least one stage, so `run` raises `ValueError` without one.

    Input PDFs upload under exactly the name you give them, a path's own file name unless `name` is set. The
    client never reorders or renames them. Gotenberg orders the inputs, and so the order a `Merge` stage joins
    them in, by the alphanumeric upload name. Give the inputs names such as `1-report.pdf` and `2-annex.pdf`
    through `name` to control the order, it is the only way to. Names that begin with `stage-`, a number and a
    dash belong to the files stages upload and are rejected.

    The response is a single file or a ZIP depending on what the stages produce, so call `.single()` or
    `.files()` on it accordingly.

    https://gotenberg.dev/docs/pdf/pipe
    """

    ENDPOINT_URL: Final[str] = "/forms/pdf/pipe"

    def _require_stages(self) -> None:
        if not self._stages:
            raise ValueError(_NO_STAGES)


class SyncPipeRoute(_BasePipeRoute[SyncClientProtocol], SyncBaseRoute):
    def run(self) -> GotenbergResponse:
        self._require_stages()
        return super().run()

    def run_with_retry(
        self,
        *,
        max_retry_count: int = 5,
        initial_retry_wait: float = 5.0,
        retry_scale: float = 2.0,
    ) -> GotenbergResponse:
        self._require_stages()
        return super().run_with_retry(
            max_retry_count=max_retry_count,
            initial_retry_wait=initial_retry_wait,
            retry_scale=retry_scale,
        )


class AsyncPipeRoute(_BasePipeRoute[AsyncClientProtocol], AsyncBaseRoute):
    async def run(self) -> GotenbergResponse:
        self._require_stages()
        return await super().run()

    async def run_with_retry(
        self,
        *,
        max_retry_count: int = 5,
        initial_retry_wait: float = 5.0,
        retry_scale: float = 2.0,
    ) -> GotenbergResponse:
        self._require_stages()
        return await super().run_with_retry(
            max_retry_count=max_retry_count,
            initial_retry_wait=initial_retry_wait,
            retry_scale=retry_scale,
        )


class _BaseReadRoute(_PdfInputsMixin[ClientT], Generic[ClientT, ValueT]):
    """
    Represents a Gotenberg route that answers JSON about the PDFs you upload, and not a PDF.

    Add the PDFs with `add_file` or `add_files`. Unlike the pipe route there are no stages, upstream answers 400
    to them here. The result is a dict keyed by each PDF's upload name, so the name you give a PDF is the key you
    read its value under.

    https://gotenberg.dev/docs/getting-started/routes#pdf-routes
    """

    def password(self, password: str) -> Self:
        """
        Sets the password to open the uploaded PDFs with, when they are encrypted.

        Args:
            password (str): The password.

        Returns:
            Self: This object itself for method chaining.
        """
        self._form_data["password"] = password
        return self

    def _parse(self, content: bytes) -> dict[str, ValueT]:
        """
        Parses the response body, which must be a JSON object whose values are objects or arrays.

        The values are not checked any deeper, so the typed dicts describe what upstream answers and are not
        enforced.

        Raises:
            InvalidResponseError: If the body is not such an object.
        """
        try:
            parsed: object = json.loads(content)
        except ValueError as e:
            msg = f"{self._route_url} did not answer JSON: {e}"
            raise InvalidResponseError(msg) from e
        if not isinstance(parsed, dict):
            msg = f"{self._route_url} did not answer a JSON object, got {type(parsed).__name__}"
            raise InvalidResponseError(msg)
        for key, value in cast("dict[object, object]", parsed).items():
            if not isinstance(value, dict | list):
                msg = f"{self._route_url} answered {type(value).__name__} for {key!r}, expected an object or an array"
                raise InvalidResponseError(msg)
        return cast("dict[str, ValueT]", parsed)


class _ValidateMixin(BaseRoute[ClientT]):
    def profile(self, profile: RemediationProfile | Sequence[RemediationProfile]) -> Self:
        """
        Sets the profile to validate against, which is required.

        Args:
            profile (RemediationProfile | Sequence[RemediationProfile]): A single profile, or a PDF/A profile (or
                `Factur-X`) paired with the PDF/UA profile of its PDF version, such as `PdfAFormat.A2b` with
                `PdfUaFormat.UA1`.

        Returns:
            Self: This object itself for method chaining.
        """
        # Every profile is a str, an enum member or a plain string: str.__str__ gives the wire text of either
        if isinstance(profile, str):
            self._form_data["profile"] = str.__str__(profile)
        else:
            texts: list[str] = [str.__str__(p) for p in profile]
            self._form_data["profile"] = json.dumps(texts)
        return self

    def _require_profile(self) -> None:
        if "profile" not in self._form_data:
            raise ValueError(_NO_PROFILE)


class _FormMixin(BaseRoute[ClientT]):
    def pages(self, pages: str) -> Self:
        """
        Limits the form fields listed to those on some pages.

        Args:
            pages (str): The pages, such as `1-3` or `2,5`.

        Returns:
            Self: This object itself for method chaining.
        """
        self._form_data["pages"] = pages
        return self


class SyncReadRoute(_BaseReadRoute[SyncClientProtocol, ValueT], SyncBaseRoute):
    """
    A sync read route, with `ValueT` the type of each PDF's value in the result.
    """

    def run(self) -> dict[str, ValueT]:  # type: ignore[override]
        return self._parse(self._post_data().content)

    def run_with_retry(  # type: ignore[override]
        self,
        *,
        max_retry_count: int = 5,
        initial_retry_wait: float = 5.0,
        retry_scale: float = 2.0,
    ) -> dict[str, ValueT]:
        response = self._post_data_with_retry(
            max_retry_count=max_retry_count,
            initial_retry_wait=initial_retry_wait,
            retry_scale=retry_scale,
        )
        return self._parse(response.content)


class AsyncReadRoute(_BaseReadRoute[AsyncClientProtocol, ValueT], AsyncBaseRoute):
    """
    An async read route, with `ValueT` the type of each PDF's value in the result.
    """

    async def run(self) -> dict[str, ValueT]:  # type: ignore[override]
        return self._parse((await self._post_data()).content)

    async def run_with_retry(  # type: ignore[override]
        self,
        *,
        max_retry_count: int = 5,
        initial_retry_wait: float = 5.0,
        retry_scale: float = 2.0,
    ) -> dict[str, ValueT]:
        response = await self._post_data_with_retry(
            max_retry_count=max_retry_count,
            initial_retry_wait=initial_retry_wait,
            retry_scale=retry_scale,
        )
        return self._parse(response.content)


class SyncFormRoute(_FormMixin[SyncClientProtocol], SyncReadRoute[PdfFormField]):
    pass


class AsyncFormRoute(_FormMixin[AsyncClientProtocol], AsyncReadRoute[PdfFormField]):
    pass


class SyncValidateRoute(_ValidateMixin[SyncClientProtocol], SyncReadRoute[PdfValidation]):
    def run(self) -> dict[str, PdfValidation]:  # type: ignore[override]
        self._require_profile()
        return super().run()

    def run_with_retry(  # type: ignore[override]
        self,
        *,
        max_retry_count: int = 5,
        initial_retry_wait: float = 5.0,
        retry_scale: float = 2.0,
    ) -> dict[str, PdfValidation]:
        self._require_profile()
        return super().run_with_retry(
            max_retry_count=max_retry_count,
            initial_retry_wait=initial_retry_wait,
            retry_scale=retry_scale,
        )


class AsyncValidateRoute(_ValidateMixin[AsyncClientProtocol], AsyncReadRoute[PdfValidation]):
    async def run(self) -> dict[str, PdfValidation]:  # type: ignore[override]
        self._require_profile()
        return await super().run()

    async def run_with_retry(  # type: ignore[override]
        self,
        *,
        max_retry_count: int = 5,
        initial_retry_wait: float = 5.0,
        retry_scale: float = 2.0,
    ) -> dict[str, PdfValidation]:
        self._require_profile()
        return await super().run_with_retry(
            max_retry_count=max_retry_count,
            initial_retry_wait=initial_retry_wait,
            retry_scale=retry_scale,
        )
