# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from gotenberg_client.stages._protocol import JsonValue
from gotenberg_client.stages._protocol import StageFiles


@dataclass(frozen=True, slots=True)
class Attach:
    """
    Embed a file in the PDF.

    https://gotenberg.dev/docs/pdf/attach

    The stage always sends `name`, because upstream otherwise lists the file under its upload name,
    which carries a prefix. A `Path` source uses the path's name unless `name` is given. A `bytes`
    source has no name of its own, so `name` is required.

    Args:
        file (Path | bytes): The file to embed.
        name (str | None): The name the PDF lists the file under.
        mime_type (str | None): The file's MIME type. Upstream infers it from the name.
        relationship (str | None): Makes the file a PDF/A-3 associated file.
    """

    file: Path | bytes
    name: str | None = None
    mime_type: str | None = None
    relationship: Literal["Source", "Data", "Alternative", "Supplement", "Unspecified"] | None = None

    def __post_init__(self) -> None:
        if isinstance(self.file, bytes) and not self.name:
            msg = "Attach needs a name when the file is bytes"
            raise ValueError(msg)

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:
        name = self.name if self.name else self.file.name if isinstance(self.file, Path) else ""
        stage: dict[str, JsonValue] = {"op": "attach", "file": files.add(self.file, name=name), "name": name}
        if self.mime_type is not None:
            stage["mimeType"] = self.mime_type
        if self.relationship is not None:
            stage["relationship"] = self.relationship
        return stage


@dataclass(frozen=True, slots=True)
class Detach:
    """
    Remove an embedded file.

    https://gotenberg.dev/docs/pdf/detach

    Args:
        name (str): The name the PDF lists the file under. Upstream answers 400 for a name it does not list.
    """

    name: str

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        return {"op": "detach", "name": self.name}
