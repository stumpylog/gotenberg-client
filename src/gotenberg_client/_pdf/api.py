# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0

from gotenberg_client._base import AsyncBaseApi
from gotenberg_client._base import SyncBaseApi
from gotenberg_client._pdf.routes import AsyncFormRoute
from gotenberg_client._pdf.routes import AsyncPipeRoute
from gotenberg_client._pdf.routes import AsyncReadRoute
from gotenberg_client._pdf.routes import AsyncValidateRoute
from gotenberg_client._pdf.routes import SyncFormRoute
from gotenberg_client._pdf.routes import SyncPipeRoute
from gotenberg_client._pdf.routes import SyncReadRoute
from gotenberg_client._pdf.routes import SyncValidateRoute
from gotenberg_client.responses import PdfAttachment
from gotenberg_client.responses import PdfBookmark
from gotenberg_client.responses import PdfInfo
from gotenberg_client.responses import PdfMetadata


class SyncPdfApi(SyncBaseApi):
    """
    Represents the Gotenberg 9 routes that work on existing PDFs.

    https://gotenberg.dev/docs/getting-started/routes#pdf-routes
    """

    def pipe(self) -> SyncPipeRoute:
        """
        Creates a SyncPipeRoute for running stages on PDFs you already have.

        Returns:
            SyncPipeRoute: A new SyncPipeRoute object.
        """

        return SyncPipeRoute(self._client, SyncPipeRoute.ENDPOINT_URL, self._log)

    def info(self) -> SyncReadRoute[PdfInfo]:
        """
        Reads facts about each PDF, such as its page count and whether it is encrypted.

        The result of `run()` is a dict keyed by each PDF's upload name. Gotenberg does not accept stages here.

        Returns:
            SyncReadRoute[PdfInfo]: A new route, add the PDFs with `add_file`.
        """

        return SyncReadRoute[PdfInfo](self._client, "/forms/pdf/info", self._log)

    def validate(self) -> SyncValidateRoute:
        """
        Checks each PDF against a profile and lists the violations. Set the profile with `profile()`.

        The result of `run()` is a dict keyed by each PDF's upload name. Gotenberg does not accept stages here.

        Returns:
            SyncValidateRoute: A new route, add the PDFs with `add_file`.
        """

        return SyncValidateRoute(self._client, "/forms/pdf/validate", self._log)

    def metadata(self) -> SyncReadRoute[PdfMetadata]:
        """
        Reads the document information of each PDF.

        The result of `run()` is a dict keyed by each PDF's upload name. Gotenberg does not accept stages here.

        Returns:
            SyncReadRoute[PdfMetadata]: A new route, add the PDFs with `add_file`.
        """

        return SyncReadRoute[PdfMetadata](self._client, "/forms/pdf/metadata", self._log)

    def bookmarks(self) -> SyncReadRoute[PdfBookmark]:
        """
        Reads the bookmarks of each PDF. A PDF without any has an empty list.

        The result of `run()` is a dict keyed by each PDF's upload name. Gotenberg does not accept stages here.

        Returns:
            SyncReadRoute[PdfBookmark]: A new route, add the PDFs with `add_file`.
        """

        return SyncReadRoute[PdfBookmark](self._client, "/forms/pdf/bookmarks", self._log)

    def attachments(self) -> SyncReadRoute[PdfAttachment]:
        """
        Lists the files embedded in each PDF. A PDF without any has an empty list.

        The result of `run()` is a dict keyed by each PDF's upload name. Gotenberg does not accept stages here.

        Returns:
            SyncReadRoute[PdfAttachment]: A new route, add the PDFs with `add_file`.
        """

        return SyncReadRoute[PdfAttachment](self._client, "/forms/pdf/attachments", self._log)

    def form(self) -> SyncFormRoute:
        """
        Lists the form fields of each PDF. A PDF without any has an empty list.

        The result of `run()` is a dict keyed by each PDF's upload name. Gotenberg does not accept stages here.

        Returns:
            SyncFormRoute: A new route, add the PDFs with `add_file`.
        """

        return SyncFormRoute(self._client, "/forms/pdf/form", self._log)


class AsyncPdfApi(AsyncBaseApi):
    """
    Represents the Gotenberg 9 routes that work on existing PDFs, asynchronously.

    https://gotenberg.dev/docs/getting-started/routes#pdf-routes
    """

    def pipe(self) -> AsyncPipeRoute:
        """
        Creates an AsyncPipeRoute for running stages on PDFs you already have.

        Returns:
            AsyncPipeRoute: A new AsyncPipeRoute object.
        """

        return AsyncPipeRoute(self._client, AsyncPipeRoute.ENDPOINT_URL, self._log)

    def info(self) -> AsyncReadRoute[PdfInfo]:
        """
        Reads facts about each PDF, such as its page count and whether it is encrypted.

        The result of `run()` is a dict keyed by each PDF's upload name. Gotenberg does not accept stages here.

        Returns:
            AsyncReadRoute[PdfInfo]: A new route, add the PDFs with `add_file`.
        """

        return AsyncReadRoute[PdfInfo](self._client, "/forms/pdf/info", self._log)

    def validate(self) -> AsyncValidateRoute:
        """
        Checks each PDF against a profile and lists the violations. Set the profile with `profile()`.

        The result of `run()` is a dict keyed by each PDF's upload name. Gotenberg does not accept stages here.

        Returns:
            AsyncValidateRoute: A new route, add the PDFs with `add_file`.
        """

        return AsyncValidateRoute(self._client, "/forms/pdf/validate", self._log)

    def metadata(self) -> AsyncReadRoute[PdfMetadata]:
        """
        Reads the document information of each PDF.

        The result of `run()` is a dict keyed by each PDF's upload name. Gotenberg does not accept stages here.

        Returns:
            AsyncReadRoute[PdfMetadata]: A new route, add the PDFs with `add_file`.
        """

        return AsyncReadRoute[PdfMetadata](self._client, "/forms/pdf/metadata", self._log)

    def bookmarks(self) -> AsyncReadRoute[PdfBookmark]:
        """
        Reads the bookmarks of each PDF. A PDF without any has an empty list.

        The result of `run()` is a dict keyed by each PDF's upload name. Gotenberg does not accept stages here.

        Returns:
            AsyncReadRoute[PdfBookmark]: A new route, add the PDFs with `add_file`.
        """

        return AsyncReadRoute[PdfBookmark](self._client, "/forms/pdf/bookmarks", self._log)

    def attachments(self) -> AsyncReadRoute[PdfAttachment]:
        """
        Lists the files embedded in each PDF. A PDF without any has an empty list.

        The result of `run()` is a dict keyed by each PDF's upload name. Gotenberg does not accept stages here.

        Returns:
            AsyncReadRoute[PdfAttachment]: A new route, add the PDFs with `add_file`.
        """

        return AsyncReadRoute[PdfAttachment](self._client, "/forms/pdf/attachments", self._log)

    def form(self) -> AsyncFormRoute:
        """
        Lists the form fields of each PDF. A PDF without any has an empty list.

        The result of `run()` is a dict keyed by each PDF's upload name. Gotenberg does not accept stages here.

        Returns:
            AsyncFormRoute: A new route, add the PDFs with `add_file`.
        """

        return AsyncFormRoute(self._client, "/forms/pdf/form", self._log)
