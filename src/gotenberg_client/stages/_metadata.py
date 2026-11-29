# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
from dataclasses import dataclass
from dataclasses import field
from datetime import datetime
from datetime import timezone

from gotenberg_client.stages._protocol import JsonValue
from gotenberg_client.stages._protocol import StageFiles


def _pdf_date(value: datetime) -> str:
    """
    Render a datetime as a PDF date, `D:YYYYMMDDHHMMSSZ`.

    A timezone-aware value is converted to UTC first. A naive value is taken to already be UTC.
    """
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc)
    return value.strftime("D:%Y%m%d%H%M%SZ")


@dataclass(frozen=True, slots=True)
class SetMetadata:
    """
    Write the document information. A field left as None keeps its value.

    https://gotenberg.dev/docs/pdf/set-metadata

    Dates are rendered as `D:YYYYMMDDHHMMSSZ`. Timezone-aware datetimes are converted to UTC,
    and naive datetimes are assumed to be UTC.
    """

    title: str | None = None
    author: str | None = None
    subject: str | None = None
    keywords: str | None = None
    creator: str | None = None
    producer: str | None = None
    creation_date: datetime | None = None
    mod_date: datetime | None = None

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        stage: dict[str, JsonValue] = {"op": "set-metadata"}
        text_fields = {
            "title": self.title,
            "author": self.author,
            "subject": self.subject,
            "keywords": self.keywords,
            "creator": self.creator,
            "producer": self.producer,
        }
        stage.update({key: value for key, value in text_fields.items() if value is not None})
        if self.creation_date is not None:
            stage["creationDate"] = _pdf_date(self.creation_date)
        if self.mod_date is not None:
            stage["modDate"] = _pdf_date(self.mod_date)
        return stage


@dataclass(frozen=True, slots=True)
class BookmarkEntry:
    """
    One bookmark (outline entry) for `SetBookmarks`.

    Args:
        title (str): The text viewers show.
        page_number (int): The 1-based page the bookmark points to.
        children (list[BookmarkEntry]): Nested bookmarks.
    """

    title: str
    page_number: int
    children: list["BookmarkEntry"] = field(default_factory=list)

    def to_json(self) -> dict[str, JsonValue]:
        entry: dict[str, JsonValue] = {"title": self.title, "pageNumber": self.page_number}
        if self.children:
            entry["children"] = [child.to_json() for child in self.children]
        return entry


@dataclass(frozen=True, slots=True)
class SetBookmarks:
    """
    Replace the bookmarks, the outline viewers show beside the pages.

    https://gotenberg.dev/docs/pdf/set-bookmarks
    """

    bookmarks: list[BookmarkEntry]

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        return {"op": "set-bookmarks", "bookmarks": [entry.to_json() for entry in self.bookmarks]}
