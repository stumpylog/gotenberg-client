# SPDX-FileCopyrightText: 2025-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
from pathlib import Path
from typing import BinaryIO
from typing import Final

from gotenberg_client._base import AsyncBaseRoute
from gotenberg_client._base import SyncBaseRoute
from gotenberg_client._base.routes import StagesMixin
from gotenberg_client._common import ArchivesMixin
from gotenberg_client._common import DownloadFromMixin
from gotenberg_client._http_backends._protocols import AsyncClientProtocol
from gotenberg_client._http_backends._protocols import SyncClientProtocol
from gotenberg_client._libreoffice.mixins import LibreOfficeCompressOptionsMixin
from gotenberg_client._libreoffice.mixins import LibreOfficeNativePdfMixin
from gotenberg_client._libreoffice.mixins import LibreOfficeNativeWatermarkMixin
from gotenberg_client._libreoffice.mixins import LibreOfficePagePropertiesMixin
from gotenberg_client._libreoffice.mixins import LibreOfficeViewerPreferencesMixin
from gotenberg_client._typing_compat import Self


class _BaseOfficeDocumentToPdfRoute(
    LibreOfficePagePropertiesMixin,
    LibreOfficeNativeWatermarkMixin,
    LibreOfficeViewerPreferencesMixin,
    LibreOfficeCompressOptionsMixin,
    LibreOfficeNativePdfMixin,
    ArchivesMixin,
    DownloadFromMixin,
):
    """

    Represents the Gotenberg route for converting documents to PDF using LibreOffice.

    This class allows adding single or multiple files for conversion. Add a `Merge` stage to join
    several into a single PDF. Stages run on the PDFs LibreOffice makes.

    See the Gotenberg documentation for detailed information about the supported features.

    https://gotenberg.dev/docs/libreoffice/convert
    """

    ENDPOINT_URL: Final[str] = "/forms/libreoffice/convert"

    @staticmethod
    def _reject_epub(name: str) -> None:
        if name.lower().endswith(".epub"):
            msg = f"Gotenberg 9 no longer converts .epub files, got {name!r}"
            raise ValueError(msg)

    def convert(self, input_file_path: Path) -> Self:
        """
        Adds a single file to be converted to PDF.

        Calling this method multiple times will result in a ZIP containing
        individual PDFs for each converted file.

        Args:
            input_file_path (Path): The path to the file to be converted.

        Returns:
            LibreOfficeConvertRoute: This object itself for method chaining.

        Raises:
            ValueError: If the file is an .epub, which Gotenberg 9 no longer converts.
        """
        self._reject_epub(input_file_path.name)
        self._add_file_map(input_file_path)  # type: ignore[attr-defined]
        return self

    def convert_files(self, file_paths: list[Path]) -> Self:
        """
        Adds all provided files for conversion to individual PDFs.

        This method adds all files in the provided list for conversion. By default,
        the resulting PDFs will be zipped together in the response.

        Args:
            file_paths (List[Path]): A list of paths to the files to be converted.

        Returns:
            LibreOfficeConvertRoute: This object itself for method chaining.
        """
        for x in file_paths:
            self.convert(x)
        return self

    def convert_in_memory_file(self, data: BinaryIO, *, name: str, mime_type: str | None = None) -> Self:
        """
        Add single file from buffer for PDF conversion.

        Args:
            data (BinaryIO): The content of the file.
            name (str): Name to use for the file in the request.
            mime_type (Optional[str], optional): MIME type of the file. Defaults to None.

        Returns:
            LibreOfficeConvertRoute: This object itself for method chaining.

        Raises:
            ValueError: If the name ends in .epub, which Gotenberg 9 no longer converts.
        """
        self._reject_epub(name)
        self._add_in_memory_file(data, name=name, mime_type=mime_type)  # type: ignore[attr-defined]
        return self


class SyncOfficeDocumentToPdfRoute(_BaseOfficeDocumentToPdfRoute, StagesMixin[SyncClientProtocol], SyncBaseRoute):
    pass


class AsyncOfficeDocumentToPdfRoute(_BaseOfficeDocumentToPdfRoute, StagesMixin[AsyncClientProtocol], AsyncBaseRoute):
    pass
