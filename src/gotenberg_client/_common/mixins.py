# SPDX-FileCopyrightText: 2025-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0

import json
from pathlib import Path

from gotenberg_client._typing_compat import Self
from gotenberg_client.options import DownloadFromUrl


class DownloadFromMixin:
    """
    Instructs Gotenberg to fetch files from URLs rather than requiring uploads.
    https://gotenberg.dev/docs/webhook-download
    """

    def download_from(self, urls: list[DownloadFromUrl]) -> Self:
        data = json.dumps([u.asdict() for u in urls])  # type: ignore[misc]
        self._form_data.update({"downloadFrom": data})  # type: ignore[attr-defined,misc]
        return self


class ArchivesMixin:
    """
    Uploads ZIP files that Gotenberg unpacks: each entry counts as a file uploaded alongside the request.
    https://gotenberg.dev/docs/chromium/convert-html#send-a-zip
    """

    def archives(self, archives: list[Path]) -> Self:
        """
        Uploads the ZIP files under the `archives` form field.

        Gotenberg drops the folders of the entries, so a page links its files by bare name.

        Args:
            archives: The ZIP files to upload.

        Returns:
            Self: The route, for method chaining.
        """
        for archive in archives:
            self._archive_files.append(archive)  # type: ignore[attr-defined,misc]
        return self
