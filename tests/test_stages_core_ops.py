# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
from datetime import UTC
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from typing import BinaryIO

import pytest

from gotenberg_client.stages import Attach
from gotenberg_client.stages import BookmarkEntry
from gotenberg_client.stages import Decrypt
from gotenberg_client.stages import Delete
from gotenberg_client.stages import Detach
from gotenberg_client.stages import Encrypt
from gotenberg_client.stages import EncryptPermissions
from gotenberg_client.stages import Insert
from gotenberg_client.stages import JsonValue
from gotenberg_client.stages import Merge
from gotenberg_client.stages import Rotate
from gotenberg_client.stages import Select
from gotenberg_client.stages import SetBookmarks
from gotenberg_client.stages import SetMetadata
from gotenberg_client.stages import Split
from gotenberg_client.stages import Stage


class FakeStageFiles:
    def __init__(self) -> None:
        self.added: list[tuple[Path | bytes | BinaryIO, str | None]] = []

    def add(self, source: Path | bytes | BinaryIO, *, name: str | None = None) -> str:
        self.added.append((source, name))
        return f"stage-{len(self.added)}-{name or 'file'}"


def _stage(stage: Stage) -> dict[str, JsonValue]:
    return stage.to_stage(FakeStageFiles())


@pytest.mark.parametrize(
    ("stage", "expected"),
    [
        pytest.param(Merge(), {"op": "merge"}, id="merge"),
        pytest.param(Split(every=2), {"op": "split", "every": 2}, id="split-every"),
        pytest.param(Split(ranges=["1-3", "4,6"]), {"op": "split", "ranges": ["1-3", "4,6"]}, id="split-ranges"),
        pytest.param(Select("3,1"), {"op": "select", "pages": "3,1"}, id="select"),
        pytest.param(Delete("odd"), {"op": "delete", "pages": "odd"}, id="delete"),
        pytest.param(Rotate(90), {"op": "rotate", "angle": 90}, id="rotate"),
        pytest.param(Rotate(-90, pages="1-2"), {"op": "rotate", "angle": -90, "pages": "1-2"}, id="rotate-pages"),
        pytest.param(
            SetMetadata(title="T", author="A", subject="S", keywords="K", creator="C", producer="P"),
            {
                "op": "set-metadata",
                "title": "T",
                "author": "A",
                "subject": "S",
                "keywords": "K",
                "creator": "C",
                "producer": "P",
            },
            id="set-metadata",
        ),
        pytest.param(
            SetBookmarks([BookmarkEntry("One", 1, [BookmarkEntry("Sub", 2)]), BookmarkEntry("Two", 3)]),
            {
                "op": "set-bookmarks",
                "bookmarks": [
                    {"title": "One", "pageNumber": 1, "children": [{"title": "Sub", "pageNumber": 2}]},
                    {"title": "Two", "pageNumber": 3},
                ],
            },
            id="set-bookmarks",
        ),
        pytest.param(Encrypt(user_password="u"), {"op": "encrypt", "userPassword": "u"}, id="encrypt-user"),
        pytest.param(
            Encrypt(
                user_password="u",
                owner_password="o",
                algorithm="aes128",
                permissions=EncryptPermissions(print=False, print_high_quality=False, fill_forms=True),
            ),
            {
                "op": "encrypt",
                "userPassword": "u",
                "ownerPassword": "o",
                "algorithm": "aes128",
                "permissions": {"print": False, "printHighQuality": False, "fillForms": True},
            },
            id="encrypt-full",
        ),
        pytest.param(Decrypt(), {"op": "decrypt"}, id="decrypt"),
        pytest.param(Decrypt("pw"), {"op": "decrypt", "password": "pw"}, id="decrypt-password"),
        pytest.param(Detach("note.txt"), {"op": "detach", "name": "note.txt"}, id="detach"),
    ],
)
def test_to_stage(stage: Stage, expected: dict[str, JsonValue]) -> None:
    assert _stage(stage) == expected


def test_insert_uses_returned_upload_name() -> None:
    files = FakeStageFiles()
    assert Insert(Path("/x/annex.pdf")).to_stage(files) == {"op": "insert", "source": "stage-1-file"}
    assert files.added == [(Path("/x/annex.pdf"), None)]
    assert Insert(b"%PDF", at=2, source_pages="1,3").to_stage(FakeStageFiles()) == {
        "op": "insert",
        "source": "stage-1-file",
        "at": 2,
        "sourcePages": "1,3",
    }


def test_none_fields_omitted() -> None:
    assert _stage(SetMetadata()) == {"op": "set-metadata"}
    assert _stage(Encrypt(owner_password="o", permissions=EncryptPermissions())) == {
        "op": "encrypt",
        "ownerPassword": "o",
        "permissions": {},
    }


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param(datetime(2026, 1, 2, 3, 4, 5), "D:20260102030405Z", id="naive-taken-as-utc"),  # noqa: DTZ001
        pytest.param(datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC), "D:20260102030405Z", id="utc"),
        pytest.param(
            datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone(timedelta(hours=5, minutes=30))),
            "D:20260101213405Z",
            id="offset-converted-to-utc",
        ),
        pytest.param(
            datetime(2026, 1, 1, 22, 0, 0, tzinfo=timezone(timedelta(hours=-5))),
            "D:20260102030000Z",
            id="negative-offset-crosses-day",
        ),
    ],
)
def test_set_metadata_date_format(value: datetime, expected: str) -> None:
    assert _stage(SetMetadata(creation_date=value, mod_date=value)) == {
        "op": "set-metadata",
        "creationDate": expected,
        "modDate": expected,
    }


def test_attach_uses_returned_upload_name() -> None:
    files = FakeStageFiles()
    stage = Attach(Path("/x/note.txt"), mime_type="text/plain", relationship="Data").to_stage(files)
    assert stage == {
        "op": "attach",
        "file": "stage-1-note.txt",
        "name": "note.txt",
        "mimeType": "text/plain",
        "relationship": "Data",
    }
    assert files.added == [(Path("/x/note.txt"), "note.txt")]


def test_attach_bytes_and_name_override() -> None:
    assert _stage(Attach(b"data", name="in.xml")) == {"op": "attach", "file": "stage-1-in.xml", "name": "in.xml"}
    assert _stage(Attach(Path("/x/a.txt"), name="b.txt")) == {"op": "attach", "file": "stage-1-b.txt", "name": "b.txt"}


@pytest.mark.parametrize(
    "build",
    [
        pytest.param(Split, id="split-neither"),
        pytest.param(lambda: Split(every=1, ranges=["1"]), id="split-both"),
        pytest.param(lambda: Split(every=0), id="split-zero"),
        pytest.param(lambda: Split(ranges=[]), id="split-empty-ranges"),
        pytest.param(lambda: Split(ranges="1-3"), id="split-ranges-string"),
        pytest.param(lambda: Rotate(45), id="rotate-not-90"),
        pytest.param(lambda: Insert(b"x", at=-1), id="insert-negative"),
        pytest.param(Encrypt, id="encrypt-no-password"),
        pytest.param(lambda: Attach(b"data"), id="attach-bytes-no-name"),
    ],
)
def test_invalid_combinations_raise(build: object) -> None:
    with pytest.raises(ValueError):  # noqa: PT011
        build()  # type: ignore[operator]
