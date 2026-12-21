# SPDX-FileCopyrightText: 2025-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0

from typing import TYPE_CHECKING
from typing import TypeVar

if TYPE_CHECKING:
    from gotenberg_client._http_backends._protocols import AsyncClientProtocol
    from gotenberg_client._http_backends._protocols import SyncClientProtocol

from gotenberg_client._common.mixins import ArchivesMixin
from gotenberg_client._common.mixins import DownloadFromMixin

ClientT = TypeVar("ClientT", bound="SyncClientProtocol | AsyncClientProtocol")


__all__ = [
    "ArchivesMixin",
    "ClientT",
    "DownloadFromMixin",
]
