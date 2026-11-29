# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0

from gotenberg_client._base import AsyncBaseApi
from gotenberg_client._base import SyncBaseApi
from gotenberg_client._pdf.routes import AsyncPipeRoute
from gotenberg_client._pdf.routes import SyncPipeRoute


class SyncPdfApi(SyncBaseApi):
    """
    Represents the Gotenberg 9 routes that work on existing PDFs.

    https://gotenberg.dev/docs/pdf
    """

    def pipe(self) -> SyncPipeRoute:
        """
        Creates a SyncPipeRoute for running stages on PDFs you already have.

        Returns:
            SyncPipeRoute: A new SyncPipeRoute object.
        """

        return SyncPipeRoute(self._client, SyncPipeRoute.ENDPOINT_URL, self._log)


class AsyncPdfApi(AsyncBaseApi):
    """
    Represents the Gotenberg 9 routes that work on existing PDFs, asynchronously.

    https://gotenberg.dev/docs/pdf
    """

    def pipe(self) -> AsyncPipeRoute:
        """
        Creates an AsyncPipeRoute for running stages on PDFs you already have.

        Returns:
            AsyncPipeRoute: A new AsyncPipeRoute object.
        """

        return AsyncPipeRoute(self._client, AsyncPipeRoute.ENDPOINT_URL, self._log)
