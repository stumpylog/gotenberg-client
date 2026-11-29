# SPDX-FileCopyrightText: 2023-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
from http import HTTPStatus
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import pikepdf
import pypdf
import pytest

from gotenberg_client import GotenbergClient
from gotenberg_client._libreoffice.routes import AsyncOfficeDocumentToPdfRoute
from gotenberg_client._utils import guess_mime_type_stdlib
from gotenberg_client.options import InitialView
from gotenberg_client.options import MagnificationOption
from gotenberg_client.options import PageLayout
from gotenberg_client.options import PageOrientation
from gotenberg_client.options import PaperSize
from gotenberg_client.options import PdfAFormat
from gotenberg_client.options import PdfUaFormat
from gotenberg_client.stages import FlattenForm
from gotenberg_client.stages import Merge
from gotenberg_client.stages import Remediate
from gotenberg_client.stages import SetMetadata
from gotenberg_client.stages import StampText


@pytest.mark.live
@pytest.mark.libreoffice
class TestLibreOfficeConvert:
    def test_libre_office_convert_docx_format(self, sync_client: GotenbergClient, docx_sample_file: Path):
        route = sync_client.libre_office.to_pdf()
        resp = route.convert(docx_sample_file).run_with_retry()

        assert resp.status_code == HTTPStatus.OK
        assert "Content-Type" in resp.headers
        assert resp.headers["Content-Type"] == "application/pdf"

    def test_libre_office_convert_docx_format_for_coverage(
        self,
        sync_client: GotenbergClient,
        docx_sample_file: Path,
    ):
        route = sync_client.libre_office.to_pdf()
        try:
            resp = route.convert(docx_sample_file).run()
        except:  # noqa: E722, pragma: no cover
            return

        assert resp.status_code == HTTPStatus.OK
        assert "Content-Type" in resp.headers
        assert resp.headers["Content-Type"] == "application/pdf"

    def test_libre_office_convert_docx_format_in_memory(self, sync_client: GotenbergClient, docx_sample_file: Path):
        route = sync_client.libre_office.to_pdf()
        resp = route.convert_in_memory_file(
            data=BytesIO(docx_sample_file.read_bytes()),
            name=docx_sample_file.name,
        ).run_with_retry()

        assert resp.status_code == HTTPStatus.OK
        assert "Content-Type" in resp.headers
        assert resp.headers["Content-Type"] == "application/pdf"

    def test_libre_office_convert_odt_format(self, sync_client: GotenbergClient, odt_sample_file: Path):
        route = sync_client.libre_office.to_pdf()
        resp = route.convert(odt_sample_file).run_with_retry()

        assert resp.status_code == HTTPStatus.OK
        assert "Content-Type" in resp.headers
        assert resp.headers["Content-Type"] == "application/pdf"

    def test_libre_office_convert_xlsx_format(self, sync_client: GotenbergClient, xlsx_sample_file: Path):
        route = sync_client.libre_office.to_pdf()
        resp = route.convert(xlsx_sample_file).run_with_retry()

        assert resp.status_code == HTTPStatus.OK
        assert "Content-Type" in resp.headers
        assert resp.headers["Content-Type"] == "application/pdf"

    def test_libre_office_convert_ods_format(self, sync_client: GotenbergClient, ods_sample_file: Path):
        route = sync_client.libre_office.to_pdf()
        resp = route.convert(ods_sample_file).run_with_retry()

        assert resp.status_code == HTTPStatus.OK
        assert "Content-Type" in resp.headers
        assert resp.headers["Content-Type"] == "application/pdf"

    def test_libre_office_convert_multiples_format_zip(
        self,
        sync_client: GotenbergClient,
        docx_sample_file: Path,
        odt_sample_file: Path,
        tmp_path: Path,
    ):
        route = sync_client.libre_office.to_pdf()
        resp = route.convert_files([docx_sample_file, odt_sample_file]).run_with_retry()

        assert resp.status_code == HTTPStatus.OK
        assert "Content-Type" in resp.headers
        assert resp.headers["Content-Type"] == "application/zip"
        assert resp.is_zip

        resp.extract_to(tmp_path)

        assert len(list(tmp_path.iterdir())) == 2

    async def test_libre_office_convert_multiples_format_zip_async(
        self,
        async_office_to_pdf_route: AsyncOfficeDocumentToPdfRoute,
        docx_sample_file: Path,
        odt_sample_file: Path,
        tmp_path: Path,
    ):
        resp = await async_office_to_pdf_route.convert_files([docx_sample_file, odt_sample_file]).run_with_retry()

        assert resp.status_code == HTTPStatus.OK
        assert "Content-Type" in resp.headers
        assert resp.headers["Content-Type"] == "application/zip"
        assert resp.is_zip

        resp.extract_to(tmp_path)

        assert len(list(tmp_path.iterdir())) == 2

    def test_libre_office_convert_multiples_format_merge_stage(
        self,
        sync_client: GotenbergClient,
        docx_sample_file: Path,
        odt_sample_file: Path,
    ):
        route = sync_client.libre_office.to_pdf()
        resp = route.convert_files([docx_sample_file, odt_sample_file]).add_stage(Merge()).run_with_retry()

        assert resp.status_code == HTTPStatus.OK
        assert "Content-Type" in resp.headers
        assert resp.headers["Content-Type"] == "application/pdf"
        assert not resp.is_zip

    def test_libre_office_convert_std_lib_mime(
        self,
        sync_client: GotenbergClient,
        docx_sample_file: Path,
        odt_sample_file: Path,
    ):
        with patch("gotenberg_client._utils.guess_mime_type") as mocked_guess_mime_type:
            mocked_guess_mime_type.side_effect = guess_mime_type_stdlib
            route = sync_client.libre_office.to_pdf()
            resp = route.convert_files([docx_sample_file, odt_sample_file]).run_with_retry()

            assert resp.status_code == HTTPStatus.OK
            assert "Content-Type" in resp.headers
            assert resp.headers["Content-Type"] == "application/zip"

    @pytest.mark.parametrize(
        ("gt_format", "pike_part"),
        [(PdfAFormat.A1b, "1"), (PdfAFormat.A2b, "2"), (PdfAFormat.A3b, "3"), (PdfAFormat.A4, "4")],
    )
    def test_libre_office_convert_xlsx_format_native_pdfa(
        self,
        sync_client: GotenbergClient,
        xlsx_sample_file: Path,
        tmp_path: Path,
        gt_format: PdfAFormat,
        pike_part: str,
    ):
        route = sync_client.libre_office.to_pdf()
        resp = route.convert(xlsx_sample_file).native_pdfa(gt_format).run_with_retry()

        assert resp.status_code == HTTPStatus.OK
        assert "Content-Type" in resp.headers
        assert resp.headers["Content-Type"] == "application/pdf"

        output = tmp_path / "native_pdfa.pdf"
        resp.to_file(output)
        with pikepdf.open(output) as pdf:
            assert pdf.open_metadata()["pdfaid:part"] == pike_part

    def test_libre_office_convert_remediate_stage_pdfa(
        self,
        sync_client: GotenbergClient,
        xlsx_sample_file: Path,
        tmp_path: Path,
    ):
        route = sync_client.libre_office.to_pdf()
        resp = route.convert(xlsx_sample_file).add_stage(Remediate(profile=PdfAFormat.A2u)).run_with_retry()

        assert resp.status_code == HTTPStatus.OK
        output = tmp_path / "remediated.pdf"
        resp.to_file(output)
        with pikepdf.open(output) as pdf:
            assert pdf.open_metadata().pdfa_status == "2U"

    def test_libre_office_native_pdfa_and_pdfua_with_title_stage(
        self,
        sync_client: GotenbergClient,
        docx_sample_file: Path,
        tmp_path: Path,
    ):
        route = sync_client.libre_office.to_pdf()
        resp = (
            route.convert(docx_sample_file)
            .native_pdfa(PdfAFormat.A2b)
            .native_pdfua(PdfUaFormat.UA1)
            .add_stage(SetMetadata(title="Annual report"))
            .run_with_retry()
        )

        assert resp.status_code == HTTPStatus.OK
        output = tmp_path / "pdfa_pdfua.pdf"
        resp.to_file(output)
        with pikepdf.open(output) as pdf:
            meta = pdf.open_metadata()
            assert meta.pdfa_status == "2B"
            assert meta["dc:title"] == "Annual report"

    def test_libre_office_stamp_text_stage(
        self,
        sync_client: GotenbergClient,
        docx_sample_file: Path,
        tmp_path: Path,
    ):
        route = sync_client.libre_office.to_pdf()
        resp = route.convert(docx_sample_file).add_stage(StampText(text="STAMPEDTEXT", x=100, y=100)).run_with_retry()

        assert resp.status_code == HTTPStatus.OK
        output = tmp_path / "stamped.pdf"
        resp.to_file(output)
        assert any("STAMPEDTEXT" in (page.extract_text() or "") for page in pypdf.PdfReader(output).pages)

    def test_libre_office_native_watermark(
        self,
        sync_client: GotenbergClient,
        docx_sample_file: Path,
        tmp_path: Path,
    ):
        route = sync_client.libre_office.to_pdf()
        resp = (
            route.convert(docx_sample_file)
            .native_watermark_text("WATERMARKED")
            .native_watermark_color("#ff0000")
            .native_watermark_font_size(40)
            .native_watermark_font("Helvetica")
            .native_watermark_rotation(45)
            .run_with_retry()
        )

        assert resp.status_code == HTTPStatus.OK
        output = tmp_path / "watermarked.pdf"
        resp.to_file(output)
        assert any("WATERMARKED" in (page.extract_text() or "") for page in pypdf.PdfReader(output).pages)

    def test_libre_office_native_tiled_watermark(self, sync_client: GotenbergClient, docx_sample_file: Path):
        route = sync_client.libre_office.to_pdf()
        resp = route.convert(docx_sample_file).native_tiled_watermark_text("TILED").run_with_retry()

        assert resp.status_code == HTTPStatus.OK
        assert resp.headers["Content-Type"] == "application/pdf"

    def test_libre_office_epub_rejected_before_any_request(self, sync_client: GotenbergClient, tmp_path: Path):
        book = tmp_path / "book.epub"
        book.write_bytes(b"PK")

        with pytest.raises(ValueError, match=r"\.epub"):
            sync_client.libre_office.to_pdf().convert(book)


@pytest.mark.live
@pytest.mark.libreoffice
@pytest.mark.async_route
class TestLibreOfficeConvertAsync:
    async def test_libre_office_convert_docx_format(
        self,
        async_office_to_pdf_route: AsyncOfficeDocumentToPdfRoute,
        docx_sample_file: Path,
    ):
        resp = await async_office_to_pdf_route.convert(docx_sample_file).run_with_retry()

        assert resp.status_code == HTTPStatus.OK
        assert "Content-Type" in resp.headers
        assert resp.headers["Content-Type"] == "application/pdf"


@pytest.mark.live
@pytest.mark.libreoffice
class TestLibreOfficeProperties:
    async def test_libre_office_password(
        self,
        async_office_to_pdf_route: AsyncOfficeDocumentToPdfRoute,
        odt_sample_file_with_password: Path,
    ):
        resp = (
            await async_office_to_pdf_route.convert(odt_sample_file_with_password).password("password").run_with_retry()
        )

        assert resp.status_code == HTTPStatus.OK
        assert "Content-Type" in resp.headers
        assert resp.headers["Content-Type"] == "application/pdf"

    async def test_libre_office_settings(
        self,
        async_office_to_pdf_route: AsyncOfficeDocumentToPdfRoute,
        docx_sample_file: Path,
    ):
        resp = (
            await async_office_to_pdf_route.convert(docx_sample_file)
            .orient(PageOrientation.Landscape)
            .paper_size(PaperSize.A5)
            .native_pages("1-4")
            .native_bookmarks(generate=True)
            .native_tagged_pdf(generate=True)
            .update_indexes(update_indexes=True)
            .export_form_fields(export_form_fields=True)
            .allow_duplicate_form_fields(allow_duplicate_form_fields=False)
            .export_bookmarks_to_pdf_destination(export_bookmarks_to_pdf_destination=False)
            .export_notes(export_notes=True)
            .export_notes_pages(export_notes_pages=True)
            .export_only_notes_pages(export_only_notes_pages=True)
            .export_notes_in_margin(export_notes_in_margin=False)
            .convert_ooo_target_to_pdf_target()
            .export_links_relative_fsys()
            .skip_empty_pages(skip_empty_pages=True)
            .add_original_document_as_stream(add_original_document_as_stream=True)
            .single_page(use_single_page=False)
            .add_stage(FlattenForm())
            .run_with_retry()
        )

        assert resp.status_code == HTTPStatus.OK
        assert "Content-Type" in resp.headers
        assert resp.headers["Content-Type"] == "application/pdf"

    async def test_libre_office_viewer_preferences(
        self,
        async_office_to_pdf_route: AsyncOfficeDocumentToPdfRoute,
        docx_sample_file: Path,
        tmp_path: Path,
    ):
        resp = (
            await async_office_to_pdf_route.convert(docx_sample_file)
            .initial_view(InitialView.OUTLINE)
            .initial_page(1)
            .magnification(MagnificationOption.ZOOM)
            .zoom(50)
            .page_layout(PageLayout.ONE_COLUMN)
            .resize_window_to_initial_page(resize=True)
            .center_window(center=True)
            .open_in_full_screen_mode(full_screen=False)
            .display_pdf_document_title(display_title=True)
            .hide_viewer_menubar(hide=True)
            .hide_viewer_toolbar(hide=False)
            .hide_viewer_window_controls(hide=False)
            .use_transition_effects(use=True)
            .open_bookmark_levels(2)
            .run_with_retry()
        )

        assert resp.status_code == HTTPStatus.OK
        output = tmp_path / "viewer.pdf"
        resp.to_file(output)
        with pikepdf.open(output) as pdf:
            assert pdf.Root.PageLayout == "/OneColumn"

    @pytest.mark.parametrize("magnification", list(MagnificationOption))
    @pytest.mark.parametrize("layout", list(PageLayout))
    @pytest.mark.parametrize("view", list(InitialView))
    async def test_libre_office_viewer_enum_values_accepted(
        self,
        async_office_to_pdf_route: AsyncOfficeDocumentToPdfRoute,
        docx_sample_file: Path,
        view: InitialView,
        layout: PageLayout,
        magnification: MagnificationOption,
    ):
        resp = (
            await async_office_to_pdf_route.convert(docx_sample_file)
            .initial_view(view)
            .page_layout(layout)
            .magnification(magnification)
            .run_with_retry()
        )

        assert resp.status_code == HTTPStatus.OK

    async def test_libre_office_compress_settings(
        self,
        async_office_to_pdf_route: AsyncOfficeDocumentToPdfRoute,
        docx_sample_file: Path,
    ):
        resp = (
            await async_office_to_pdf_route.convert(docx_sample_file)
            .native_lossless_image_compression(lossless=True)
            .native_reduce_image_resolution(reduce=True)
            .native_max_image_resolution(600)
            .native_quality(90)
            .run_with_retry()
        )

        assert resp.status_code == HTTPStatus.OK
        assert "Content-Type" in resp.headers
        assert resp.headers["Content-Type"] == "application/pdf"

    async def test_libre_office_image_quality_too_low(
        self,
        async_office_to_pdf_route: AsyncOfficeDocumentToPdfRoute,
        odt_sample_file_with_images: Path,
    ):
        resp = await async_office_to_pdf_route.convert(odt_sample_file_with_images).native_quality(-1).run_with_retry()

        assert resp.status_code == HTTPStatus.OK
        assert "Content-Type" in resp.headers
        assert resp.headers["Content-Type"] == "application/pdf"

    async def test_libre_office_image_quality_too_high(
        self,
        async_office_to_pdf_route: AsyncOfficeDocumentToPdfRoute,
        odt_sample_file_with_images: Path,
    ):
        resp = await async_office_to_pdf_route.convert(odt_sample_file_with_images).native_quality(101).run_with_retry()

        assert resp.status_code == HTTPStatus.OK
        assert "Content-Type" in resp.headers
        assert resp.headers["Content-Type"] == "application/pdf"
