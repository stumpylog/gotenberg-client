# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
from dataclasses import dataclass
from pathlib import Path

from gotenberg_client.options import StampFont
from gotenberg_client.stages._protocol import JsonValue
from gotenberg_client.stages._protocol import StageFiles


def _check_opacity(stage: str, opacity: float | None) -> None:
    if opacity is not None and not 0 <= opacity <= 1:
        msg = f"{stage} 'opacity' must be between 0 and 1"
        raise ValueError(msg)


def _placement(
    stage: dict[str, JsonValue],
    *,
    pages: str | None,
    x: float | None,
    y: float | None,
    opacity: float | None,
    rotation: float | None,
) -> None:
    if pages is not None:
        stage["pages"] = pages
    if x is not None:
        stage["x"] = x
    if y is not None:
        stage["y"] = y
    if opacity is not None:
        stage["opacity"] = opacity
    if rotation is not None:
        stage["rotation"] = rotation


@dataclass(frozen=True, slots=True)
class StampText:
    """
    Draw a line of text over pages.

    https://gotenberg.dev/docs/pdf/stamp-text

    Args:
        text (str): The text to draw.
        pages (str | None): The pages to stamp. Upstream defaults to all.
        x (float | None): Points from the left edge. Upstream defaults to 0.
        y (float | None): Points from the bottom edge. Upstream defaults to 0.
        font_size (float | None): The size in points, greater than 0. Upstream defaults to 12.
        font (StampFont | None): One of the 14 standard PDF fonts. Upstream defaults to Helvetica.
        color (str | None): The color as `#rrggbb`. Upstream defaults to `#000000`.
        opacity (float | None): From 0 to 1. Unset, or 0, draws the text opaque.
        rotation (float | None): Degrees counter-clockwise around x and y.
    """

    text: str
    pages: str | None = None
    x: float | None = None
    y: float | None = None
    font_size: float | None = None
    font: StampFont | None = None
    color: str | None = None
    opacity: float | None = None
    rotation: float | None = None

    def __post_init__(self) -> None:
        if self.font_size is not None and self.font_size <= 0:
            msg = "StampText 'font_size' must be greater than 0"
            raise ValueError(msg)
        _check_opacity("StampText", self.opacity)

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        stage: dict[str, JsonValue] = {"op": "stamp-text", "text": self.text}
        _placement(stage, pages=self.pages, x=self.x, y=self.y, opacity=self.opacity, rotation=self.rotation)
        if self.font_size is not None:
            stage["fontSize"] = self.font_size
        if self.font is not None:
            stage["font"] = self.font.value
        if self.color is not None:
            stage["color"] = self.color
        return stage


@dataclass(frozen=True, slots=True)
class StampImage:
    """
    Draw an uploaded PNG or JPEG image over pages.

    https://gotenberg.dev/docs/pdf/stamp-image

    Upstream checks the upload's extension, so the image needs a `.png`, `.jpg` or `.jpeg` name. A `Path`
    uses its own name unless `name` is given, bytes need `name`.

    Args:
        image (Path | bytes): The image to draw.
        name (str | None): The upload name, with its extension. Required for bytes.
        pages (str | None): The pages to stamp. Upstream defaults to all.
        x (float | None): Points from the left of the page to the image's left edge. Upstream defaults to 0.
        y (float | None): Points from the bottom of the page to the image's bottom edge. Upstream defaults to 0.
        width (float | None): In points. Set width or height to keep the proportions, neither draws each pixel as a
            point.
        height (float | None): In points.
        opacity (float | None): From 0 to 1. Unset, or 0, draws the image opaque.
        rotation (float | None): Degrees counter-clockwise around x and y.
    """

    image: Path | bytes
    name: str | None = None
    pages: str | None = None
    x: float | None = None
    y: float | None = None
    width: float | None = None
    height: float | None = None
    opacity: float | None = None
    rotation: float | None = None

    def __post_init__(self) -> None:
        if isinstance(self.image, bytes) and not self.name:
            msg = "StampImage needs a name when the image is bytes"
            raise ValueError(msg)
        if self.width is not None and self.width <= 0:
            msg = "StampImage 'width' must be greater than 0"
            raise ValueError(msg)
        if self.height is not None and self.height <= 0:
            msg = "StampImage 'height' must be greater than 0"
            raise ValueError(msg)
        _check_opacity("StampImage", self.opacity)

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:
        name = self.name if self.name else self.image.name if isinstance(self.image, Path) else ""
        stage: dict[str, JsonValue] = {"op": "stamp-image", "image": files.add(self.image, name=name)}
        _placement(stage, pages=self.pages, x=self.x, y=self.y, opacity=self.opacity, rotation=self.rotation)
        if self.width is not None:
            stage["width"] = self.width
        if self.height is not None:
            stage["height"] = self.height
        return stage


@dataclass(frozen=True, slots=True)
class StampPdf:
    """
    Draw a page of another uploaded PDF over pages: a letterhead, a seal.

    https://gotenberg.dev/docs/pdf/stamp-pdf

    Args:
        source (Path | bytes): The PDF to draw.
        source_page (int | None): The page of source to draw. Upstream defaults to 1.
        pages (str | None): The pages to stamp. Upstream defaults to all.
        x (float | None): Points from the left of the page to the left edge. Upstream defaults to 0.
        y (float | None): Points from the bottom of the page to the bottom edge. Upstream defaults to 0.
        scale (float | None): The scale factor, greater than 0. Upstream defaults to 1.
        opacity (float | None): From 0 to 1. Unset, or 0, draws the page opaque.
        rotation (float | None): Degrees counter-clockwise around x and y.
    """

    source: Path | bytes
    source_page: int | None = None
    pages: str | None = None
    x: float | None = None
    y: float | None = None
    scale: float | None = None
    opacity: float | None = None
    rotation: float | None = None

    def __post_init__(self) -> None:
        if self.source_page is not None and self.source_page < 1:
            msg = "StampPdf 'source_page' must be at least 1"
            raise ValueError(msg)
        if self.scale is not None and self.scale <= 0:
            msg = "StampPdf 'scale' must be greater than 0"
            raise ValueError(msg)
        _check_opacity("StampPdf", self.opacity)

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:
        stage: dict[str, JsonValue] = {"op": "stamp-pdf", "source": files.add(self.source)}
        if self.source_page is not None:
            stage["sourcePage"] = self.source_page
        _placement(stage, pages=self.pages, x=self.x, y=self.y, opacity=self.opacity, rotation=self.rotation)
        if self.scale is not None:
            stage["scale"] = self.scale
        return stage
