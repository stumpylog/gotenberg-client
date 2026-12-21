# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
from collections.abc import Mapping
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from gotenberg_client.options import RenderFormat
from gotenberg_client.stages._protocol import JsonValue
from gotenberg_client.stages._protocol import StageFiles

MAX_JPEG_QUALITY = 100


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


@dataclass(frozen=True, slots=True)
class FlattenForm:
    """
    Burn the form fields into the pages, which can then no longer be edited.

    https://gotenberg.dev/docs/pdf/flatten-form
    """

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        return {"op": "flatten-form"}


@dataclass(frozen=True, slots=True)
class SetForm:
    """
    Fill form fields.

    https://gotenberg.dev/docs/pdf/set-form

    Args:
        fields (Mapping[str, str | Sequence[str]]): Values keyed by the fields' fully qualified names: a string, or
            a sequence of strings for a list that selects several.
    """

    fields: Mapping[str, str | Sequence[str]]

    def __post_init__(self) -> None:
        fields: object = self.fields
        if isinstance(fields, str):
            msg = "SetForm 'fields' must be a mapping of field names to values, not a string"
            raise ValueError(msg)  # noqa: TRY004
        if not self.fields:
            msg = "SetForm needs at least one field"
            raise ValueError(msg)

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        fields: dict[str, JsonValue] = {
            name: value if isinstance(value, str) else list(value) for name, value in self.fields.items()
        }
        return {"op": "set-form", "fields": fields}


@dataclass(frozen=True, slots=True)
class FlattenTransparency:
    """
    Replace transparent content with opaque content, for printers and archival formats without transparency.

    https://gotenberg.dev/docs/pdf/flatten-transparency
    """

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        return {"op": "flatten-transparency"}


@dataclass(frozen=True, slots=True)
class ConvertColors:
    """
    Convert every color to one color space.

    https://gotenberg.dev/docs/pdf/convert-colors

    Args:
        target (Literal["cmyk", "rgb", "gray", "output-intent"]): The color space. `output-intent` uses the
            document's own output intent.
    """

    target: Literal["cmyk", "rgb", "gray", "output-intent"]

    def __post_init__(self) -> None:
        target: object = self.target
        if target not in ("cmyk", "rgb", "gray", "output-intent"):
            msg = "ConvertColors 'target' must be cmyk, rgb, gray or output-intent"
            raise ValueError(msg)

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        return {"op": "convert-colors", "target": self.target}


@dataclass(frozen=True, slots=True)
class RedactRegion:
    """
    A rectangle to redact, in points from the bottom-left corner of its page.

    Args:
        page (int): The page number, starting at 1.
        x (float): The left edge.
        y (float): The bottom edge.
        width (float): The width, greater than 0.
        height (float): The height, greater than 0.
    """

    page: int
    x: float
    y: float
    width: float
    height: float

    def __post_init__(self) -> None:
        if self.page < 1:
            msg = "RedactRegion 'page' must be at least 1"
            raise ValueError(msg)
        if self.width <= 0 or self.height <= 0:
            msg = "RedactRegion 'width' and 'height' must be greater than 0"
            raise ValueError(msg)

    def to_json(self) -> dict[str, JsonValue]:
        return {"page": self.page, "x": self.x, "y": self.y, "width": self.width, "height": self.height}


@dataclass(frozen=True, slots=True)
class Redact:
    """
    Remove the content under each region from the file itself, not just from view. Nothing is drawn in its place.

    https://gotenberg.dev/docs/pdf/redact

    Args:
        regions (Sequence[RedactRegion]): The rectangles to remove.
    """

    regions: Sequence[RedactRegion]

    def __post_init__(self) -> None:
        if len(self.regions) == 0:
            msg = "Redact needs at least one region"
            raise ValueError(msg)

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        return {"op": "redact", "regions": [region.to_json() for region in self.regions]}


@dataclass(frozen=True, slots=True)
class Autotag:
    """
    Infer a structure tree for an untagged PDF, so screen readers can follow it. PDF/UA requires one.

    https://gotenberg.dev/docs/pdf/autotag
    """

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        return {"op": "autotag"}


@dataclass(frozen=True, slots=True)
class Render:
    """
    Draw pages as images. Upstream requires this to be the last stage.

    https://gotenberg.dev/docs/pdf/render

    The response is the image alone when render is the only stage, otherwise a ZIP holding the PDF and the images.

    Args:
        pages (str | None): The pages to draw. Upstream defaults to all.
        dpi (int | None): The resolution, at least 1. Upstream defaults to 150.
        format (RenderFormat | None): The image format. Upstream defaults to png.
        quality (int | None): JPEG only, from 1 to 100. Upstream answers 400 with png.
    """

    pages: str | None = None
    dpi: int | None = None
    format: RenderFormat | None = None
    quality: int | None = None

    def __post_init__(self) -> None:
        if self.dpi is not None and self.dpi < 1:
            msg = "Render 'dpi' must be at least 1"
            raise ValueError(msg)
        if self.quality is not None:
            if self.format is not RenderFormat.JPEG:
                msg = "Render 'quality' applies only to the jpeg format"
                raise ValueError(msg)
            if not 1 <= self.quality <= MAX_JPEG_QUALITY:
                msg = "Render 'quality' must be between 1 and 100"
                raise ValueError(msg)

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        stage: dict[str, JsonValue] = {"op": "render"}
        if self.pages is not None:
            stage["pages"] = self.pages
        if self.dpi is not None:
            stage["dpi"] = self.dpi
        if self.format is not None:
            stage["format"] = self.format.value
        if self.quality is not None:
            stage["quality"] = self.quality
        return stage
