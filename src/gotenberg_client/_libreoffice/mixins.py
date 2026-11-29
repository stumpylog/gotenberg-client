# SPDX-FileCopyrightText: 2025-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0

import logging
import re
from typing import Final
from typing import Literal

from gotenberg_client._typing_compat import Self
from gotenberg_client._utils import bool_to_form
from gotenberg_client.options import InitialView
from gotenberg_client.options import MagnificationOption
from gotenberg_client.options import PageLayout
from gotenberg_client.options import PageOrientation
from gotenberg_client.options import PageSize
from gotenberg_client.options import PaperSize
from gotenberg_client.options import PdfAFormat
from gotenberg_client.options import PdfUaFormat

logger = logging.getLogger(__name__)


class LibreOfficePagePropertiesMixin:
    """
    Provides configuration options for LibreOffice page properties in PDF conversion.

    Controls page orientation, ranges, bookmarks, notes, and various export options.

    See https://gotenberg.dev/docs/routes#page-properties-libreoffice
    """

    def password(self, password: str) -> Self:
        """
        Sets password for password-protected documents.

        Args:
            password (str): Document password for accessing protected content.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update({"password": password})  # type: ignore[attr-defined,misc]
        return self

    def orient(self, orient: PageOrientation) -> Self:
        """
        Sets the page orientation for conversion.

        Args:
            orient (PageOrientation): Either PageOrientation.Portrait or PageOrientation.Landscape.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(orient.to_form())  # type: ignore[attr-defined,misc]
        return self

    def paper_size(self, paper_size: PaperSize) -> Self:
        """
        Sets the named paper size for every page.

        Without it, each document keeps the page size it defines.

        Args:
            paper_size (PaperSize): A `PaperSize` member, such as `PaperSize.A4`.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(paper_size.to_form())  # type: ignore[attr-defined,misc]
        return self

    def size(self, size: PageSize) -> Self:
        """
        Sets a custom page width and height for every page.

        Each overrides one side of the `paper_size`. Without a `paper_size`, set both the width and the height.

        Args:
            size (PageSize): The width and height, with units.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(size.to_form())  # type: ignore[attr-defined,misc]
        return self

    def native_pages(self, pages: str) -> Self:
        """
        Specifies which pages LibreOffice exports, in LibreOffice's syntax.

        Args:
            pages (str): Page range string (e.g., "1-5,8,11-13").

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update({"nativePages": pages})  # type: ignore[attr-defined,misc]
        return self

    def update_indexes(self, *, update_indexes: bool = False) -> Self:
        """
        Controls whether document indexes should be updated.

        Args:
            update_indexes (bool): Whether to update document indexes.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(bool_to_form("updateIndexes", update_indexes))  # type: ignore[attr-defined,misc]
        return self

    def export_form_fields(self, *, export_form_fields: bool = False) -> Self:
        """
        Controls whether form fields should be exported.

        Args:
            export_form_fields (bool): Whether to export form fields.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(bool_to_form("exportFormFields", export_form_fields))  # type: ignore[attr-defined,misc]
        return self

    def allow_duplicate_form_fields(self, *, allow_duplicate_form_fields: bool = False) -> Self:
        """
        Controls whether duplicate form field names are allowed.

        Args:
            allow_duplicate_form_fields (bool): Whether to allow duplicate field names.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(bool_to_form("allowDuplicateFieldNames", allow_duplicate_form_fields))  # type: ignore[attr-defined,misc]
        return self

    def native_bookmarks(self, *, generate: bool) -> Self:
        """
        Controls whether LibreOffice exports the document's bookmarks, built from its headings.

        Args:
            generate (bool): Whether to export bookmarks.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(bool_to_form("nativeBookmarks", generate))  # type: ignore[attr-defined,misc]
        return self

    def native_tagged_pdf(self, *, generate: bool) -> Self:
        """
        Controls whether LibreOffice writes a tagged PDF, without declaring PDF/UA.

        Args:
            generate (bool): Whether to write a tagged PDF.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(bool_to_form("nativeTaggedPdf", generate))  # type: ignore[attr-defined,misc]
        return self

    def export_bookmarks_to_pdf_destination(self, *, export_bookmarks_to_pdf_destination: bool = False) -> Self:
        """
        Controls whether bookmarks should be exported as PDF destinations.

        Args:
            export_bookmarks_to_pdf_destination (bool): Whether to convert bookmarks to PDF destinations.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(bool_to_form("exportBookmarksToPdfDestination", export_bookmarks_to_pdf_destination))  # type: ignore[attr-defined,misc]
        return self

    def export_notes(self, *, export_notes: bool = False) -> Self:
        """
        Controls whether document notes should be exported.

        Args:
            export_notes (bool): Whether to export notes.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(bool_to_form("exportNotes", export_notes))  # type: ignore[attr-defined,misc]
        return self

    def export_notes_pages(self, *, export_notes_pages: bool = False) -> Self:
        """
        Controls whether notes pages should be exported.

        Args:
            export_notes_pages (bool): Whether to export notes pages.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(bool_to_form("exportNotesPages", export_notes_pages))  # type: ignore[attr-defined,misc]
        return self

    def export_only_notes_pages(self, *, export_only_notes_pages: bool = False) -> Self:
        """
        Controls whether only notes pages should be exported.

        Args:
            export_only_notes_pages (bool): Whether to export only notes pages.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(bool_to_form("exportOnlyNotesPages", export_only_notes_pages))  # type: ignore[attr-defined,misc]
        return self

    def export_notes_in_margin(self, *, export_notes_in_margin: bool = False) -> Self:
        """
        Controls whether notes should be exported in the margin.

        Args:
            export_notes_in_margin (bool): Whether to export notes in margin.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(bool_to_form("exportNotesInMargin", export_notes_in_margin))  # type: ignore[attr-defined,misc]
        return self

    def convert_ooo_target_to_pdf_target(self, *, convert_ooo_target_to_pdf_target: bool = False) -> Self:
        """
        Controls that target documents with .od[tpgs] extension, will have that extension changed to .pdf when the
        link is exported to PDF

        Args:
            convert_ooo_target_to_pdf_target (bool): Whether to convert OOo targets to PDF.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(bool_to_form("convertOooTargetToPdfTarget", convert_ooo_target_to_pdf_target))  # type: ignore[attr-defined,misc]
        return self

    def export_links_relative_fsys(self, *, export_links_relative_fsys: bool = False) -> Self:
        """
        Controls whether links relative to the filesystem should be exported.

        Args:
            export_links_relative_fsys (bool): Whether to export filesystem-relative links.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(bool_to_form("exportLinksRelativeFsys", export_links_relative_fsys))  # type: ignore[attr-defined,misc]
        return self

    def export_hidden_slides(self, *, export_hidden_slides: bool = False) -> Self:
        """
        Controls whether hidden slides should be exported (for presentations).

        Args:
            export_hidden_slides (bool): Whether to export hidden slides.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(bool_to_form("exportHiddenSlides", export_hidden_slides))  # type: ignore[attr-defined,misc]
        return self

    def skip_empty_pages(self, *, skip_empty_pages: bool = False) -> Self:
        """
        Controls whether empty pages should be skipped.

        Args:
            skip_empty_pages (bool): Whether to skip empty pages.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(bool_to_form("skipEmptyPages", skip_empty_pages))  # type: ignore[attr-defined,misc]
        return self

    def add_original_document_as_stream(self, *, add_original_document_as_stream: bool = False) -> Self:
        """
        Controls whether the original document should be added as a stream.

        Args:
            add_original_document_as_stream (bool): Whether to add original document as stream.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(bool_to_form("addOriginalDocumentAsStream", add_original_document_as_stream))  # type: ignore[attr-defined,misc]
        return self

    def single_page(self, *, use_single_page: bool) -> Self:
        """
        Controls whether each sheet of a spreadsheet is put on one page.

        Args:
            use_single_page (bool): Whether each sheet becomes a single page.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(bool_to_form("singlePage", use_single_page))  # type: ignore[attr-defined,misc]
        return self

    def export_placeholders(self, *, export_placeholders: bool = False) -> Self:
        """
        Controls whether placeholder fields should be exported to PDF.
        """
        self._form_data.update(bool_to_form("exportPlaceholders", export_placeholders))  # type: ignore[attr-defined,misc]
        return self


class LibreOfficeNativePdfMixin:
    """
    PDF/A and PDF/UA written by LibreOffice itself.

    The `remediate` stage reaches every other level, after the conversion.
    See https://gotenberg.dev/docs/libreoffice/convert#make-it-archival
    """

    _NATIVE_PDFA: Final[frozenset[PdfAFormat]] = frozenset(
        {PdfAFormat.A1b, PdfAFormat.A2b, PdfAFormat.A3b, PdfAFormat.A4},
    )

    def native_pdfa(self, pdfa: PdfAFormat) -> Self:
        """
        Has LibreOffice export PDF/A.

        Args:
            pdfa (PdfAFormat): One of PDF/A-1b, PDF/A-2b, PDF/A-3b or PDF/A-4.

        Returns:
            Self: This object for method chaining.

        Raises:
            ValueError: For any other PDF/A level. Use the `Remediate` stage for those.
        """
        if pdfa not in self._NATIVE_PDFA:
            supported = ", ".join(str(x) for x in PdfAFormat if x in self._NATIVE_PDFA)
            msg = (
                f"LibreOffice exports only {supported} itself, not {pdfa.value}. "
                "Add a Remediate stage to reach the other PDF/A levels."
            )
            raise ValueError(msg)
        self._form_data.update({"nativePdfa": pdfa.value})  # type: ignore[attr-defined,misc]
        return self

    def native_pdfua(self, pdfua: PdfUaFormat) -> Self:
        """
        Has LibreOffice export PDF/UA.

        With `native_pdfa`, the document needs a title (add a `SetMetadata` stage), and PDF/A-4 answers 400.

        Args:
            pdfua (PdfUaFormat): `PdfUaFormat.UA1`.

        Returns:
            Self: This object for method chaining.

        Raises:
            ValueError: For PDF/UA-2. Use the `Remediate` stage for that.
        """
        if pdfua is not PdfUaFormat.UA1:
            msg = f"LibreOffice exports only {PdfUaFormat.UA1!s} itself, not {pdfua!s}. Add a Remediate stage."
            raise ValueError(msg)
        self._form_data.update({"nativePdfua": pdfua.value})  # type: ignore[attr-defined,misc]
        return self


class LibreOfficeNativeWatermarkMixin:
    """
    LibreOffice-native watermark fields that use LibreOffice's own watermarking engine.

    The `StampText` stage does the same job on the PDF afterwards, the same way for every route.
    See https://gotenberg.dev/docs/libreoffice/convert#native-fields-or-stages
    """

    _HEX_COLOR: Final[re.Pattern[str]] = re.compile(r"#[0-9a-fA-F]{6}")

    def native_watermark_text(self, text: str) -> Self:
        """Center watermark text rendered by LibreOffice. Set it or the tiled text, not both."""
        self._form_data.update({"nativeWatermarkText": text})  # type: ignore[attr-defined,misc]
        return self

    def native_watermark_color(self, color: str) -> Self:
        """
        The watermark text color.

        Args:
            color (str): The color as `#rrggbb`, for example `#808080`.

        Raises:
            ValueError: If the color is not a `#rrggbb` string.
        """
        if self._HEX_COLOR.fullmatch(color) is None:
            msg = f"native watermark color must be a #rrggbb string, got {color!r}"
            raise ValueError(msg)
        self._form_data.update({"nativeWatermarkColor": color})  # type: ignore[attr-defined,misc]
        return self

    def native_watermark_font_size(self, size: int) -> Self:
        """The watermark font size in points. Without it, the text spans the page."""
        self._form_data.update({"nativeWatermarkFontSize": str(size)})  # type: ignore[attr-defined,misc]
        return self

    def native_watermark_rotation(self, degrees: float) -> Self:
        """The watermark angle in degrees, counter-clockwise: 0 draws the text across the page."""
        self._form_data.update({"nativeWatermarkRotation": str(degrees)})  # type: ignore[attr-defined,misc]
        return self

    def native_watermark_font(self, font: str) -> Self:
        """The watermark font name."""
        self._form_data.update({"nativeWatermarkFont": font})  # type: ignore[attr-defined,misc]
        return self

    def native_tiled_watermark_text(self, text: str) -> Self:
        """
        Tiled watermark text repeated across the page.

        Set it or `native_watermark_text`, not both. The size, color, font and rotation apply to
        `native_watermark_text` only.
        """
        self._form_data.update({"nativeTiledWatermarkText": text})  # type: ignore[attr-defined,misc]
        return self


class LibreOfficeCompressOptionsMixin:
    """
    Provides image compression options for LibreOffice PDF conversion.

    Controls lossless compression, quality levels, and resolution settings.

    See https://gotenberg.dev/docs/libreoffice/convert
    """

    _QUALITY_MAX: Final[int] = 100
    _QUALITY_MIN: Final[int] = 1

    def native_lossless_image_compression(self, *, lossless: bool) -> Self:
        """
        Controls whether LibreOffice compresses images losslessly instead of as JPEG.

        Args:
            lossless (bool): Whether to use lossless compression.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(bool_to_form("nativeLosslessImageCompression", lossless))  # type: ignore[attr-defined,misc]
        return self

    def native_quality(self, quality: int) -> Self:
        """
        Sets the image quality level for compression.

        Args:
            quality (int): Quality level from 1 (lowest) to 100 (highest).

        Returns:
            Self: This object for method chaining.

        Note:
            Values outside the valid range will be clamped.
        """

        if quality > self._QUALITY_MAX:
            logger.warning(f"quality {quality} is above {self._QUALITY_MAX}, resetting to {self._QUALITY_MAX}")
            quality = self._QUALITY_MAX
        elif quality < self._QUALITY_MIN:
            logger.warning(f"quality {quality} is below {self._QUALITY_MIN}, resetting to {self._QUALITY_MIN}")
            quality = self._QUALITY_MIN

        self._form_data.update({"nativeQuality": str(quality)})  # type: ignore[attr-defined,misc]
        return self

    def native_reduce_image_resolution(self, *, reduce: bool) -> Self:
        """
        Controls whether LibreOffice downsamples images to the maximum image resolution.

        Args:
            reduce (bool): Whether to reduce image resolution.

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update(bool_to_form("nativeReduceImageResolution", reduce))  # type: ignore[attr-defined,misc]
        return self

    def native_max_image_resolution(self, max_resolution: Literal[75, 150, 300, 600, 1200]) -> Self:
        """
        Sets the maximum image resolution.

        Args:
            max_resolution: Maximum resolution in DPI (must be one of: 75, 150, 300, 600, 1200).

        Returns:
            Self: This object for method chaining.
        """
        self._form_data.update({"nativeMaxImageResolution": str(max_resolution)})  # type: ignore[attr-defined,misc]
        return self


class LibreOfficeViewerPreferencesMixin:
    """
    PDF viewer preferences set by LibreOffice during conversion.
    See https://gotenberg.dev/docs/convert-with-libreoffice/convert-to-pdf
    """

    def initial_view(self, view: InitialView) -> Self:
        """Set which side panel the PDF viewer opens (default, outline, or thumbnails)."""
        self._form_data.update({"initialView": view.value})  # type: ignore[attr-defined,misc]
        return self

    def initial_page(self, page: int) -> Self:
        self._form_data.update({"initialPage": str(page)})  # type: ignore[attr-defined,misc]
        return self

    def magnification(self, magnification: MagnificationOption) -> Self:
        """Set how the PDF viewer fits the page. With `MagnificationOption.ZOOM`, `zoom` gives the percent."""
        self._form_data.update({"magnification": magnification.value})  # type: ignore[attr-defined,misc]
        return self

    def zoom(self, zoom_percent: int) -> Self:
        self._form_data.update({"zoom": str(zoom_percent)})  # type: ignore[attr-defined,misc]
        return self

    def page_layout(self, layout: PageLayout) -> Self:
        """Set the page layout mode used by the PDF viewer."""
        self._form_data.update({"pageLayout": layout.value})  # type: ignore[attr-defined,misc]
        return self

    def resize_window_to_initial_page(self, *, resize: bool) -> Self:
        self._form_data.update(bool_to_form("resizeWindowToInitialPage", resize))  # type: ignore[attr-defined,misc]
        return self

    def center_window(self, *, center: bool) -> Self:
        self._form_data.update(bool_to_form("centerWindow", center))  # type: ignore[attr-defined,misc]
        return self

    def open_in_full_screen_mode(self, *, full_screen: bool) -> Self:
        self._form_data.update(bool_to_form("openInFullScreenMode", full_screen))  # type: ignore[attr-defined,misc]
        return self

    def display_pdf_document_title(self, *, display_title: bool) -> Self:
        self._form_data.update(bool_to_form("displayPDFDocumentTitle", display_title))  # type: ignore[attr-defined,misc]
        return self

    def hide_viewer_menubar(self, *, hide: bool) -> Self:
        self._form_data.update(bool_to_form("hideViewerMenubar", hide))  # type: ignore[attr-defined,misc]
        return self

    def hide_viewer_toolbar(self, *, hide: bool) -> Self:
        self._form_data.update(bool_to_form("hideViewerToolbar", hide))  # type: ignore[attr-defined,misc]
        return self

    def hide_viewer_window_controls(self, *, hide: bool) -> Self:
        self._form_data.update(bool_to_form("hideViewerWindowControls", hide))  # type: ignore[attr-defined,misc]
        return self

    def use_transition_effects(self, *, use: bool) -> Self:
        self._form_data.update(bool_to_form("useTransitionEffects", use))  # type: ignore[attr-defined,misc]
        return self

    def open_bookmark_levels(self, levels: int) -> Self:
        """Number of bookmark levels to open in the viewer (-1 = all)."""
        self._form_data.update({"openBookmarkLevels": str(levels)})  # type: ignore[attr-defined,misc]
        return self
