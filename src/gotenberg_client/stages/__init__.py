# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
from gotenberg_client.stages._merge_split import Delete
from gotenberg_client.stages._merge_split import Insert
from gotenberg_client.stages._merge_split import Merge
from gotenberg_client.stages._merge_split import Rotate
from gotenberg_client.stages._merge_split import Select
from gotenberg_client.stages._merge_split import Split
from gotenberg_client.stages._metadata import BookmarkEntry
from gotenberg_client.stages._metadata import SetBookmarks
from gotenberg_client.stages._metadata import SetMetadata
from gotenberg_client.stages._other import Attach
from gotenberg_client.stages._other import Autotag
from gotenberg_client.stages._other import ConvertColors
from gotenberg_client.stages._other import Detach
from gotenberg_client.stages._other import FlattenForm
from gotenberg_client.stages._other import FlattenTransparency
from gotenberg_client.stages._other import Redact
from gotenberg_client.stages._other import RedactRegion
from gotenberg_client.stages._other import Render
from gotenberg_client.stages._other import SetForm
from gotenberg_client.stages._protocol import JsonValue
from gotenberg_client.stages._protocol import Stage
from gotenberg_client.stages._protocol import StageFiles
from gotenberg_client.stages._remediate import Optimize
from gotenberg_client.stages._remediate import Remediate
from gotenberg_client.stages._security import Decrypt
from gotenberg_client.stages._security import Encrypt
from gotenberg_client.stages._security import EncryptPermissions
from gotenberg_client.stages._security import Sign
from gotenberg_client.stages._security import Timestamp
from gotenberg_client.stages._stamp import StampImage
from gotenberg_client.stages._stamp import StampPdf
from gotenberg_client.stages._stamp import StampText

__all__ = [
    "Attach",
    "Autotag",
    "BookmarkEntry",
    "ConvertColors",
    "Decrypt",
    "Delete",
    "Detach",
    "Encrypt",
    "EncryptPermissions",
    "FlattenForm",
    "FlattenTransparency",
    "Insert",
    "JsonValue",
    "Merge",
    "Optimize",
    "Redact",
    "RedactRegion",
    "Remediate",
    "Render",
    "Rotate",
    "Select",
    "SetBookmarks",
    "SetForm",
    "SetMetadata",
    "Sign",
    "Split",
    "Stage",
    "StageFiles",
    "StampImage",
    "StampPdf",
    "StampText",
    "Timestamp",
]
