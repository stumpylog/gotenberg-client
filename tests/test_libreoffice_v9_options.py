# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
import json
from collections.abc import Callable
from io import BytesIO
from pathlib import Path

import pytest
from pytest_httpx import HTTPXMock

from gotenberg_client import AsyncGotenbergClient
from gotenberg_client import GotenbergClient
from gotenberg_client._libreoffice.routes import AsyncOfficeDocumentToPdfRoute
from gotenberg_client._libreoffice.routes import SyncOfficeDocumentToPdfRoute
from gotenberg_client.options import InitialView
from gotenberg_client.options import MagnificationOption
from gotenberg_client.options import Measurement
from gotenberg_client.options import MeasurementUnitType
from gotenberg_client.options import PageLayout
from gotenberg_client.options import PageOrientation
from gotenberg_client.options import PageSize
from gotenberg_client.options import PaperSize
from gotenberg_client.options import PdfAFormat
from gotenberg_client.options import PdfUaFormat
from gotenberg_client.stages import Merge
from gotenberg_client.stages import Optimize
from gotenberg_client.stages import StampText
from tests.utils import verify_stream_contains

ROUTES = [SyncOfficeDocumentToPdfRoute, AsyncOfficeDocumentToPdfRoute]


def _stages_field(request) -> list[dict]:
    content_type = request.headers["Content-Type"]
    boundary = content_type.split("boundary=")[1]
    for part in request.content.split(f"--{boundary}".encode()):
        if b'name="stages"' in part:
            body = part.split(b"\r\n\r\n", 1)[1].rsplit(b"\r\n", 1)[0]
            return json.loads(body)
    pytest.fail("no stages field in the request")


@pytest.mark.libreoffice
class TestLibreOfficeV9OptionsMocked:
    @pytest.mark.parametrize(
        ("call", "field", "value"),
        [
            pytest.param(lambda r: r.native_pages("1-3,5"), "nativePages", "1-3,5", id="pages"),
            pytest.param(lambda r: r.native_bookmarks(generate=True), "nativeBookmarks", "true", id="bm-on"),
            pytest.param(lambda r: r.native_bookmarks(generate=False), "nativeBookmarks", "false", id="bm-off"),
            pytest.param(lambda r: r.native_tagged_pdf(generate=True), "nativeTaggedPdf", "true", id="tag-on"),
            pytest.param(lambda r: r.native_tagged_pdf(generate=False), "nativeTaggedPdf", "false", id="tag-off"),
            pytest.param(lambda r: r.single_page(use_single_page=True), "singlePage", "true", id="single-on"),
            pytest.param(lambda r: r.single_page(use_single_page=False), "singlePage", "false", id="single-off"),
            pytest.param(lambda r: r.native_pdfa(PdfAFormat.A1b), "nativePdfa", "PDF/A-1b", id="pdfa-1b"),
            pytest.param(lambda r: r.native_pdfa(PdfAFormat.A2b), "nativePdfa", "PDF/A-2b", id="pdfa-2b"),
            pytest.param(lambda r: r.native_pdfa(PdfAFormat.A3b), "nativePdfa", "PDF/A-3b", id="pdfa-3b"),
            pytest.param(lambda r: r.native_pdfa(PdfAFormat.A4), "nativePdfa", "PDF/A-4", id="pdfa-4"),
            pytest.param(lambda r: r.native_pdfua(PdfUaFormat.UA1), "nativePdfua", "PDF/UA-1", id="pdfua-1"),
            pytest.param(lambda r: r.native_quality(75), "nativeQuality", "75", id="quality"),
            pytest.param(lambda r: r.native_quality(0), "nativeQuality", "1", id="quality-clamp-low"),
            pytest.param(lambda r: r.native_quality(500), "nativeQuality", "100", id="quality-clamp-high"),
            pytest.param(
                lambda r: r.native_lossless_image_compression(lossless=True),
                "nativeLosslessImageCompression",
                "true",
                id="lossless",
            ),
            pytest.param(
                lambda r: r.native_reduce_image_resolution(reduce=True),
                "nativeReduceImageResolution",
                "true",
                id="reduce",
            ),
            pytest.param(lambda r: r.native_max_image_resolution(600), "nativeMaxImageResolution", "600", id="max-res"),
            pytest.param(lambda r: r.native_watermark_text("DRAFT"), "nativeWatermarkText", "DRAFT", id="wm-text"),
            pytest.param(lambda r: r.native_tiled_watermark_text("T"), "nativeTiledWatermarkText", "T", id="wm-tiled"),
            pytest.param(lambda r: r.native_watermark_font_size(40), "nativeWatermarkFontSize", "40", id="wm-size"),
            pytest.param(
                lambda r: r.native_watermark_font("Helvetica"),
                "nativeWatermarkFont",
                "Helvetica",
                id="wm-font",
            ),
            pytest.param(lambda r: r.native_watermark_rotation(45), "nativeWatermarkRotation", "45", id="wm-rot"),
            pytest.param(lambda r: r.native_watermark_rotation(22.5), "nativeWatermarkRotation", "22.5", id="wm-rot-f"),
            pytest.param(lambda r: r.initial_view(InitialView.OUTLINE), "initialView", "outline", id="view-outline"),
            pytest.param(lambda r: r.initial_view(InitialView.DEFAULT), "initialView", "default", id="view-default"),
            pytest.param(
                lambda r: r.initial_view(InitialView.THUMBNAILS),
                "initialView",
                "thumbnails",
                id="view-thumbs",
            ),
            pytest.param(
                lambda r: r.magnification(MagnificationOption.FIT_WINDOW),
                "magnification",
                "fitWindow",
                id="mag-window",
            ),
            pytest.param(
                lambda r: r.magnification(MagnificationOption.FIT_WIDTH),
                "magnification",
                "fitWidth",
                id="mag-width",
            ),
            pytest.param(
                lambda r: r.magnification(MagnificationOption.FIT_VISIBLE),
                "magnification",
                "fitVisible",
                id="mag-visible",
            ),
            pytest.param(lambda r: r.magnification(MagnificationOption.ZOOM), "magnification", "zoom", id="mag-zoom"),
            pytest.param(
                lambda r: r.page_layout(PageLayout.SINGLE_PAGE),
                "pageLayout",
                "singlePage",
                id="layout-single",
            ),
            pytest.param(lambda r: r.page_layout(PageLayout.ONE_COLUMN), "pageLayout", "oneColumn", id="layout-one"),
            pytest.param(
                lambda r: r.page_layout(PageLayout.TWO_COLUMN_RIGHT),
                "pageLayout",
                "twoColumnRight",
                id="layout-two",
            ),
            pytest.param(lambda r: r.paper_size(PaperSize.A4), "paperSize", "A4", id="paper-a4"),
            pytest.param(lambda r: r.paper_size(PaperSize.Legal), "paperSize", "Legal", id="paper-legal"),
            pytest.param(
                lambda r: r.size(
                    PageSize(
                        width=Measurement(210, MeasurementUnitType.Millimeters),
                        height=Measurement(10, MeasurementUnitType.Inches),
                    ),
                ),
                "paperWidth",
                "210mm",
                id="size-width",
            ),
            pytest.param(lambda r: r.orient(PageOrientation.Landscape), "landscape", "true", id="landscape"),
            pytest.param(lambda r: r.password("secret"), "password", "secret", id="password"),
            pytest.param(lambda r: r.zoom(50), "zoom", "50", id="zoom"),
            pytest.param(lambda r: r.initial_page(3), "initialPage", "3", id="initial-page"),
            pytest.param(lambda r: r.open_bookmark_levels(-1), "openBookmarkLevels", "-1", id="bm-levels"),
            pytest.param(
                lambda r: r.export_placeholders(export_placeholders=True),
                "exportPlaceholders",
                "true",
                id="placeholders",
            ),
        ],
    )
    def test_option_wire_format(
        self,
        mock_sync_client: GotenbergClient,
        httpx_mock: HTTPXMock,
        docx_sample_file: Path,
        call: Callable[[SyncOfficeDocumentToPdfRoute], object],
        field: str,
        value: str,
    ):
        httpx_mock.add_response(method="POST")

        route = mock_sync_client.libre_office.to_pdf().convert(docx_sample_file)
        call(route)
        route.run()

        verify_stream_contains(httpx_mock.get_request(), field, value)

    async def test_option_wire_format_async(
        self,
        mock_async_client: AsyncGotenbergClient,
        httpx_mock: HTTPXMock,
        docx_sample_file: Path,
    ):
        httpx_mock.add_response(method="POST")

        route = mock_async_client.libre_office.to_pdf().convert(docx_sample_file)
        await route.native_pages("2").native_pdfa(PdfAFormat.A2b).initial_view(InitialView.OUTLINE).run()

        request = httpx_mock.get_request()
        verify_stream_contains(request, "nativePages", "2")
        verify_stream_contains(request, "nativePdfa", "PDF/A-2b")
        verify_stream_contains(request, "initialView", "outline")

    def test_watermark_color_hex_string(
        self,
        mock_sync_client: GotenbergClient,
        httpx_mock: HTTPXMock,
        docx_sample_file: Path,
    ):
        httpx_mock.add_response(method="POST")

        mock_sync_client.libre_office.to_pdf().convert(docx_sample_file).native_watermark_color("#ff0000").run()

        verify_stream_contains(httpx_mock.get_request(), "nativeWatermarkColor", "#ff0000")

    @pytest.mark.parametrize("color", ["ff0000", "#ff00", "#gg0000", "red", "#ff00001", ""])
    def test_watermark_color_rejects_non_hex(self, mock_sync_client: GotenbergClient, color: str):
        route = mock_sync_client.libre_office.to_pdf()
        with pytest.raises(ValueError, match="#rrggbb"):
            route.native_watermark_color(color)

    @pytest.mark.parametrize(
        "fmt",
        [
            PdfAFormat.A1a,
            PdfAFormat.A2a,
            PdfAFormat.A2u,
            PdfAFormat.A3a,
            PdfAFormat.A3u,
            PdfAFormat.A4e,
            PdfAFormat.A4f,
        ],
    )
    def test_native_pdfa_rejects_unsupported_levels(self, mock_sync_client: GotenbergClient, fmt: PdfAFormat):
        route = mock_sync_client.libre_office.to_pdf()
        with pytest.raises(ValueError, match="Remediate"):
            route.native_pdfa(fmt)

    def test_native_pdfua_rejects_ua2(self, mock_sync_client: GotenbergClient):
        route = mock_sync_client.libre_office.to_pdf()
        with pytest.raises(ValueError, match="Remediate"):
            route.native_pdfua(PdfUaFormat.UA2)

    def test_epub_rejected_with_clear_error(self, mock_sync_client: GotenbergClient, tmp_path: Path):
        book = tmp_path / "book.epub"
        book.write_bytes(b"PK")

        route = mock_sync_client.libre_office.to_pdf()
        with pytest.raises(ValueError, match=r"\.epub"):
            route.convert(book)

    def test_epub_rejected_for_files_and_memory(self, mock_sync_client: GotenbergClient, tmp_path: Path):
        book = tmp_path / "BOOK.EPUB"
        book.write_bytes(b"PK")

        route = mock_sync_client.libre_office.to_pdf()
        with pytest.raises(ValueError, match=r"\.epub"):
            route.convert_files([book])
        with pytest.raises(ValueError, match=r"\.epub"):
            route.convert_in_memory_file(BytesIO(b"PK"), name="x.epub")

    def test_stages_field_sent(
        self,
        mock_sync_client: GotenbergClient,
        httpx_mock: HTTPXMock,
        docx_sample_file: Path,
    ):
        httpx_mock.add_response(method="POST")

        route = mock_sync_client.libre_office.to_pdf().convert(docx_sample_file)
        route.add_stage(StampText(text="DRAFT")).add_stage(Optimize()).run()

        assert _stages_field(httpx_mock.get_request()) == [
            {"op": "stamp-text", "text": "DRAFT"},
            {"op": "optimize"},
        ]

    def test_merge_stage_replaces_merge_field(
        self,
        mock_sync_client: GotenbergClient,
        httpx_mock: HTTPXMock,
        docx_sample_file: Path,
        odt_sample_file: Path,
    ):
        httpx_mock.add_response(method="POST")

        route = mock_sync_client.libre_office.to_pdf().convert_files([docx_sample_file, odt_sample_file])
        route.add_stage(Merge()).run()

        request = httpx_mock.get_request()
        assert _stages_field(request) == [{"op": "merge"}]
        assert b'name="merge"' not in request.content

    async def test_stages_field_sent_async(
        self,
        mock_async_client: AsyncGotenbergClient,
        httpx_mock: HTTPXMock,
        docx_sample_file: Path,
    ):
        httpx_mock.add_response(method="POST")

        await mock_async_client.libre_office.to_pdf().convert(docx_sample_file).add_stage(Optimize()).run()

        assert _stages_field(httpx_mock.get_request()) == [{"op": "optimize"}]

    def test_no_stages_field_without_stages(
        self,
        mock_sync_client: GotenbergClient,
        httpx_mock: HTTPXMock,
        docx_sample_file: Path,
    ):
        httpx_mock.add_response(method="POST")

        mock_sync_client.libre_office.to_pdf().convert(docx_sample_file).run()

        assert b'name="stages"' not in httpx_mock.get_request().content

    def test_archives_uploaded_under_archives_field(
        self,
        mock_sync_client: GotenbergClient,
        httpx_mock: HTTPXMock,
        tmp_path: Path,
    ):
        httpx_mock.add_response(method="POST")
        archive = tmp_path / "docs.zip"
        archive.write_bytes(b"PK-docs")

        mock_sync_client.libre_office.to_pdf().archives([archive]).run()

        request = httpx_mock.get_request()
        boundary = request.headers["Content-Type"].split("boundary=")[1]
        parts = [p for p in request.content.split(f"--{boundary}".encode()) if b'name="archives"' in p]
        assert len(parts) == 1
        assert b'filename="docs.zip"' in parts[0]

    @pytest.mark.parametrize("route_cls", ROUTES)
    def test_stages_available(self, route_cls: type):
        assert hasattr(route_cls, "add_stage")
        assert hasattr(route_cls, "add_stages")

    @pytest.mark.parametrize("route_cls", ROUTES)
    @pytest.mark.parametrize(
        "name",
        [
            "pdf_format",
            "universal_access",
            "enable_universal_access",
            "disable_universal_access",
            "metadata",
            "watermark_source",
            "watermark_expression",
            "watermark_pages",
            "watermark_options",
            "watermark_file",
            "stamp_source",
            "stamp_expression",
            "stamp_pages",
            "stamp_options",
            "stamp_file",
            "split_mode",
            "split_span",
            "split_unify",
            "flatten",
            "user_password",
            "owner_password",
            "embed",
            "embed_files",
            "rotate",
            "optimize_images",
            "image_quality",
            "merge",
            "no_merge",
            "do_merge",
            "first_page_on_left",
            "native_pdf_formats",
            "page_ranges",
            "export_bookmarks",
            "single_page_sheets",
            "lossless_image_compression",
            "quality",
            "reduce_image_resolution",
            "max_image_resolution",
            "native_watermark_font_height",
            "native_watermark_rotate_angle",
            "native_watermark_font_name",
        ],
    )
    def test_removed_v1_methods_absent(self, route_cls: type, name: str):
        assert not hasattr(route_cls, name)

    def test_viewer_enum_values(self):
        assert {x.name: x.value for x in InitialView} == {
            "DEFAULT": "default",
            "OUTLINE": "outline",
            "THUMBNAILS": "thumbnails",
        }
        assert {x.name: x.value for x in MagnificationOption} == {
            "DEFAULT": "default",
            "FIT_WINDOW": "fitWindow",
            "FIT_WIDTH": "fitWidth",
            "FIT_VISIBLE": "fitVisible",
            "ZOOM": "zoom",
        }
        assert {x.name: x.value for x in PageLayout} == {
            "DEFAULT": "default",
            "SINGLE_PAGE": "singlePage",
            "ONE_COLUMN": "oneColumn",
            "TWO_COLUMN_RIGHT": "twoColumnRight",
        }
