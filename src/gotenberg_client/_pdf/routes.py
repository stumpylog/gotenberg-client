# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
import re
from collections.abc import Iterable
from io import BytesIO
from pathlib import Path
from typing import BinaryIO
from typing import Final

from gotenberg_client._base import AsyncBaseRoute
from gotenberg_client._base import SyncBaseRoute
from gotenberg_client._base.routes import StagesMixin
from gotenberg_client._common import ArchivesMixin
from gotenberg_client._common import ClientT
from gotenberg_client._common import DownloadFromMixin
from gotenberg_client._http_backends._protocols import AsyncClientProtocol
from gotenberg_client._http_backends._protocols import SyncClientProtocol
from gotenberg_client._typing_compat import Self
from gotenberg_client.responses import GotenbergResponse

# The names StagesMixin gives the files the stages reference
_STAGE_UPLOAD_NAME: Final = re.compile(r"stage-\d+-")
_NO_STAGES: Final = "The pipe route needs at least one stage, add one with add_stage() or add_stages()"


class _BasePipeRoute(StagesMixin[ClientT], ArchivesMixin, DownloadFromMixin):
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
            ValueError: If `name` is missing for a `bytes` or `BinaryIO` source, is empty, begins with
                `stage-`, a number and a dash, or another input already uses it.
        """
        if name is None:
            if not isinstance(source, Path):
                msg = "name is required when the source is bytes or a binary stream"
                raise ValueError(msg)
            name = source.name
        if not name:
            msg = "name must not be empty"
            raise ValueError(msg)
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
