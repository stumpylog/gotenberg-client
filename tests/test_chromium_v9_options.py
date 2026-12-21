# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
import json
from collections.abc import Callable
from pathlib import Path

import pytest
from pytest_httpx import HTTPXMock

from gotenberg_client import AsyncGotenbergClient
from gotenberg_client import GotenbergClient
from gotenberg_client._chromium.routes import AsyncHtmlToPdfRoute
from gotenberg_client._chromium.routes import AsyncMarkdownToPdfRoute
from gotenberg_client._chromium.routes import AsyncScreenshotFromHtmlRoute
from gotenberg_client._chromium.routes import AsyncScreenshotFromMarkdownRoute
from gotenberg_client._chromium.routes import AsyncScreenshotFromUrlRoute
from gotenberg_client._chromium.routes import AsyncUrlToPdfRoute
from gotenberg_client._chromium.routes import SyncHtmlToPdfRoute
from gotenberg_client._chromium.routes import SyncMarkdownToPdfRoute
from gotenberg_client._chromium.routes import SyncScreenshotFromHtmlRoute
from gotenberg_client._chromium.routes import SyncScreenshotFromMarkdownRoute
from gotenberg_client._chromium.routes import SyncScreenshotFromUrlRoute
from gotenberg_client._chromium.routes import SyncUrlToPdfRoute
from gotenberg_client.options import PaperSize
from gotenberg_client.stages import Attach
from gotenberg_client.stages import FlattenForm
from gotenberg_client.stages import Optimize
from gotenberg_client.stages import StampText
from tests.utils import verify_stream_contains

CONVERT_ROUTES = [
    SyncHtmlToPdfRoute,
    AsyncHtmlToPdfRoute,
    SyncUrlToPdfRoute,
    AsyncUrlToPdfRoute,
    SyncMarkdownToPdfRoute,
    AsyncMarkdownToPdfRoute,
]
SCREENSHOT_ROUTES = [
    SyncScreenshotFromHtmlRoute,
    AsyncScreenshotFromHtmlRoute,
    SyncScreenshotFromUrlRoute,
    AsyncScreenshotFromUrlRoute,
    SyncScreenshotFromMarkdownRoute,
    AsyncScreenshotFromMarkdownRoute,
]


def _stages_field(request) -> list[dict]:
    content_type = request.headers["Content-Type"]
    boundary = content_type.split("boundary=")[1]
    for part in request.content.split(f"--{boundary}".encode()):
        if b'name="stages"' in part:
            body = part.split(b"\r\n\r\n", 1)[1].rsplit(b"\r\n", 1)[0]
            return json.loads(body)
    pytest.fail("no stages field in the request")


@pytest.mark.chromium
class TestChromiumV9OptionsMocked:
    @pytest.mark.parametrize(
        ("call", "field", "value"),
        [
            pytest.param(lambda r: r.wait_for_window_status("ready"), "waitForWindowStatus", "ready", id="window"),
            pytest.param(lambda r: r.native_pages("1-3, 5"), "nativePages", "1-3, 5", id="pages"),
            pytest.param(lambda r: r.native_bookmarks(generate=True), "nativeBookmarks", "true", id="bm-on"),
            pytest.param(lambda r: r.native_bookmarks(generate=False), "nativeBookmarks", "false", id="bm-off"),
            pytest.param(lambda r: r.native_tagged_pdf(generate=True), "nativeTaggedPdf", "true", id="tag-on"),
            pytest.param(lambda r: r.native_tagged_pdf(generate=False), "nativeTaggedPdf", "false", id="tag-off"),
            pytest.param(lambda r: r.paper_size(PaperSize.A4), "paperSize", "A4", id="a4"),
            pytest.param(lambda r: r.paper_size(PaperSize.Letter), "paperSize", "Letter", id="letter"),
            pytest.param(lambda r: r.paper_size(PaperSize.Tabloid), "paperSize", "Tabloid", id="tabloid"),
            pytest.param(lambda r: r.paper_size(PaperSize.A0), "paperSize", "A0", id="a0"),
            pytest.param(
                lambda r: r.skip_network_almost_idle_event(skip=True),
                "skipNetworkAlmostIdleEvent",
                "true",
                id="almost-idle-on",
            ),
            pytest.param(
                lambda r: r.skip_network_almost_idle_event(skip=False),
                "skipNetworkAlmostIdleEvent",
                "false",
                id="almost-idle-off",
            ),
            pytest.param(
                lambda r: r.fail_on_console_message_types(["error", "warning"]),
                "failOnConsoleMessageTypes",
                '["error", "warning"]',
                id="console-types",
            ),
            pytest.param(
                lambda r: r.emulated_media_features({"prefers-color-scheme": "dark"}),
                "emulatedMediaFeatures",
                '{"prefers-color-scheme": "dark"}',
                id="media-features",
            ),
        ],
    )
    def test_option_wire_format(
        self,
        mock_sync_client: GotenbergClient,
        httpx_mock: HTTPXMock,
        call: Callable[[SyncUrlToPdfRoute], object],
        field: str,
        value: str,
    ):
        httpx_mock.add_response(method="POST")

        route = mock_sync_client.chromium.url_to_pdf().url("http://example.test")
        call(route)
        route.run()

        verify_stream_contains(httpx_mock.get_request(), field, value)

    def test_paper_size_values(self):
        assert {x.name: x.value for x in PaperSize} == {
            "A0": "A0",
            "A1": "A1",
            "A2": "A2",
            "A3": "A3",
            "A4": "A4",
            "A5": "A5",
            "B4": "B4",
            "B5": "B5",
            "Letter": "Letter",
            "Legal": "Legal",
            "Tabloid": "Tabloid",
        }

    async def test_option_wire_format_async(self, mock_async_client: AsyncGotenbergClient, httpx_mock: HTTPXMock):
        httpx_mock.add_response(method="POST")

        route = mock_async_client.chromium.url_to_pdf().url("http://example.test")
        await route.native_pages("2").wait_for_window_status("done").paper_size(PaperSize.A5).run()

        request = httpx_mock.get_request()
        verify_stream_contains(request, "nativePages", "2")
        verify_stream_contains(request, "waitForWindowStatus", "done")
        verify_stream_contains(request, "paperSize", "A5")

    @pytest.mark.parametrize(
        ("call", "field", "value"),
        [
            pytest.param(lambda r: r.quality(1), "quality", "1", id="q-min"),
            pytest.param(lambda r: r.quality(100), "quality", "100", id="q-max"),
            pytest.param(lambda r: r.quality(0), "quality", "1", id="q-clamp-low"),
            pytest.param(lambda r: r.quality(500), "quality", "100", id="q-clamp-high"),
            pytest.param(lambda r: r.selector("h1"), "selector", "h1", id="selector"),
            pytest.param(lambda r: r.device_scale_factor(2), "deviceScaleFactor", "2", id="dsf"),
            pytest.param(
                lambda r: r.fail_on_console_message_types(["assert"]),
                "failOnConsoleMessageTypes",
                "assert",
                id="types",
            ),
            pytest.param(
                lambda r: r.fail_on_resource_loading_failed(fail_on_resource_loading_failed=True),
                "failOnResourceLoadingFailed",
                "true",
                id="resource-loading",
            ),
        ],
    )
    def test_screenshot_option_wire_format(
        self,
        mock_sync_client: GotenbergClient,
        httpx_mock: HTTPXMock,
        call: Callable[[SyncScreenshotFromUrlRoute], object],
        field: str,
        value: str,
    ):
        httpx_mock.add_response(method="POST")

        route = mock_sync_client.chromium.screenshot_url().url("http://example.test")
        call(route)
        route.run()

        verify_stream_contains(httpx_mock.get_request(), field, value)

    def test_archives_uploaded_under_archives_field(
        self,
        mock_sync_client: GotenbergClient,
        httpx_mock: HTTPXMock,
        tmp_path: Path,
    ):
        httpx_mock.add_response(method="POST")
        first = tmp_path / "one.zip"
        second = tmp_path / "two.zip"
        first.write_bytes(b"PK-one")
        second.write_bytes(b"PK-two")

        mock_sync_client.chromium.html_to_pdf().archives([first, second]).run()

        request = httpx_mock.get_request()
        boundary = request.headers["Content-Type"].split("boundary=")[1]
        parts = [p for p in request.content.split(f"--{boundary}".encode()) if b'name="archives"' in p]
        assert len(parts) == 2
        assert any(b'filename="one.zip"' in p and b"PK-one" in p for p in parts)
        assert any(b'filename="two.zip"' in p and b"PK-two" in p for p in parts)

    @pytest.mark.parametrize("route_name", ["html_to_pdf", "markdown_to_pdf"])
    def test_stages_field_sent_on_file_route(
        self,
        mock_sync_client: GotenbergClient,
        httpx_mock: HTTPXMock,
        route_name: str,
    ):
        httpx_mock.add_response(method="POST")

        route = getattr(mock_sync_client.chromium, route_name)().string_index("<html></html>")
        route.add_stage(StampText(text="DRAFT")).add_stage(Optimize()).run()

        assert _stages_field(httpx_mock.get_request()) == [
            {"op": "stamp-text", "text": "DRAFT"},
            {"op": "optimize"},
        ]

    def test_stages_field_sent_on_html_route(self, mock_sync_client: GotenbergClient, httpx_mock: HTTPXMock):
        httpx_mock.add_response(method="POST")

        mock_sync_client.chromium.html_to_pdf().string_index("<html></html>").add_stage(FlattenForm()).run()

        verify_stream_contains(httpx_mock.get_request(), "stages", '"op": "flatten-form"')

    def test_no_stages_field_without_stages(self, mock_sync_client: GotenbergClient, httpx_mock: HTTPXMock):
        httpx_mock.add_response(method="POST")

        mock_sync_client.chromium.html_to_pdf().string_index("<html></html>").run()

        assert b'name="stages"' not in httpx_mock.get_request().content

    @pytest.mark.parametrize("route_cls", SCREENSHOT_ROUTES)
    def test_stages_not_available_on_screenshot_route(self, route_cls: type):
        assert not hasattr(route_cls, "add_stage")
        assert not hasattr(route_cls, "add_stages")

    @pytest.mark.parametrize("route_cls", CONVERT_ROUTES)
    def test_stages_available_on_convert_routes(self, route_cls: type):
        assert hasattr(route_cls, "add_stage")
        assert hasattr(route_cls, "add_stages")

    @pytest.mark.parametrize("route_cls", [*CONVERT_ROUTES, *SCREENSHOT_ROUTES])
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
            "generate_document_outline",
            "generate_tagged_pdf",
            "page_ranges",
            "native_page_ranges",
            "wait_window_status",
            "skip_network_almost_idle",
            "reset_form_fields_on_pdf_start",
            "reset_form_fields_on_pdf_end",
            # One method per upstream field: the aliases and friendly names are gone
            "background_graphics",
            "no_background_graphics",
            "hide_background",
            "show_background",
            "fail_on_console_exception",
            "fail_on_exceptions",
            "dont_fail_on_exceptions",
            "performance_mode",
            "skip_network_idle",
            "use_network_idle",
            "clip_to_dimensions",
            "no_clip_to_dimensions",
            "image_optimize",
            "image_optimize_for_speed",
            "image_optimize_for_quality",
            "render_wait",
            "render_expression",
            "prefer_set_page_size",
            "media_type",
            "headers",
            "fail_on_status_codes",
            "fail_on_resource_status_codes",
            "ignore_resource_status_domains",
            "output_format",
        ],
    )
    def test_removed_v1_methods_absent(self, route_cls: type, name: str):
        assert not hasattr(route_cls, name)

    @pytest.mark.parametrize(
        ("call", "field", "value"),
        [
            pytest.param(lambda r: r.print_background(print_background=True), "printBackground", "true", id="bg-on"),
            pytest.param(lambda r: r.print_background(print_background=False), "printBackground", "false", id="bg-off"),
            pytest.param(lambda r: r.omit_background(omit_background=True), "omitBackground", "true", id="omit-on"),
            pytest.param(lambda r: r.omit_background(omit_background=False), "omitBackground", "false", id="omit-off"),
            pytest.param(lambda r: r.prefer_css_page_size(prefer=True), "preferCssPageSize", "true", id="css-on"),
            pytest.param(lambda r: r.prefer_css_page_size(prefer=False), "preferCssPageSize", "false", id="css-off"),
            pytest.param(
                lambda r: r.fail_on_console_exceptions(fail=True),
                "failOnConsoleExceptions",
                "true",
                id="ex-on",
            ),
            pytest.param(
                lambda r: r.fail_on_console_exceptions(fail=False),
                "failOnConsoleExceptions",
                "false",
                id="ex-off",
            ),
            pytest.param(lambda r: r.skip_network_idle_event(skip=True), "skipNetworkIdleEvent", "true", id="idle-on"),
            pytest.param(
                lambda r: r.skip_network_idle_event(skip=False),
                "skipNetworkIdleEvent",
                "false",
                id="idle-off",
            ),
            pytest.param(lambda r: r.wait_delay(2.5), "waitDelay", "2.5s", id="wait-delay"),
            pytest.param(
                lambda r: r.wait_for_expression("window.ready"),
                "waitForExpression",
                "window.ready",
                id="expr",
            ),
            pytest.param(lambda r: r.emulated_media_type("screen"), "emulatedMediaType", "screen", id="media-type"),
            pytest.param(
                lambda r: r.extra_http_headers({"X-Test": "1"}),
                "extraHttpHeaders",
                '{"X-Test": "1"}',
                id="extra-headers",
            ),
            pytest.param(
                lambda r: r.fail_on_http_status_codes([404, 500]),
                "failOnHttpStatusCodes",
                "[404,500]",
                id="http-codes",
            ),
            pytest.param(
                lambda r: r.fail_on_resource_http_status_codes([404]),
                "failOnResourceHttpStatusCodes",
                "[404]",
                id="resource-codes",
            ),
            pytest.param(
                lambda r: r.ignore_resource_http_status_domains(["cdn.example.com"]),
                "ignoreResourceHttpStatusDomains",
                '["cdn.example.com"]',
                id="ignore-domains",
            ),
        ],
    )
    def test_upstream_named_convert_option(
        self,
        mock_sync_client: GotenbergClient,
        httpx_mock: HTTPXMock,
        call: Callable[[SyncUrlToPdfRoute], object],
        field: str,
        value: str,
    ):
        httpx_mock.add_response(method="POST")

        route = mock_sync_client.chromium.url_to_pdf().url("http://example.test")
        call(route)
        route.run()

        verify_stream_contains(httpx_mock.get_request(), field, value)

    @pytest.mark.parametrize(
        ("call", "field", "value"),
        [
            pytest.param(lambda r: r.clip(clip=True), "clip", "true", id="clip-on"),
            pytest.param(lambda r: r.clip(clip=False), "clip", "false", id="clip-off"),
            pytest.param(lambda r: r.optimize_for_speed(optimize=True), "optimizeForSpeed", "true", id="speed-on"),
            pytest.param(lambda r: r.optimize_for_speed(optimize=False), "optimizeForSpeed", "false", id="speed-off"),
            pytest.param(lambda r: r.format("webp"), "format", "webp", id="format"),
            pytest.param(lambda r: r.omit_background(omit_background=True), "omitBackground", "true", id="omit"),
            pytest.param(lambda r: r.skip_network_idle_event(skip=False), "skipNetworkIdleEvent", "false", id="idle"),
            pytest.param(lambda r: r.fail_on_console_exceptions(fail=True), "failOnConsoleExceptions", "true", id="ex"),
            pytest.param(lambda r: r.wait_delay(1), "waitDelay", "1s", id="wait-delay"),
            pytest.param(lambda r: r.wait_for_expression("1 === 1"), "waitForExpression", "1 === 1", id="expr"),
            pytest.param(lambda r: r.emulated_media_type("print"), "emulatedMediaType", "print", id="media-type"),
        ],
    )
    def test_upstream_named_screenshot_option(
        self,
        mock_sync_client: GotenbergClient,
        httpx_mock: HTTPXMock,
        call: Callable[[SyncScreenshotFromUrlRoute], object],
        field: str,
        value: str,
    ):
        httpx_mock.add_response(method="POST")

        route = mock_sync_client.chromium.screenshot_url().url("http://example.test")
        call(route)
        route.run()

        verify_stream_contains(httpx_mock.get_request(), field, value)

    async def test_upstream_named_options_async(self, mock_async_client: AsyncGotenbergClient, httpx_mock: HTTPXMock):
        httpx_mock.add_response(method="POST")

        route = mock_async_client.chromium.screenshot_url().url("http://example.test")
        await route.optimize_for_speed(optimize=True).clip(clip=False).format("jpeg").run()

        request = httpx_mock.get_request()
        verify_stream_contains(request, "optimizeForSpeed", "true")
        verify_stream_contains(request, "clip", "false")
        verify_stream_contains(request, "format", "jpeg")


@pytest.mark.chromium
class TestStagesSendMultipartMocked:
    """A route that sends stages must always send multipart, even with no uploaded file."""

    def test_stage_only_url_request_is_multipart_sync(self, mock_sync_client: GotenbergClient, httpx_mock: HTTPXMock):
        httpx_mock.add_response(method="POST")

        mock_sync_client.chromium.url_to_pdf().url("http://example.test").add_stage(FlattenForm()).run()

        request = httpx_mock.get_request()
        assert request.headers["Content-Type"].startswith("multipart/form-data")
        assert _stages_field(request) == [{"op": "flatten-form"}]
        verify_stream_contains(request, "url", "http://example.test")

    async def test_stage_only_url_request_is_multipart_async(
        self,
        mock_async_client: AsyncGotenbergClient,
        httpx_mock: HTTPXMock,
    ):
        httpx_mock.add_response(method="POST")

        await mock_async_client.chromium.url_to_pdf().url("http://example.test").add_stage(FlattenForm()).run()

        assert httpx_mock.get_request().headers["Content-Type"].startswith("multipart/form-data")

    def test_url_request_without_stages_is_still_multipart(
        self,
        mock_sync_client: GotenbergClient,
        httpx_mock: HTTPXMock,
    ):
        httpx_mock.add_response(method="POST")

        mock_sync_client.chromium.url_to_pdf().url("http://example.test").run()

        assert httpx_mock.get_request().headers["Content-Type"].startswith("multipart/form-data")

    def test_stage_files_keep_their_uploads(
        self,
        mock_sync_client: GotenbergClient,
        httpx_mock: HTTPXMock,
        tmp_path: Path,
    ):
        httpx_mock.add_response(method="POST")
        pdf = tmp_path / "other.pdf"
        pdf.write_bytes(b"%PDF-1.4")

        mock_sync_client.chromium.url_to_pdf().url("http://example.test").add_stage(Attach(file=pdf)).run()

        request = httpx_mock.get_request()
        assert request.headers["Content-Type"].startswith("multipart/form-data")
        assert b'filename="stage-1-other.pdf"' in request.content
