# SPDX-FileCopyrightText: 2023-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
import dataclasses
import enum
import json
from typing import Final
from typing import Literal
from typing import TypedDict

from gotenberg_client._typing_compat import StrEnum
from gotenberg_client._utils import bool_to_form
from gotenberg_client._utils import optional_to_form


class _CookieJarDictRequired(TypedDict):
    name: str
    value: str
    domain: str


class CookieJarDict(_CookieJarDictRequired, total=False):
    """TypedDict for the return value of :meth:`CookieJar.asdict`."""

    path: str
    secure: bool
    httpOnly: bool
    sameSite: str


@dataclasses.dataclass(slots=True)
class CookieJar:
    """
    A cookie to send with Chromium requests.

    See https://gotenberg.dev/docs/routes#cookies-chromium

    Attributes:
        name (str): The cookie name.
        value (str): The cookie value.
        domain (str): The domain the cookie applies to.
        path (str | None): The URL path the cookie applies to.
        secure (bool | None): Whether the cookie is only sent over HTTPS.
        http_only (bool | None): Whether the cookie is inaccessible to JavaScript.
        same_site (str | None): SameSite policy — ``"Strict"``, ``"Lax"``, or ``"None"``.
    """

    name: str
    value: str
    domain: str
    path: str | None = None
    secure: bool | None = None
    http_only: bool | None = None
    same_site: Literal["Strict", "Lax", "None"] | None = None

    def asdict(self) -> CookieJarDict:
        data: CookieJarDict = {
            "name": self.name,
            "value": self.value,
            "domain": self.domain,
        }
        if self.path:
            data["path"] = self.path
        if self.secure:
            data["secure"] = self.secure
        if self.http_only:
            data["httpOnly"] = self.http_only
        if self.same_site:
            data["sameSite"] = self.same_site
        return data


@enum.unique
class MeasurementUnitType(StrEnum):
    """
    Represents the different units of measurement for sizes.

    Attributes:
        Undefined: Indicates that no unit is specified. (Gotenberg will use inches )
        Points: Represents points (1/72 of an inch).
        Pixels: Represents pixels.
        Inches: Represents inches.
        Millimeters: Represents millimeters.
        Centimeters: Represents centimeters.
        Percent: Represents a percentage relative to the page size.
    """

    Undefined = "none"
    Points = "pt"
    Pixels = "px"
    Inches = "in"
    Millimeters = "mm"
    Centimeters = "cm"
    Percent = "pc"


@dataclasses.dataclass(slots=True)
class Measurement:
    """
    Represents a value with a specified unit of measurement.

    Attributes:
        value (float or int): The numerical value of the measurement.
        unit (MeasurementUnitType): The unit of measurement for the measurement.
    """

    value: float | int
    unit: MeasurementUnitType = MeasurementUnitType.Undefined

    def to_form(self, name: str) -> dict[str, str]:
        """
        Converts this Measurement object to a dictionary suitable for form data.

        Returns:
            A dictionary containing the name with the formatted measurement value, according to the
            defined units of the measurement
        """

        if self.unit == MeasurementUnitType.Undefined:
            return optional_to_form(self.value, name)
        else:
            # Fail to see how mypy thinks this is "Any"
            return optional_to_form(f"{self.value}{self.unit.value}", name)  # type: ignore[misc]


@enum.unique
class PdfAFormat(StrEnum):
    """
    Represents the PDF/A archival formats supported by Gotenberg 9.

    The value of each member is the name Gotenberg expects on the wire. The v1 routes accept
    only A1b, A2b and A3b, the Gotenberg 9 `remediate` stage accepts all eleven.

    Documentation:
      - https://gotenberg.dev/docs/pdf/remediate

    Attributes:
        A1a: PDF/A-1a (deprecated for the v1 routes).
        A1b: PDF/A-1b.
        A2a: PDF/A-2a.
        A2b: PDF/A-2b.
        A2u: PDF/A-2u.
        A3a: PDF/A-3a.
        A3b: PDF/A-3b.
        A3u: PDF/A-3u.
        A4: PDF/A-4.
        A4e: PDF/A-4e.
        A4f: PDF/A-4f.
    """

    A1a = "PDF/A-1a"
    A1b = "PDF/A-1b"
    A2a = "PDF/A-2a"
    A2b = "PDF/A-2b"
    A2u = "PDF/A-2u"
    A3a = "PDF/A-3a"
    A3b = "PDF/A-3b"
    A3u = "PDF/A-3u"
    A4 = "PDF/A-4"
    A4e = "PDF/A-4e"
    A4f = "PDF/A-4f"

    def to_form(self) -> dict[str, str]:
        """
        Converts this PdfAFormat enum value to a dictionary suitable for form data.

        Returns:
            A dictionary containing a single key-value pair with the key "pdfa" and the corresponding format name
            as the value.
            If the format is the deprecated A1a, warns and returns an empty dictionary.
        """

        # Warn about deprecated format usage (ideally move outside this method)
        if self is PdfAFormat.A1a:
            import warnings  # noqa: PLC0415

            warnings.warn(
                "PDF Format PDF/A-1a is deprecated",
                DeprecationWarning,
                stacklevel=2,
            )
            return {}
        return {"pdfa": self.value}  # type: ignore[misc]


@enum.unique
class PdfUaFormat(StrEnum):
    """
    The PDF/UA accessibility profiles Gotenberg 9 can remediate to.

    Documentation:
      - https://gotenberg.dev/docs/pdf/remediate

    Attributes:
        UA1: PDF/UA-1.
        UA2: PDF/UA-2.
    """

    UA1 = "PDF/UA-1"
    UA2 = "PDF/UA-2"


@enum.unique
class FacturXLevel(StrEnum):
    """
    The Factur-X conformance levels, used when the `remediate` stage embeds an invoice XML.

    Documentation:
      - https://gotenberg.dev/docs/pdf/remediate
    """

    MINIMUM = "MINIMUM"
    BASIC_WL = "BASIC WL"
    BASIC = "BASIC"
    EN_16931 = "EN 16931"
    EXTENDED = "EXTENDED"
    XRECHNUNG = "XRECHNUNG"


@enum.unique
class StampFont(StrEnum):
    """
    The 14 standard PDF fonts the `stamp-text` stage can draw with.

    Documentation:
      - https://gotenberg.dev/docs/pdf/stamp-text
    """

    HELVETICA = "Helvetica"
    HELVETICA_BOLD = "Helvetica-Bold"
    HELVETICA_OBLIQUE = "Helvetica-Oblique"
    HELVETICA_BOLD_OBLIQUE = "Helvetica-BoldOblique"
    TIMES_ROMAN = "Times-Roman"
    TIMES_BOLD = "Times-Bold"
    TIMES_ITALIC = "Times-Italic"
    TIMES_BOLD_ITALIC = "Times-BoldItalic"
    COURIER = "Courier"
    COURIER_BOLD = "Courier-Bold"
    COURIER_OBLIQUE = "Courier-Oblique"
    COURIER_BOLD_OBLIQUE = "Courier-BoldOblique"
    SYMBOL = "Symbol"
    ZAPF_DINGBATS = "ZapfDingbats"


@enum.unique
class RenderFormat(StrEnum):
    """
    The image formats the `render` stage can draw pages as.

    Documentation:
      - https://gotenberg.dev/docs/pdf/render
    """

    PNG = "png"
    JPEG = "jpeg"


@enum.unique
class PageOrientation(enum.Enum):
    """
    Represents the possible orientations for a page in Gotenberg.

    Attributes:
        Landscape: Horizontal page orientation.
        Portrait: Vertical page orientation.
    """

    Landscape = enum.auto()
    Portrait = enum.auto()

    def to_form(self) -> dict[str, str]:
        """
        Converts this PageOrientation enum value to a dictionary suitable for form data.

        Returns:
            A dictionary containing a single key-value pair with the key "orientation"
            and the corresponding Gotenberg value ("landscape" or "portrait") as the value.
        """

        orientation_mapping: Final[dict[PageOrientation, dict[str, str]]] = {
            PageOrientation.Landscape: bool_to_form("landscape", True),
            PageOrientation.Portrait: bool_to_form("landscape", False),
        }

        return orientation_mapping[self]


@enum.unique
class PaperSize(StrEnum):
    """
    A named paper size for the Gotenberg 9 `paperSize` form field.

    Chromium prints on Letter when no size is given. `paperWidth` and `paperHeight` (see `PageSize`)
    override one side of the named size.
    """

    A3 = "A3"
    A4 = "A4"
    A5 = "A5"
    B4 = "B4"
    B5 = "B5"
    Letter = "Letter"
    Legal = "Legal"
    Tabloid = "Tabloid"

    def to_form(self) -> dict[str, str]:
        return {"paperSize": self.value}


@dataclasses.dataclass(slots=True)
class PageSize:
    """
    Represents the dimensions of a page in Gotenberg.

    Attributes:
        width (Optional[Measurement]): The width of the page.
        height (Optional[Measurement]): The height of the page.
    """

    width: Measurement | None = None
    height: Measurement | None = None

    def to_form(self) -> dict[str, str]:
        """
        Converts this PageSize object to a dictionary suitable for form data.

        Returns:
            A dictionary containing the "paperWidth" and "paperHeight" keys with their corresponding values,
            if they are not None.
        """
        data: dict[str, str] = {}
        for field, name in [(self.width, "paperWidth"), (self.height, "paperHeight")]:
            if field:
                data.update(field.to_form(name))
        return data


@dataclasses.dataclass(slots=True)
class PageMarginsType:
    """
    Represents the margins for a page in Gotenberg.

    Attributes:
        top (Optional[Measurement]): The top margin of the page.
        bottom (Optional[Measurement]): The bottom margin of the page.
        left (Optional[Measurement]): The left margin of the page.
        right (Optional[Measurement]): The right margin of the page.
    """

    top: Measurement | None = None
    bottom: Measurement | None = None
    left: Measurement | None = None
    right: Measurement | None = None

    def to_form(self) -> dict[str, str]:
        """
        Converts this PageMarginsType object to a dictionary suitable for form data.

        Returns:
            A dictionary containing key-value pairs for each margin property with their corresponding Gotenberg names
            (e.g., "marginTop", "marginBottom", etc.) and the formatted margin values as strings.
        """

        form_data = {}
        margin_names = ["marginTop", "marginBottom", "marginLeft", "marginRight"]

        for margin, name in zip([self.top, self.bottom, self.left, self.right], margin_names, strict=True):
            if margin:
                form_data.update(margin.to_form(name))

        return form_data


@enum.unique
class TrappedStatus(StrEnum):
    """
    Valid values for the PDF ``Trapped`` metadata key.

    Attributes:
        TRUE: Trapping has been applied to the document.
        FALSE: Trapping has not been applied.
        UNKNOWN: Trapping status is unknown.
    """

    TRUE = "True"
    FALSE = "False"
    UNKNOWN = "Unknown"


@enum.unique
class WatermarkStampSource(str, enum.Enum):
    """
    Source type for watermark or stamp content.

    Attributes:
        Text: Watermark/stamp content is plain text.
        Image: Watermark/stamp content is an image file.
        Pdf: Watermark/stamp content is a PDF file.
    """

    Text = "text"
    Image = "image"
    Pdf = "pdf"


@enum.unique
class RotateAngle(str, enum.Enum):
    """
    Valid rotation angles in degrees.

    Attributes:
        Clockwise90: Rotate 90 degrees clockwise.
        Clockwise180: Rotate 180 degrees.
        Clockwise270: Rotate 270 degrees clockwise (90 degrees counter-clockwise).
    """

    Clockwise90 = "90"
    Clockwise180 = "180"
    Clockwise270 = "270"


@dataclasses.dataclass(slots=True)
class WatermarkStampOptions:
    """
    Advanced options for watermark/stamp rendering.
    Field names and semantics depend on the configured PDF engine (pdfcpu by default).
    See https://gotenberg.dev/docs/manipulate-pdfs/watermark-pdfs for details.

    Attributes:
        font (str | None): Font name for text watermarks/stamps.
        points (int | None): Font size in points.
        color (str | None): Font color as a hex string (e.g. ``"#FF0000"``).
        rotation (int | None): Rotation angle in degrees.
        opacity (float | None): Opacity between 0.0 (transparent) and 1.0 (opaque).
        scale (float | None): Scale factor relative to the page size.
    """

    font: str | None = None
    points: int | None = None
    color: str | None = None
    rotation: int | None = None
    opacity: float | None = None
    scale: float | None = None

    def to_json(self) -> str:
        data: dict[str, str | int | float] = {}
        if self.font is not None:
            data["font"] = self.font
        if self.points is not None:
            data["points"] = self.points
        if self.color is not None:
            data["color"] = self.color
        if self.rotation is not None:
            data["rotation"] = self.rotation
        if self.opacity is not None:
            data["opacity"] = self.opacity
        if self.scale is not None:
            data["scale"] = self.scale
        return json.dumps(data)


@enum.unique
class InitialView(StrEnum):
    """
    Controls which side panel the PDF viewer opens on initial display.

    Used with the LibreOffice route's `initial_view()` method. The value of each member is the
    string Gotenberg 9 expects on the wire.

    Attributes:
        DEFAULT: Use the viewer default.
        OUTLINE: Show the document outline/bookmarks panel.
        THUMBNAILS: Show the page thumbnails panel.
    """

    DEFAULT = "default"
    OUTLINE = "outline"
    THUMBNAILS = "thumbnails"


@enum.unique
class MagnificationOption(StrEnum):
    """
    Controls how the PDF viewer fits the page on initial display.

    Used with the LibreOffice route's `magnification()` method. The value of each member is the
    string Gotenberg 9 expects on the wire.

    Attributes:
        DEFAULT: Use the viewer default.
        FIT_WINDOW: Fit the entire page in the window.
        FIT_WIDTH: Fit the page width in the window.
        FIT_VISIBLE: Fit the visible content of the page in the window.
        ZOOM: Use the percent set with the route's `zoom()` method.
    """

    DEFAULT = "default"
    FIT_WINDOW = "fitWindow"
    FIT_WIDTH = "fitWidth"
    FIT_VISIBLE = "fitVisible"
    ZOOM = "zoom"


@enum.unique
class PageLayout(StrEnum):
    """
    Controls how the PDF viewer lays the pages out on initial display.

    Used with the LibreOffice route's `page_layout()` method. The value of each member is the
    string Gotenberg 9 expects on the wire.

    Attributes:
        DEFAULT: Use the viewer default.
        SINGLE_PAGE: Display one page at a time.
        ONE_COLUMN: Display pages in a continuous vertical column.
        TWO_COLUMN_RIGHT: Display two pages side by side, the first page on the right. LibreOffice
            cannot put it on the left.
    """

    DEFAULT = "default"
    SINGLE_PAGE = "singlePage"
    ONE_COLUMN = "oneColumn"
    TWO_COLUMN_RIGHT = "twoColumnRight"


class _DownloadFromUrlDictRequired(TypedDict):
    url: str


class DownloadFromUrlDict(_DownloadFromUrlDictRequired, total=False):
    """TypedDict for the return value of :meth:`DownloadFromUrl.asdict`."""

    extraHttpHeaders: dict[str, str]
    filename: str


@dataclasses.dataclass(slots=True)
class DownloadFromUrl:
    """
    Instructs Gotenberg to fetch a file from a URL instead of a direct upload.
    See https://gotenberg.dev/docs/getting-started/requests for details.

    Gotenberg names each downloaded file by ``filename``, else by the ``Content-Disposition`` header of the
    response, else by the end of the URL path when it has an extension. Nothing naming the file answers 400.

    Attributes:
        url (str): Absolute ``http`` or ``https`` URL of the file.
        extra_http_headers (dict[str, str] | None): Extra HTTP headers to send when fetching
            this URL.
        filename (str | None): The name to give the downloaded file, for a server that sends no
            ``Content-Disposition`` header.
    """

    url: str
    extra_http_headers: dict[str, str] | None = None
    filename: str | None = None

    def asdict(self) -> DownloadFromUrlDict:
        data: DownloadFromUrlDict = {"url": self.url}
        if self.extra_http_headers:
            data["extraHttpHeaders"] = self.extra_http_headers
        if self.filename is not None:
            data["filename"] = self.filename
        return data
