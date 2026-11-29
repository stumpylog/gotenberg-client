# SPDX-FileCopyrightText: 2025-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0

# SPDX-FileCopyrightText: 2023-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
import json
from collections.abc import Iterable
from collections.abc import Mapping
from datetime import timedelta
from http import HTTPStatus
from pathlib import Path
from typing import Final
from typing import Literal

from gotenberg_client._errors import NegativeWaitDurationError
from gotenberg_client._typing_compat import Self
from gotenberg_client._utils import bool_to_form
from gotenberg_client.options import CookieJar
from gotenberg_client.options import PageMarginsType
from gotenberg_client.options import PageOrientation
from gotenberg_client.options import PageSize
from gotenberg_client.options import PaperSize

ConsoleMessageType = Literal["log", "debug", "info", "warning", "error", "assert"]


class SinglePageMixin:
    """
    See [documentation](https://gotenberg.dev/docs/routes#page-properties-chromium) for more details

    Allows configuring the 'singlePage' property for Chromium-based conversions.
    This property instructs Chromium to render the output PDF as a single-page document.

    Note:  This setting can affect the rendering of complex documents, particularly those with
    embedded forms or interactive elements.  Experimentation may be necessary to
    achieve the desired outcome.
    """

    def single_page(self, *, use_single_page: bool) -> Self:
        """
        Sets the 'singlePage' property to True or False.

        Args:
            use_single_page:  Boolean value indicating whether to render the PDF as a single page.
                              True means treat the document as a single page; False means
                              render it as a multi-page document.

        Returns:
            self: The current instance of the route, allowing for method chaining.
        """
        self._form_data.update(bool_to_form("singlePage", use_single_page))  # type: ignore[attr-defined,misc]
        return self


class PageSizeMixin:
    """
    See [documentation](https://gotenberg.dev/docs/routes#page-properties-chromium) for more details

    Allows configuring the 'pageSize' property for Chromium-based conversions.
    This property defines the dimensions of the output PDF page.
    """

    def size(self, size: PageSize) -> Self:
        """
        Sets the 'pageSize' property to a specified page size.

        Args:
            size: A `PageSize` class representing the desired page size
                  with height, width and units

        Returns:
            self: The current instance of the class, allowing for method chaining.

        """
        self._form_data.update(size.to_form())  # type: ignore[attr-defined,misc]
        return self

    def paper_size(self, paper_size: PaperSize) -> Self:
        """
        Sets the 'paperSize' property to a named paper size.

        Chromium prints on Letter without it. `size` sets a custom width and height, and each of those
        overrides one side of the named paper size.

        Args:
            paper_size: A `PaperSize` member, such as `PaperSize.A4`.

        Returns:
            self: The current instance of the class, allowing for method chaining.
        """
        self._form_data.update(paper_size.to_form())  # type: ignore[attr-defined,misc]
        return self


class MarginMixin:
    """
    See [documentation](https://gotenberg.dev/docs/routes#page-properties-chromium) for more details.
    """

    def margins(self, margins: PageMarginsType) -> Self:
        """
        Sets the specified page margins.

        Args:
            margins: A `PageMarginsType` class representing the desired page margins.

        Returns:
            self: The current instance of the class, allowing for method chaining.
        """
        self._form_data.update(margins.to_form())  # type: ignore[attr-defined,misc]
        return self


class CssPageSizeMixin:
    """
    See [documentation](https://gotenberg.dev/docs/routes#page-properties-chromium) for more details.
    """

    def prefer_css_page_size(self) -> Self:
        """
        Sets the 'preferCssPageSize' property to 'true'.

        Returns:
            self: The current instance of the class, allowing for method chaining.
        """
        self._form_data.update(bool_to_form("preferCssPageSize", True))  # type: ignore[attr-defined,misc]
        return self

    def prefer_set_page_size(self) -> Self:
        """
        Sets the 'preferCssPageSize' property to 'false'.

        Returns:
            self: The current instance of the class, allowing for method chaining.
        """
        self._form_data.update(bool_to_form("preferCssPageSize", False))  # type: ignore[attr-defined,misc]
        return self


class NativeBookmarksMixin:
    """
    See [documentation](https://gotenberg.dev/docs/chromium/convert-html#add-bookmarks-and-tags) for more details.
    """

    def native_bookmarks(self, *, generate: bool) -> Self:
        """
        Sets the 'nativeBookmarks' property. Chromium builds bookmarks from the page's headings, and the
        option implies a tagged PDF.

        Args:
            generate: Whether Chromium builds bookmarks from the headings.

        Returns:
            self: The current instance of the class, allowing for method chaining.

        """
        self._form_data.update(bool_to_form("nativeBookmarks", generate))  # type: ignore[attr-defined,misc]
        return self


class PrintBackgroundMixin:
    """
    See [documentation](https://gotenberg.dev/docs/routes#page-properties-chromium) for more details.
    """

    def print_background(self, *, print_background: bool) -> Self:
        """
        Enables or disables printing the page background.

        Args:
            print_background: True to print the background, False to not print it.

        Returns:
            self: The current instance of the class, allowing for method chaining.
        """
        self._form_data.update(bool_to_form("printBackground", print_background))  # type: ignore[attr-defined,misc]
        return self

    def background_graphics(self) -> Self:
        """
        Enables printing of the page background.  Equivalent to print_background(print_background=True).

        Returns:
            self: The current instance of the class, allowing for method chaining.
        """
        return self.print_background(print_background=True)

    def no_background_graphics(self) -> Self:
        """
        Disables printing of the page background. Equivalent to print_background(print_background=False).

        Returns:
            self: The current instance of the class, allowing for method chaining.
        """
        return self.print_background(print_background=False)


class OmitBackgroundMixin:
    """
    See [documentation](https://gotenberg.dev/docs/routes#page-properties-chromium) for more details.
    """

    def omit_background(self, *, omit_background: bool) -> Self:
        """
        Enables or disables the omission of the page background.

        Args:
            omit_background: True to omit the background, False to include it.

        Returns:
            self: The current instance of the class, allowing for method chaining.
        """
        self._form_data.update(bool_to_form("omitBackground", omit_background))  # type: ignore[attr-defined,misc]
        return self

    def hide_background(self) -> Self:
        """
        Omits the page background. Equivalent to omit_background(omit_background=True).

        Returns:
            self: The current instance of the class, allowing for method chaining.
        """
        return self.omit_background(omit_background=True)

    def show_background(self) -> Self:
        """
        Includes the page background. Equivalent to omit_background(omit_background=False).

        Returns:
            self: The current instance of the class, allowing for method chaining.
        """
        return self.omit_background(omit_background=False)


class PageOrientMixin:
    """
    See [documentation](https://gotenberg.dev/docs/routes#page-properties-chromium) for more details.
    """

    def orient(self, orient: PageOrientation) -> Self:
        """
        Sets the page orientation to either Portrait or Landscape.

        Args:
            orient: The desired PageOrientation (PageOrientation.Portrait or PageOrientation.Landscape).

        Returns:
            self: The current instance of the class, allowing for method chaining.
        """
        self._form_data.update(orient.to_form())  # type: ignore[attr-defined,misc]
        return self


class ScaleMixin:
    """
    See [documentation](https://gotenberg.dev/docs/routes#page-properties-chromium) for more details.

    Allows specifying a scale factor for the generated PDF. This can be used to
    increase or decrease the size of the content.
    """

    def scale(self, scale: float) -> Self:
        """
        Sets the scale factor for the generated PDF.

        Args:
            scale: The scale factor.  A float or integer representing the desired
                   scale.  For example, a scale of 2.0 will double the size,
                   while a scale of 0.5 will halve the size.

        Returns:
            self: The current instance of the class, allowing for method chaining.
        """
        self._form_data.update({"scale": str(scale)})  # type: ignore[attr-defined,misc]
        return self


class NativePagesMixin:
    """
    Allows for selecting specific pages or ranges of pages to be printed by Chromium.

    See [documentation](https://gotenberg.dev/docs/chromium/convert-html) for more details.
    """

    def native_pages(self, pages: str) -> Self:
        """
        Sets the 'nativePages' property, the pages Chromium prints.

        Args:
            pages: The pages in Chromium's syntax, such as "1-5", "1,3,5" or "2-4,7". A page past the end of
                   the document makes Gotenberg answer 400.

        Returns:
            self: The current instance of the class, allowing for method chaining.
        """
        self._form_data.update({"nativePages": pages})  # type: ignore[attr-defined,misc]
        return self


class HeaderFooterMixin:
    """
     Allows specifying a header and/or footer HTML file to be included in
    the generated PDF.

    See [documentation](https://gotenberg.dev/docs/routes#header-footer-chromium) for more details.

    """

    def header(self, header: Path) -> Self:
        """
        Adds a header HTML file to the generated PDF.

        Args:
            header: A Path object representing the path to the header HTML file.

        Returns:
            self: The current instance of the class, allowing for method chaining.
        """
        self._add_file_map(header, name="header.html")  # type: ignore[attr-defined]
        return self

    def footer(self, footer: Path) -> Self:
        """
        Adds a footer HTML file to the generated PDF.

        Args:
            footer: A Path object representing the path to the footer HTML file.

        Returns:
            self: The current instance of the class, allowing for method chaining.
        """
        self._add_file_map(footer, name="footer.html")  # type: ignore[attr-defined]
        return self

    def string_header(self, html: str) -> Self:
        """
        Sets the header from an in-memory HTML string instead of a file path.
        """
        self._add_in_memory_file(html, name="header.html", mime_type="text/html")  # type: ignore[attr-defined]
        return self

    def string_footer(self, html: str) -> Self:
        """
        Sets the footer from an in-memory HTML string instead of a file path.
        """
        self._add_in_memory_file(html, name="footer.html", mime_type="text/html")  # type: ignore[attr-defined]
        return self


class RenderControlMixin:
    """

    Provides control over the rendering process, allowing to specify a delay
    before rendering begins and to specify an expression to wait for.


    See [documentation](https://gotenberg.dev/docs/routes#wait-before-rendering-chromium) for more details.

    """

    def render_wait(self, wait: float | timedelta) -> Self:
        """
        Specifies the delay before rendering begins.

        Args:
            wait: The delay before rendering begins. This can be a float or integer
                    representing seconds, or a timedelta object.

        Returns:
            self: The current instance of the class, allowing for method chaining.

        Raises:
            NegativeWaitDurationError: If the wait duration is negative.
        """
        time_s = wait.total_seconds() if isinstance(wait, timedelta) else wait
        if time_s < 0:
            raise NegativeWaitDurationError
        self._form_data.update({"waitDelay": f"{time_s}s"})  # type: ignore[attr-defined,misc]
        return self

    def render_expression(self, expr: str) -> Self:
        """
        Specifies an expression to wait for before rendering begins.

        Args:
            expr: The expression to wait for.  The exact format and behavior depend
                    on the underlying rendering engine.  Consult the Gotenberg
                    documentation for details.

        Returns:
            self: The current instance of the class, allowing for method chaining.
        """
        self._form_data.update({"waitForExpression": expr})  # type: ignore[attr-defined,misc]
        return self

    def wait_for_window_status(self, status: str) -> Self:
        """
        Waits until `window.status` equals the given value before rendering.

        Args:
            status: The value `window.status` must reach.

        Returns:
            self: The current instance of the class, allowing for method chaining.
        """
        self._form_data.update({"waitForWindowStatus": status})  # type: ignore[attr-defined,misc]
        return self


class EmulatedMediaMixin:
    """
    Allows to emulate different media types (print or screen) during rendering.

    See [documentation](https://gotenberg.dev/docs/routes#emulated-media-type-chromium) for more details.
    """

    def media_type(self, media_type: Literal["print", "screen"]) -> Self:
        """
        Specifies the emulated media type.

        Args:
          media_type: The media type to emulate.  Must be either "print" or "screen".

        Returns:
          self: The current instance of the class, allowing for method chaining.
        """
        self._form_data.update({"emulatedMediaType": media_type})  # type: ignore[attr-defined,misc]
        return self


class CookiesMixin:
    """
    Allows to set cookies for the route

    See [documentation](https://gotenberg.dev/docs/routes#cookies-chromium) for more details.
    """

    def cookies(self, cookies: list[CookieJar]) -> Self:
        """
        Sets cookies for the rendering process.

        Args:
          cookies: A list of CookieJar objects, each representing a cookie.

        Returns:
          self: The current instance of the class, allowing for method chaining.
        """
        cookie_dicts = [x.asdict() for x in cookies]
        self._form_data.update({"cookies": json.dumps(cookie_dicts)})  # type: ignore[attr-defined,misc]
        return self


class CustomHTTPHeaderMixin:
    """
    https://gotenberg.dev/docs/routes#custom-http-headers-chromium
    """

    def user_agent(self, agent: str) -> Self:
        self._form_data.update({"userAgent": agent})  # type: ignore[attr-defined,misc]
        return self

    def headers(self, headers: dict[str, str]) -> Self:
        json_str = json.dumps(headers)
        self._form_data.update({"extraHttpHeaders": json_str})  # type: ignore[attr-defined,misc]
        return self


class InvalidStatusCodesMixin:
    """
    https://gotenberg.dev/docs/routes#invalid-http-status-codes-chromium
    """

    def fail_on_status_codes(self, codes: Iterable[HTTPStatus]) -> Self:
        codes_str = ",".join([str(int(x)) for x in codes])
        self._form_data.update({"failOnHttpStatusCodes": f"[{codes_str}]"})  # type: ignore[attr-defined,misc]
        return self


class NetworkErrorsMixin:
    """
    https://gotenberg.dev/docs/routes#network-errors-chromium
    """

    def fail_on_resource_loading_failed(self, *, fail_on_resource_loading_failed: bool) -> Self:
        self._form_data.update(bool_to_form("failOnResourceLoadingFailed", fail_on_resource_loading_failed))  # type: ignore[attr-defined,misc]
        return self


class ConsoleExceptionMixin:
    """
    https://gotenberg.dev/docs/routes#console-exceptions-chromium
    """

    def fail_on_console_exception(self, *, fail_on_console_exception: bool) -> Self:
        """
        Enable or disable failing on console exceptions
        """
        self._form_data.update(bool_to_form("failOnConsoleExceptions", fail_on_console_exception))  # type: ignore[attr-defined,misc]
        return self

    def fail_on_exceptions(self) -> Self:
        """
        Enable failing on console exceptions
        """
        return self.fail_on_console_exception(fail_on_console_exception=True)

    def dont_fail_on_exceptions(self) -> Self:
        """
        Disable failing on console exceptions
        """
        return self.fail_on_console_exception(fail_on_console_exception=False)

    def fail_on_console_message_types(self, types: Iterable[ConsoleMessageType]) -> Self:
        """
        Fails the conversion (409) when the page writes a console message of one of the given types.

        Args:
            types: Any of "log", "debug", "info", "warning", "error" or "assert".
        """
        self._form_data.update({"failOnConsoleMessageTypes": json.dumps(list(types))})  # type: ignore[attr-defined,misc]
        return self


class PerformanceModeMixin:
    """
    Enables or disables performance mode by controlling the skipNetworkIdleEvent behavior.

    See [documentation](https://gotenberg.dev/docs/routes#performance-mode-chromium) for more details.

    Gotenberg 9 skips the network idle event unless told otherwise.
    """

    def performance_mode(self, *, use_performance_mode: bool) -> Self:
        self._form_data.update(bool_to_form("skipNetworkIdleEvent", use_performance_mode))  # type: ignore[attr-defined,misc]
        return self

    def skip_network_idle(self) -> Self:
        return self.performance_mode(use_performance_mode=True)

    def use_network_idle(self) -> Self:
        return self.performance_mode(use_performance_mode=False)


class ScreenShotSettingsMixin:
    """
    https://gotenberg.dev/docs/routes#screenshots-route
    """

    QUALITY_MAX: Final[int] = 100
    QUALITY_MIN: Final[int] = 1

    def width(self, width: int) -> Self:
        self._form_data.update({"width": str(width)})  # type: ignore[attr-defined,misc]
        return self

    def height(self, height: int) -> Self:
        self._form_data.update({"height": str(height)})  # type: ignore[attr-defined,misc]
        return self

    def clip(self, *, clip: bool) -> Self:
        self._form_data.update(bool_to_form("clip", clip))  # type: ignore[attr-defined,misc]
        return self

    def clip_to_dimensions(self) -> Self:
        return self.clip(clip=True)

    def no_clip_to_dimensions(self) -> Self:
        return self.clip(clip=False)

    def output_format(self, output_format: Literal["png", "jpeg", "webp"] = "png") -> Self:
        """
        Sets the output format for the screenshot.

        Args:
            output_format (Literal["png", "jpeg", "webp"], optional): The desired output format. Defaults to "png".

        Returns:
            ScreenshotRoute: This object itself for method chaining.
        """

        self._form_data.update({"format": output_format})  # type: ignore[attr-defined,misc]
        return self

    def quality(self, quality: int) -> Self:
        """
        Sets the quality of the screenshot (1-100). Values outside the range are clamped, with a warning.

        Args:
            quality (int): The desired quality level (1-100).

        Returns:
            ScreenshotRoute: This object itself for method chaining.
        """

        if quality > self.QUALITY_MAX:
            self._log.warning(f"quality {quality} is above {self.QUALITY_MAX}, resetting to {self.QUALITY_MAX}")  # type: ignore[attr-defined,misc]
            quality = self.QUALITY_MAX
        elif quality < self.QUALITY_MIN:
            self._log.warning(f"quality {quality} is below {self.QUALITY_MIN}, resetting to {self.QUALITY_MIN}")  # type: ignore[attr-defined,misc]
            quality = self.QUALITY_MIN

        self._form_data.update({"quality": str(quality)})  # type: ignore[attr-defined,misc]
        return self

    def selector(self, selector: str) -> Self:
        """
        Captures the first element matching the CSS selector, over `clip`. Gotenberg answers 400 when no
        visible element matches.
        """
        self._form_data.update({"selector": selector})  # type: ignore[attr-defined,misc]
        return self

    def device_scale_factor(self, factor: float) -> Self:
        """
        Sets the image pixels per CSS pixel, so `2` doubles the resolution.
        """
        self._form_data.update({"deviceScaleFactor": str(factor)})  # type: ignore[attr-defined,misc]
        return self

    def image_optimize(self, *, optimize_for_speed: bool) -> Self:
        self._form_data.update(bool_to_form("optimizeForSpeed", optimize_for_speed))  # type: ignore[attr-defined,misc]
        return self

    def image_optimize_for_speed(self) -> Self:
        """
        Sets the optimization mode to prioritize speed.

        Returns:
            ScreenshotRoute: This object itself for method chaining.
        """
        return self.image_optimize(optimize_for_speed=True)

    def image_optimize_for_quality(self) -> Self:
        """
        Sets the optimization mode to prioritize size reduction.

        Returns:
            ScreenshotRoute: This object itself for method chaining.
        """
        return self.image_optimize(optimize_for_speed=False)


class WaitForSelectorMixin:
    """
    https://gotenberg.dev/docs/convert-with-chromium/convert-url-to-pdf#javascript-timing
    Wait for a CSS selector to appear before rendering.
    """

    def wait_for_selector(self, selector: str) -> Self:
        self._form_data.update({"waitForSelector": selector})  # type: ignore[attr-defined,misc]
        return self


class EmulatedMediaFeaturesMixin:
    """
    https://gotenberg.dev/docs/convert-with-chromium/convert-url-to-pdf#emulated-media-type
    Override specific CSS media features (e.g., prefers-color-scheme).
    """

    def emulated_media_features(self, features: Mapping[str, str]) -> Self:
        """
        Sets the CSS media features the page sees, such as `{"prefers-color-scheme": "dark"}`.

        Gotenberg 9 takes a JSON object keyed by feature name.
        """
        self._form_data.update({"emulatedMediaFeatures": json.dumps(dict(features))})  # type: ignore[attr-defined,misc]
        return self


class ResourceStatusCodesMixin:
    """
    https://gotenberg.dev/docs/convert-with-chromium/convert-url-to-pdf#invalid-http-status-codes
    Fail the conversion if any loaded resource returns one of the specified HTTP status codes.
    """

    def fail_on_resource_status_codes(self, codes: Iterable[HTTPStatus]) -> Self:
        codes_str = ",".join([str(int(x)) for x in codes])
        self._form_data.update({"failOnResourceHttpStatusCodes": f"[{codes_str}]"})  # type: ignore[attr-defined,misc]
        return self


class IgnoreResourceDomainsMixin:
    """
    https://gotenberg.dev/docs/convert-with-chromium/convert-url-to-pdf#invalid-http-status-codes
    Domains to exclude from resource status code checking.
    """

    def ignore_resource_status_domains(self, domains: list[str]) -> Self:
        self._form_data.update({"ignoreResourceHttpStatusDomains": json.dumps(domains)})  # type: ignore[attr-defined,misc]
        return self


class NetworkAlmostIdleMixin:
    """
    https://gotenberg.dev/docs/chromium/convert-html#wait-for-the-network
    Controls whether Chromium waits for the network to go 'almost idle' before rendering.
    """

    def skip_network_almost_idle_event(self, *, skip: bool) -> Self:
        """
        Sets the 'skipNetworkAlmostIdleEvent' property. Gotenberg 9 skips the event by default, `False` waits.
        """
        self._form_data.update(bool_to_form("skipNetworkAlmostIdleEvent", skip))  # type: ignore[attr-defined,misc]
        return self


class NativeTaggedPdfMixin:
    """
    https://gotenberg.dev/docs/chromium/convert-html#add-bookmarks-and-tags
    Have Chromium write a tagged (structured) PDF for improved accessibility.
    """

    def native_tagged_pdf(self, *, generate: bool) -> Self:
        self._form_data.update(bool_to_form("nativeTaggedPdf", generate))  # type: ignore[attr-defined,misc]
        return self
