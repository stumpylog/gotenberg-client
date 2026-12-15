# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from gotenberg_client.stages._protocol import JsonValue
from gotenberg_client.stages._protocol import StageFiles


@dataclass(frozen=True, slots=True)
class Merge:
    """
    Append the uploaded PDFs into one, in the alphanumeric order of their upload names.

    https://gotenberg.dev/docs/pdf/merge
    """

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        return {"op": "merge"}


@dataclass(frozen=True, slots=True)
class Split:
    """
    Cut each PDF into several parts, either every `every` pages or by page `ranges`. Set exactly one.

    https://gotenberg.dev/docs/pdf/split

    Args:
        every (int | None): Cut every this many pages, at least 1.
        ranges (Sequence[str] | None): One part per entry, each a page selection such as `1-3` or `4,6`.
    """

    every: int | None = None
    ranges: Sequence[str] | None = None

    def __post_init__(self) -> None:
        if (self.every is None) == (self.ranges is None):
            msg = "Split needs exactly one of 'every' or 'ranges'"
            raise ValueError(msg)
        if self.every is not None and self.every < 1:
            msg = "Split 'every' must be at least 1"
            raise ValueError(msg)
        if isinstance(self.ranges, str):
            msg = "Split 'ranges' must be a sequence of page selections, such as ['1-3'], not a string"
            raise ValueError(msg)  # noqa: TRY004
        if self.ranges is not None and len(self.ranges) == 0:
            msg = "Split 'ranges' must not be empty"
            raise ValueError(msg)

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        stage: dict[str, JsonValue] = {"op": "split"}
        if self.every is not None:
            stage["every"] = self.every
        if self.ranges is not None:
            stage["ranges"] = list(self.ranges)
        return stage


@dataclass(frozen=True, slots=True)
class Select:
    """
    Keep the listed pages, in the order listed.

    https://gotenberg.dev/docs/pdf/select

    Args:
        pages (str): A page, a range, a list such as `3,1` or `1-2`, or one keyword: all, odd, even, last.
            Ranges may be open at one end, `3-` or `-3`, and `!` excludes a part: `!1` is every page but the
            first, `odd,!1` the odd pages after the first. Open ranges and `!` need Gotenberg 9.2.0 or newer.
    """

    pages: str

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        return {"op": "select", "pages": self.pages}


@dataclass(frozen=True, slots=True)
class Delete:
    """
    Remove the listed pages.

    https://gotenberg.dev/docs/pdf/delete

    Args:
        pages (str): The pages to remove, in the same syntax as `Select`.
    """

    pages: str

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        return {"op": "delete", "pages": self.pages}


@dataclass(frozen=True, slots=True)
class Insert:
    """
    Insert the pages of another PDF.

    https://gotenberg.dev/docs/pdf/insert

    Args:
        source (Path | bytes): The PDF whose pages to insert, uploaded alongside the request.
        at (int | None): Insert after this page. Upstream defaults to 0, before the first page.
        source_pages (str | None): The pages of `source` to insert. Upstream defaults to all.
    """

    source: Path | bytes
    at: int | None = None
    source_pages: str | None = None

    def __post_init__(self) -> None:
        if self.at is not None and self.at < 0:
            msg = "Insert 'at' must not be negative"
            raise ValueError(msg)

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:
        stage: dict[str, JsonValue] = {"op": "insert", "source": files.add(self.source)}
        if self.at is not None:
            stage["at"] = self.at
        if self.source_pages is not None:
            stage["sourcePages"] = self.source_pages
        return stage


@dataclass(frozen=True, slots=True)
class Rotate:
    """
    Set the rotation of pages. Viewers turn them clockwise.

    https://gotenberg.dev/docs/pdf/rotate

    Args:
        angle (int): A multiple of 90, such as 90 or -90.
        pages (str | None): The pages to rotate. Upstream defaults to all.
    """

    angle: int
    pages: str | None = None

    def __post_init__(self) -> None:
        if self.angle % 90 != 0:
            msg = "Rotate 'angle' must be a multiple of 90"
            raise ValueError(msg)

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        stage: dict[str, JsonValue] = {"op": "rotate", "angle": self.angle}
        if self.pages is not None:
            stage["pages"] = self.pages
        return stage
