# API Routes

## Chromium

Access to the Chromium module of Gotenberg, as documented
[here](https://gotenberg.dev/docs/routes#convert-with-chromium).

### URL into PDF

[Gotenberg Documentation Link](https://gotenberg.dev/docs/routes#url-into-pdf-route)

Route Access: `client.chromium.url_to_pdf()`

Required Properties:

- `.url("http://localhost:8888")`

See also [common Chromium options](#chromium-common-options)

### HTML file into PDF

[Gotenberg Documentation Link](https://gotenberg.dev/docs/routes#html-file-into-pdf-route)

Route Access: `client.chromium.html_to_pdf()`

Required Properties:

- An index file is required:
    - `.index(Path("index.html"))` sets the index from an HTML file
    - `.string_index("<html></html>")` sets the index as the HTML string

Optional Properties:

- Provide additional resource files as needed:
    - `.resource(Path("file-here"))` or `.resources([Path("file1"), Path("file2")])` adds the file or files as a resource for the HTML index
    - Add a single string resource with `.string_resource("file content", name="style.css")`
    - Add multiple string resources with `.string_resources([("content", "name.css", "text/css"), ...])`

See also [common Chromium options](#chromium-common-options).

!!! note

    `string_resource` and `string_resources` currently only support text data, not binary data

### Markdown file(s) into PDF

[Gotenberg Documentation Link](https://gotenberg.dev/docs/routes#markdown-files-into-pdf-route)

Route Access: `client.chromium.markdown_to_pdf()`

Required Properties:

- An index file is required:
    - `.index(Path("index.html"))` sets the index from an HTML file
    - `.string_index("<html></html>")` sets the index as the HTML string
- At least one Markdown file:
    - `.markdown_file(Path("readme.md"))` adds a single Markdown file
    - `.markdown_files([Path("a.md"), Path("b.md")])` adds multiple Markdown files

Optional Properties:

- Provide additional resource files as needed:
    - `.resource(Path("file-here"))` or `.resources([Path("file1"), Path("file2")])` adds the file or files as a resource for the HTML index
    - Add string resources with `.string_resource("file content", name="style.css")`

See also [common Chromium options](#chromium-common-options).

!!! note

    `string_resource` currently only supports text data, not binary data

### Screenshot Routes

[Gotenberg Documentation Link](https://gotenberg.dev/docs/routes#screenshots-route)

Three screenshot routes are available, each corresponding to a different input source:

| Route Access                            | Input                                                                               |
| --------------------------------------- | ----------------------------------------------------------------------------------- |
| `client.chromium.screenshot_url()`      | A URL — use `.url("https://example.com")`                                           |
| `client.chromium.screenshot_html()`     | An HTML file — uses the same `.index()` / `.resource()` methods as HTML-to-PDF      |
| `client.chromium.screenshot_markdown()` | Markdown — uses the same `.index()` / `.markdown_file()` methods as Markdown-to-PDF |

#### Common Settings

| Gotenberg Option  | Route Configuration                                                                     | Python Type                      | Notes                               |
| ----------------- | --------------------------------------------------------------------------------------- | -------------------------------- | ----------------------------------- |
| width             | `.width()`                                                                              | `int`                            |                                     |
| height            | `.height()`                                                                             | `int`                            |                                     |
| clip              | `.clip()` or `.clip_to_dimensions()` or `.no_clip_to_dimensions()`                      | `bool`                           |                                     |
| format            | `.output_format()`                                                                      | `Literal["png", "jpeg", "webp"]` | defaults to `"png"`                 |
| quality           | `.quality()`                                                                            | `int`, between 1 and 100         | out-of-range values are clamped     |
| selector          | `.selector()`                                                                           | `str`                            | captures the first matching element |
| deviceScaleFactor | `.device_scale_factor()`                                                                | `int \| float`                   | `2` doubles the resolution          |
| omitBackground    | `.omit_background()` or `.hide_background()` or `.show_background()`                    | `bool`                           |                                     |
| optimizeForSpeed  | `.image_optimize()` or `.image_optimize_for_speed()` or `.image_optimize_for_quality()` | `bool`                           |                                     |

This route also supports other Chromium options:

- [Wait Before Rendering](#render-control)
- [JavaScript Timing](#javascript-timing)
- [Emulated Media Type](#emulated-media-type)
- [Emulated Media Features](#emulated-media-features)
- [Cookies](#cookies)
- [Custom HTTP headers](#custom-http-headers)
- [Invalid HTTP Status Codes](#http-status-codes)
- [Resource Status Codes](#resource-status-codes)
- [Console Exceptions](#console-exceptions)
- [Network Errors](#network-errors)
- [Performance Mode](#performance-mode)

### Chromium Common Options

#### Page Properties

[Gotenberg Documentation Link](https://gotenberg.dev/docs/routes#page-properties-chromium)

| Gotenberg Option                                                                                | Route Configuration                                                       | Python Type                   | Notes                                                                                      |
| ----------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------- | ----------------------------- | ------------------------------------------------------------------------------------------ |
| `singlePage`                                                                                    | `.single_page()`                                                          | `bool`                        | keyword only                                                                               |
| <ul><li>`paperWidth`</li><li>`paperHeight`</li></ul>                                            | `.size()`                                                                 | `PageSize`                    |                                                                                            |
| <ul><li>`marginTop`</li><li>`marginBottom`</li><li>`marginLeft`</li><li>`marginRight`</li></ul> | `.margins()`                                                              | `PageMarginsType`             |                                                                                            |
| `preferCssPageSize`                                                                             | <ul><li>`.prefer_css_page_size()`<li>`.prefer_set_page_size()`</li></ul>  | N/A                           |                                                                                            |
| `printBackground`                                                                               | <ul><li>`.background_graphics()`<li>`.no_background_graphics()`</li></ul> | N/A                           |                                                                                            |
| `omitBackground`                                                                                | <ul><li>`.hide_background()`<li>`.show_background()`</li></ul>            | N/A                           |                                                                                            |
| `landscape`                                                                                     | `.orient()`                                                               | `PageOrientation`             |                                                                                            |
| `scale`                                                                                         | `.scale()`                                                                | <code>int &#124; float</code> |                                                                                            |
| `paperSize`                                                                                     | `.paper_size()`                                                           | `PaperSize`                   | `A3`, `A4`, `A5`, `B4`, `B5`, `Letter`, `Legal` or `Tabloid`; `.size()` overrides one side |
| `nativePages`                                                                                   | `.native_pages()`                                                         | `str`                         | e.g. `"1-5,8,11-13"`                                                                       |
| `nativeBookmarks`                                                                               | `.native_bookmarks(*, generate)`                                          | `bool`                        | keyword only; builds bookmarks from the headings and implies a tagged PDF                  |
| `nativeTaggedPdf`                                                                               | `.native_tagged_pdf(*, generate)`                                         | `bool`                        | keyword only                                                                               |

#### Header & Footer

[Gotenberg Documentation Link](https://gotenberg.dev/docs/routes#header-footer-chromium)

| Gotenberg Option | Route Configuration    | Python Type | Notes                                         |
| ---------------- | ---------------------- | ----------- | --------------------------------------------- |
| `header.html`    | `.header()`            | `Path`      |                                               |
| `footer.html`    | `.footer()`            | `Path`      |                                               |
| `header.html`    | `.string_header(html)` | `str`       | sets the header from an in-memory HTML string |
| `footer.html`    | `.string_footer(html)` | `str`       | sets the footer from an in-memory HTML string |

#### Render Control

[Gotenberg Documentation Link](https://gotenberg.dev/docs/routes#wait-before-rendering-chromium)

| Gotenberg Option      | Route Configuration         | Python Type                                    | Notes                                          |
| --------------------- | --------------------------- | ---------------------------------------------- | ---------------------------------------------- |
| `waitDelay`           | `.render_wait()`            | <code>int &#124; float &#124; timedelta</code> | Raises `NegativeWaitDurationError` if negative |
| `waitForExpression`   | `.render_expression()`      | `str`                                          |                                                |
| `waitForWindowStatus` | `.wait_for_window_status()` | `str`                                          | Waits until `window.status` equals the value   |

#### Emulated Media Type

[Gotenberg Documentation Link](https://gotenberg.dev/docs/routes#emulated-media-type-chromium)

| Gotenberg Option    | Route Configuration | Python Type                  | Notes |
| ------------------- | ------------------- | ---------------------------- | ----- |
| `emulatedMediaType` | `.media_type()`     | `Literal["print", "screen"]` |       |

#### Cookies

[Gotenberg Documentation Link](https://gotenberg.dev/docs/routes#cookies-chromium)

| Gotenberg Option | Route Configuration | Python Type       | Notes |
| ---------------- | ------------------- | ----------------- | ----- |
| `cookies`        | `.cookies()`        | `list[CookieJar]` |       |

#### Custom HTTP Headers

[Gotenberg Documentation Link](https://gotenberg.dev/docs/routes#custom-http-headers-chromium)

| Gotenberg Option   | Route Configuration | Python Type      | Notes                                                 |
| ------------------ | ------------------- | ---------------- | ----------------------------------------------------- |
| `extraHttpHeaders` | `.headers()`        | `dict[str, str]` | The dictionary of values will be JSON encoded for you |
| `userAgent`        | `.user_agent()`     | `str`            |                                                       |

#### HTTP Status Codes

[Gotenberg Documentation Link](https://gotenberg.dev/docs/routes#invalid-http-status-codes-chromium)

| Gotenberg Option        | Route Configuration       | Python Type            | Notes |
| ----------------------- | ------------------------- | ---------------------- | ----- |
| `failOnHttpStatusCodes` | `.fail_on_status_codes()` | `Iterable[HTTPStatus]` |       |

#### Network Errors

[Gotenberg Documentation Link](https://gotenberg.dev/docs/routes#network-errors-chromium)

| Gotenberg Option              | Route Configuration                                                          | Python Type | Notes |
| ----------------------------- | ---------------------------------------------------------------------------- | ----------- | ----- |
| `failOnResourceLoadingFailed` | `.fail_on_resource_loading_failed(*, fail_on_resource_loading_failed: bool)` | `bool`      |       |

#### Console Exceptions

[Gotenberg Documentation Link](https://gotenberg.dev/docs/routes#console-exceptions-chromium)

| Gotenberg Option            | Route Configuration                                                       | Python Type                                                               | Notes                |
| --------------------------- | ------------------------------------------------------------------------- | ------------------------------------------------------------------------- | -------------------- |
| `failOnConsoleExceptions`   | <ul><li>`.fail_on_exceptions()`<li>`.dont_fail_on_exceptions()`</li></ul> | N/A                                                                       |                      |
| `failOnConsoleMessageTypes` | `.fail_on_console_message_types()`                                        | `Iterable[Literal["log", "debug", "info", "warning", "error", "assert"]]` | JSON encoded for you |

#### Performance Mode

[Gotenberg Documentation Link](https://gotenberg.dev/docs/routes#performance-mode-chromium)

| Gotenberg Option             | Route Configuration                                               | Python Type | Notes        |
| ---------------------------- | ----------------------------------------------------------------- | ----------- | ------------ |
| `skipNetworkIdleEvent`       | <ul><li>`.skip_network_idle()`<li>`.use_network_idle()`</li></ul> | N/A         |              |
| `skipNetworkAlmostIdleEvent` | `.skip_network_almost_idle_event(*, skip)`                        | `bool`      | keyword only |

#### JavaScript Timing

[Gotenberg Documentation](https://gotenberg.dev/docs/convert-with-chromium/convert-url-to-pdf#javascript-timing)

| Gotenberg Option  | Route Configuration    | Python Type | Notes |
| ----------------- | ---------------------- | ----------- | ----- |
| `waitForSelector` | `.wait_for_selector()` | `str`       |       |

#### Emulated Media Features

[Gotenberg Documentation](https://gotenberg.dev/docs/convert-with-chromium/convert-url-to-pdf#emulated-media-type)

| Gotenberg Option        | Route Configuration          | Python Type         | Notes                                   |
| ----------------------- | ---------------------------- | ------------------- | --------------------------------------- |
| `emulatedMediaFeatures` | `.emulated_media_features()` | `Mapping[str, str]` | e.g. `{"prefers-color-scheme": "dark"}` |

#### Resource Status Codes

[Gotenberg Documentation](https://gotenberg.dev/docs/convert-with-chromium/convert-url-to-pdf#invalid-http-status-codes)

| Gotenberg Option                  | Route Configuration                 | Python Type            | Notes |
| --------------------------------- | ----------------------------------- | ---------------------- | ----- |
| `failOnResourceHttpStatusCodes`   | `.fail_on_resource_status_codes()`  | `Iterable[HTTPStatus]` |       |
| `ignoreResourceHttpStatusDomains` | `.ignore_resource_status_domains()` | `list[str]`            |       |

#### Stages

[Gotenberg Documentation](https://gotenberg.dev/docs/chromium/convert-html#add-stages)

The three conversion routes run stages on the PDF Chromium prints, in the order they were added. Every PDF/A, PDF/UA, metadata, stamp, encrypt, split, flatten, rotate, embed and optimize operation is a stage. The screenshot routes take no stages.

| Route Method    | Python Type       | Notes                            |
| --------------- | ----------------- | -------------------------------- |
| `.add_stage()`  | `Stage`           | Appends one stage                |
| `.add_stages()` | `Iterable[Stage]` | Appends several stages, in order |

```python
from gotenberg_client import GotenbergClient
from gotenberg_client.options import PdfAFormat
from gotenberg_client.stages import Remediate
from gotenberg_client.stages import SetMetadata
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.chromium.html_to_pdf()
    response = (
        route.index(Path("my-index.html"))
        .add_stage(SetMetadata(title="My Document", author="John Doe"))
        .add_stage(Remediate(PdfAFormat.A2b))
        .run()
    )
```

A route that sends stages always sends `multipart/form-data`, even when it uploads no file, as the URL route does.

#### Archives and Download From

| Gotenberg Option | Route Configuration | Python Type             | Notes                                                                                     |
| ---------------- | ------------------- | ----------------------- | ----------------------------------------------------------------------------------------- |
| `archives`       | `.archives()`       | `list[Path]`            | ZIP files Gotenberg unpacks, each entry counting as an uploaded file; folders are dropped |
| `downloadFrom`   | `.download_from()`  | `list[DownloadFromUrl]` | See [Download From](#download-from)                                                       |

## LibreOffice

### Office Documents to PDF

| Gotenberg Link                                                  | Route Access                   | Required Properties                                                                                                                                                      | Optional Properties                                       |
| --------------------------------------------------------------- | ------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------- |
| [Documentation](https://gotenberg.dev/docs/libreoffice/convert) | `client.libre_office.to_pdf()` | <p>Any of:</p><ul><li>`.convert(Path("mydoc.docx"))`</li><li>`.convert_files([Path("mydoc.docx")])`</li><li>`.convert_in_memory_file(data, name="mydoc.docx")`</li></ul> | See [common LibreOffice options](#libreoffice-properties) |

!!! note

    `convert` / `convert_in_memory_file` may be called multiple times

!!! note

    `convert_files` is a convenience method to convert a list of files into PDF

### LibreOffice Properties

Gotenberg 9 names the fields that LibreOffice itself handles with a `native` prefix. A stage does the same job on the PDF afterwards, the same way for every route, for example `StampText` for `nativeWatermarkText` and `Remediate` for `nativePdfa`.

#### Page Properties

[Gotenberg Documentation](https://gotenberg.dev/docs/libreoffice/convert)

| Gotenberg Option                                     | Route Configuration                      | Python Type       | Notes                                                                                                     |
| ---------------------------------------------------- | ---------------------------------------- | ----------------- | --------------------------------------------------------------------------------------------------------- |
| `landscape`                                          | `.orient()`                              | `PageOrientation` |                                                                                                           |
| `paperSize`                                          | `.paper_size()`                          | `PaperSize`       | `A3`, `A4`, `A5`, `B4`, `B5`, `Letter`, `Legal` or `Tabloid`; each document keeps its own size without it |
| <ul><li>`paperWidth`</li><li>`paperHeight`</li></ul> | `.size()`                                | `PageSize`        | each overrides one side of `paperSize`; without `paperSize`, set both                                     |
| `nativePages`                                        | `.native_pages()`                        | `str`             | e.g. `"1-5,8,11-13"`                                                                                      |
| `nativeBookmarks`                                    | `.native_bookmarks(*, generate)`         | `bool`            | keyword only                                                                                              |
| `nativeTaggedPdf`                                    | `.native_tagged_pdf(*, generate)`        | `bool`            | keyword only; a tagged PDF without declaring PDF/UA                                                       |
| `singlePage`                                         | `.single_page(*, use_single_page)`       | `bool`            | keyword only; spreadsheets only                                                                           |
| `exportFormFields`                                   | `.export_form_fields()`                  | `bool`            | keyword only                                                                                              |
| `password`                                           | `.password()`                            | `str`             | for password-protected documents                                                                          |
| `updateIndexes`                                      | `.update_indexes()`                      | `bool`            | keyword only                                                                                              |
| `allowDuplicateFieldNames`                           | `.allow_duplicate_form_fields()`         | `bool`            | keyword only                                                                                              |
| `exportBookmarksToPdfDestination`                    | `.export_bookmarks_to_pdf_destination()` | `bool`            | keyword only                                                                                              |
| `exportNotes`                                        | `.export_notes()`                        | `bool`            | keyword only                                                                                              |
| `exportNotesPages`                                   | `.export_notes_pages()`                  | `bool`            | keyword only; presentations only                                                                          |
| `exportOnlyNotesPages`                               | `.export_only_notes_pages()`             | `bool`            | keyword only; presentations only                                                                          |
| `exportNotesInMargin`                                | `.export_notes_in_margin()`              | `bool`            | keyword only                                                                                              |
| `convertOooTargetToPdfTarget`                        | `.convert_ooo_target_to_pdf_target()`    | `bool`            | keyword only                                                                                              |
| `exportLinksRelativeFsys`                            | `.export_links_relative_fsys()`          | `bool`            | keyword only                                                                                              |
| `exportHiddenSlides`                                 | `.export_hidden_slides()`                | `bool`            | keyword only; presentations only                                                                          |
| `skipEmptyPages`                                     | `.skip_empty_pages()`                    | `bool`            | keyword only                                                                                              |
| `addOriginalDocumentAsStream`                        | `.add_original_document_as_stream()`     | `bool`            | keyword only                                                                                              |
| `exportPlaceholders`                                 | `.export_placeholders()`                 | `bool`            | keyword only                                                                                              |
| `archives`                                           | `.archives()`                            | `list[Path]`      | ZIP files Gotenberg unpacks, each entry counting as an uploaded document                                  |

`.epub` files are no longer converted: `.convert()`, `.convert_files()` and `.convert_in_memory_file()` raise `ValueError` for them. `firstPageOnLeft` is gone too, LibreOffice ignored it.

#### Compress

[Gotenberg Documentation](https://gotenberg.dev/docs/libreoffice/convert)

| Gotenberg Option                 | Route Configuration                               | Python Type                        | Notes                           |
| -------------------------------- | ------------------------------------------------- | ---------------------------------- | ------------------------------- |
| `nativeLosslessImageCompression` | `.native_lossless_image_compression(*, lossless)` | `bool`                             | keyword only                    |
| `nativeQuality`                  | `.native_quality()`                               | `int` (1-100)                      | out-of-range values are clamped |
| `nativeReduceImageResolution`    | `.native_reduce_image_resolution(*, reduce)`      | `bool`                             | keyword only                    |
| `nativeMaxImageResolution`       | `.native_max_image_resolution()`                  | `Literal[75, 150, 300, 600, 1200]` | DPI                             |

#### Merge, Split, Metadata, Flatten, Encrypt, Embed and the rest

These are stages in Gotenberg 9, not form fields. Several documents answer a ZIP of one PDF each, unless an `add_stage(Merge())` joins them. See `gotenberg_client.stages` for `Merge`, `Split`, `SetMetadata`, `FlattenForm`, `Encrypt`, `Attach`, `StampText` and the others.

```python
from gotenberg_client.stages import Merge

route = client.libre_office.to_pdf()
route.convert_files([Path("1-report.docx"), Path("2-annex.docx")]).add_stage(Merge()).run()
```

#### PDF/A & PDF/UA

[Gotenberg Documentation](https://gotenberg.dev/docs/libreoffice/convert#make-it-archival)

| Gotenberg Option | Route Configuration | Python Type   | Notes                                                                                    |
| ---------------- | ------------------- | ------------- | ---------------------------------------------------------------------------------------- |
| `nativePdfa`     | `.native_pdfa()`    | `PdfAFormat`  | `A1b`, `A2b`, `A3b` or `A4`; other members raise `ValueError`, use the `Remediate` stage |
| `nativePdfua`    | `.native_pdfua()`   | `PdfUaFormat` | `UA1` only; `UA2` raises `ValueError`, use the `Remediate` stage                         |

With both, the document needs a title: add a `SetMetadata` stage. `PdfAFormat.A4` with `native_pdfua` answers 400, pair the profiles in a `Remediate` stage instead.

#### Native Watermark

[Gotenberg Documentation](https://gotenberg.dev/docs/libreoffice/convert#native-fields-or-stages)

Apply a watermark using LibreOffice's own watermarking engine. The `StampText` stage does the same on any route.

| Gotenberg Option           | Route Configuration              | Python Type | Notes                                                                     |
| -------------------------- | -------------------------------- | ----------- | ------------------------------------------------------------------------- |
| `nativeWatermarkText`      | `.native_watermark_text()`       | `str`       | center watermark text                                                     |
| `nativeWatermarkColor`     | `.native_watermark_color()`      | `str`       | `#rrggbb`, e.g. `"#808080"`; anything else raises `ValueError`            |
| `nativeWatermarkFontSize`  | `.native_watermark_font_size()`  | `int`       | font size in points                                                       |
| `nativeWatermarkRotation`  | `.native_watermark_rotation()`   | `float`     | degrees, counter-clockwise                                                |
| `nativeWatermarkFont`      | `.native_watermark_font()`       | `str`       | font name                                                                 |
| `nativeTiledWatermarkText` | `.native_tiled_watermark_text()` | `str`       | tiled text repeated across the page; the other watermark fields ignore it |

#### PDF Viewer Preferences

[Gotenberg Documentation](https://gotenberg.dev/docs/libreoffice/convert)

Set PDF viewer preferences that are embedded into the output PDF by LibreOffice.

| Gotenberg Option            | Route Configuration                      | Python Type           | Notes                                                       |
| --------------------------- | ---------------------------------------- | --------------------- | ----------------------------------------------------------- |
| `initialView`               | `.initial_view()`                        | `InitialView`         | `DEFAULT`, `OUTLINE`, `THUMBNAILS`                          |
| `initialPage`               | `.initial_page()`                        | `int`                 | page to display initially                                   |
| `magnification`             | `.magnification()`                       | `MagnificationOption` | `DEFAULT`, `FIT_WINDOW`, `FIT_WIDTH`, `FIT_VISIBLE`, `ZOOM` |
| `zoom`                      | `.zoom()`                                | `int`                 | zoom percentage, with `MagnificationOption.ZOOM`            |
| `pageLayout`                | `.page_layout()`                         | `PageLayout`          | `DEFAULT`, `SINGLE_PAGE`, `ONE_COLUMN`, `TWO_COLUMN_RIGHT`  |
| `resizeWindowToInitialPage` | `.resize_window_to_initial_page(*, ...)` | `bool`                | keyword only                                                |
| `centerWindow`              | `.center_window(*, ...)`                 | `bool`                | keyword only                                                |
| `openInFullScreenMode`      | `.open_in_full_screen_mode(*, ...)`      | `bool`                | keyword only                                                |
| `displayPDFDocumentTitle`   | `.display_pdf_document_title(*, ...)`    | `bool`                | keyword only                                                |
| `hideViewerMenubar`         | `.hide_viewer_menubar(*, ...)`           | `bool`                | keyword only                                                |
| `hideViewerToolbar`         | `.hide_viewer_toolbar(*, ...)`           | `bool`                | keyword only                                                |
| `hideViewerWindowControls`  | `.hide_viewer_window_controls(*, ...)`   | `bool`                | keyword only                                                |
| `useTransitionEffects`      | `.use_transition_effects(*, ...)`        | `bool`                | keyword only                                                |
| `openBookmarkLevels`        | `.open_bookmark_levels()`                | `int`                 | `-1` to open all levels                                     |

`InitialView`, `MagnificationOption`, and `PageLayout` are string enums importable from `gotenberg_client.options`.

#### Download From

The LibreOffice route also takes `.download_from()` for URL-based input. See [Download From](#download-from).

## PDF Pipe

[Gotenberg Documentation](https://gotenberg.dev/docs/pdf/pipe)

Runs [stages](#stages) on PDFs you already have, such as merge, split, stamp, encrypt, remediate or render. Gotenberg requires at least one stage, so `run()` raises `ValueError` before sending anything when none was added.

| Gotenberg Option | Route Configuration             | Python Type                 | Notes                                                                       |
| ---------------- | ------------------------------- | --------------------------- | --------------------------------------------------------------------------- |
|                  | `.add_file()`                   | `Path`, `bytes`, `BinaryIO` | `name=` is required for `bytes` and `BinaryIO`, and overrides a path's name |
|                  | `.add_files()`                  | `Iterable[Path]`            | Each uploads under its own file name                                        |
| `stages`         | `.add_stage()`, `.add_stages()` | `Stage`, `Iterable[Stage]`  | Required, see [Stages](#stages)                                             |
| `archives`       | `.archives()`                   | `list[Path]`                | See [Archives and Download From](#archives-and-download-from)               |
| `downloadFrom`   | `.download_from()`              | `list[DownloadFromUrl]`     | See [Download From](#download-from)                                         |

The client uploads every input under exactly the name you give it and never reorders or renames them. Gotenberg orders the inputs, and so the order a `Merge` stage joins them in, by the alphanumeric upload name. Pass `name=` (for example `1-report.pdf` and `2-annex.pdf`) to control the order, it is the only way to. Two inputs with the same name raise `ValueError` when the second is added, and so does a name that begins with `stage-`, a number and a dash, which is reserved for the files stages upload.

The response is a single file or a ZIP, depending on the stages, so call `.single()` or `.files()` to match. A `Merge` gives one PDF, a `Split` into several parts or a `Render` after other stages gives a ZIP.

```python
from pathlib import Path

from gotenberg_client import GotenbergClient
from gotenberg_client.stages import Merge

with GotenbergClient("http://localhost:3000") as client:
    response = (
        client.pdf.pipe()
        .add_file(Path("report.pdf"), name="1-report.pdf")
        .add_file(Path("annex.pdf"), name="2-annex.pdf")
        .add_stage(Merge())
        .run()
    )
    Path("merged.pdf").write_bytes(response.single())
```

## PDF Reads

[Gotenberg Documentation](https://gotenberg.dev/docs/pdf)

Six routes on `client.pdf` answer JSON about PDFs you already have, and not a PDF. Add the PDFs with `.add_file()` or `.add_files()`, which follow the same rules as the [PDF Pipe](#pdf-pipe) route. They take no stages, so there is no `add_stage()`. `run()` and `run_with_retry()` return a `dict` keyed by each PDF's upload name, so the name you give a PDF is the key you read its value under.

| Route                      | Gotenberg Route          | Value for each PDF                                                                                                                        |
| -------------------------- | ------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------- |
| `client.pdf.info()`        | `/forms/pdf/info`        | `PdfInfo`: `pages`, `version`, `encrypted`, `tagged`, `linearized`, `formFields`                                                          |
| `client.pdf.validate()`    | `/forms/pdf/validate`    | `PdfValidation`: `profile`, `compliant`, `violations`, a list of `PdfViolation`                                                           |
| `client.pdf.metadata()`    | `/forms/pdf/metadata`    | `PdfMetadata`: `title`, `author`, `subject`, `keywords`, `creator`, `producer`, `creationDate`, `modDate`, each only when the PDF sets it |
| `client.pdf.bookmarks()`   | `/forms/pdf/bookmarks`   | `list[PdfBookmark]`: `title`, `pageNumber`, and `children` when it has any                                                                |
| `client.pdf.attachments()` | `/forms/pdf/attachments` | `list[PdfAttachment]`: `name`, `mimeType`, and `relationship` for an associated file                                                      |
| `client.pdf.form()`        | `/forms/pdf/form`        | `list[PdfFormField]`: `name`, `type`, `value`, `pages`, and `options` and `multiSelect` when they apply                                   |

The typed dicts are importable from `gotenberg_client.responses`. A PDF without bookmarks, attachments or form fields has an empty list. Every route also takes `.password()` for an encrypted PDF. `validate()` requires `.profile()`, a single `PdfAFormat`, `PdfUaFormat` or `"Factur-X"`, or a PDF/A profile paired with a PDF/UA one in a list, and `run()` raises `ValueError` without it. `form()` also takes `.pages()` to list only the fields on some pages. A body that is not the expected JSON object raises `InvalidResponseError`.

```python
from pathlib import Path

from gotenberg_client import GotenbergClient
from gotenberg_client.options import PdfAFormat

with GotenbergClient("http://localhost:3000") as client:
    info = client.pdf.info().add_file(Path("report.pdf")).run()
    print(info["report.pdf"]["pages"])

    result = client.pdf.validate().profile(PdfAFormat.A2b).add_file(Path("report.pdf")).run()
    print(result["report.pdf"]["compliant"])
```

## Convert into PDF/A & PDF/UA

[Gotenberg Documentation](https://gotenberg.dev/docs/routes#convert-into-pdfa--pdfua-route)

Route Access: `client.pdf_convert.to_pdfa()`

Required Properties:

- At least one file via `.convert(Path("file.pdf"))` or `.convert_files([...])`
- At least one of `pdf_format()`, `enable_universal_access()`, or `disable_universal_access()` must be set

| Gotenberg Option | Route Configuration                                                             | Python Type  | Notes |
| ---------------- | ------------------------------------------------------------------------------- | ------------ | ----- |
| `pdfa`           | `.pdf_format()`                                                                 | `PdfAFormat` |       |
| `pdfua`          | <ul><li>`.enable_universal_access()`<li>`.disable_universal_access()`</li></ul> | N/A          |       |

```python
from gotenberg_client import GotenbergClient
from gotenberg_client.options import PdfAFormat
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.pdf_convert.to_pdfa()
    response = route.convert(Path("my.pdf")).pdf_format(PdfAFormat.A2b).run()
    response.to_file(Path("my-pdfa.pdf"))
```

## Read PDF Metadata

[Gotenberg Documentation](https://gotenberg.dev/docs/routes#read-pdf-metadata-route)

Route Access: `client.metadata.read()`

Required Properties:

- At least one file via `.read(Path("file.pdf"))` or `.read_files([...])`

!!! note

    Unlike other routes, `.run()` returns `dict[str, dict[str, str]]` — one entry per input file mapping to that file's metadata fields — rather than a file response.

```python
from gotenberg_client import GotenbergClient
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.metadata.read()
    metadata = route.read(Path("my.pdf")).run()
    # metadata == {"my.pdf": {"Title": "...", "Author": "...", ...}}
```

## Write PDF Metadata

[Gotenberg Documentation](https://gotenberg.dev/docs/routes#write-pdf-metadata-route)

Route Access: `client.metadata.write()`

Required Properties:

- At least one file via `.write(Path("file.pdf"))` or `.write_files([...])`
- At least one metadata field set via `.metadata()`

See [PDF Metadata Support](#pdf-metadata-support) for all available metadata fields.

```python
from gotenberg_client import GotenbergClient
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.metadata.write()
    response = route.write(Path("my.pdf")).metadata(title="New Title", author="New Author").run()
    response.to_file(Path("my-updated.pdf"))
```

## Merge PDFs

[Gotenberg Documentation](https://gotenberg.dev/docs/routes#merge-pdfs-route)

Route Access: `client.merge.merge()`

Required Properties:

- At least one call to `.merge([Path("a.pdf"), Path("b.pdf")])` — list order determines merge order

Optional Properties:

| Gotenberg Option     | Route Configuration                                                             | Python Type             | Notes                                                                          |
| -------------------- | ------------------------------------------------------------------------------- | ----------------------- | ------------------------------------------------------------------------------ |
| `pdfa`               | `.pdf_format()`                                                                 | `PdfAFormat`            |                                                                                |
| `pdfua`              | <ul><li>`.enable_universal_access()`<li>`.disable_universal_access()`</li></ul> | N/A                     |                                                                                |
| `flatten`            | `.flatten()`                                                                    | `bool`                  | keyword only                                                                   |
| `optimizeImages`     | `.optimize_images(*, quality)`                                                  | N/A                     | Requires Gotenberg 8.36+, see [Optimize Images](#optimize-images)              |
| `metadata`           | `.metadata()`                                                                   | N/A                     | See [PDF Metadata Support](#pdf-metadata-support)                              |
| `autoIndexBookmarks` | `.auto_index_bookmarks(*, enable)`                                              | `bool`                  | keyword only; re-index bookmark page numbers                                   |
| `bookmarks`          | `.merge_bookmarks(bookmark_list)`                                               | `list[dict[str, Any]]`  | custom bookmarks; each entry: `{"title": str, "page": int, "children": [...]}` |
| watermark            | See [Watermark](#watermark)                                                     | `WatermarkStampSource`  |                                                                                |
| stamp                | See [Stamp](#stamp)                                                             | `WatermarkStampSource`  |                                                                                |
| rotate               | `.rotate()`                                                                     | `RotateAngle`           |                                                                                |
| encrypt              | `.user_password()` / `.owner_password()`                                        | `str`                   |                                                                                |
| embeds               | `.embed()` / `.embed_files()`                                                   | `Path` / `list[Path]`   |                                                                                |
| downloadFrom         | `.download_from()`                                                              | `list[DownloadFromUrl]` |                                                                                |

```python
from gotenberg_client import GotenbergClient
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.merge.merge()
    response = route.merge([Path("a.pdf"), Path("b.pdf"), Path("c.pdf")]).run()
    response.to_file(Path("merged.pdf"))
```

!!! note

    Prefixes will be added to the file to ensure they are merged in the order provided to `merge()`, even with multiple calls

## Split PDFs

[Gotenberg Documentation](https://gotenberg.dev/docs/routes#split-pdfs-route)

Route Access: `client.split.split()`

Required Properties:

- At least one file via `.split(Path("file.pdf"))` or `.split_files([...])`
- `.split_mode()` and `.split_span()` must be configured

Optional Properties:

| Gotenberg Option | Route Configuration                                                             | Python Type                     | Notes                                                             |
| ---------------- | ------------------------------------------------------------------------------- | ------------------------------- | ----------------------------------------------------------------- |
| `splitMode`      | `.split_mode()`                                                                 | `Literal["pages", "intervals"]` |                                                                   |
| `splitSpan`      | `.split_span()`                                                                 | `str`                           | e.g. `"1-3"`                                                      |
| `splitUnify`     | `.split_unify()`                                                                | `bool`                          | keyword only                                                      |
| `pdfa`           | `.pdf_format()`                                                                 | `PdfAFormat`                    |                                                                   |
| `pdfua`          | <ul><li>`.enable_universal_access()`<li>`.disable_universal_access()`</li></ul> | N/A                             |                                                                   |
| `flatten`        | `.flatten()`                                                                    | `bool`                          | keyword only                                                      |
| `optimizeImages` | `.optimize_images(*, quality)`                                                  | N/A                             | Requires Gotenberg 8.36+, see [Optimize Images](#optimize-images) |
| `metadata`       | `.metadata()`                                                                   | N/A                             | See [PDF Metadata Support](#pdf-metadata-support)                 |
| watermark        | See [Watermark](#watermark)                                                     | `WatermarkStampSource`          |                                                                   |
| stamp            | See [Stamp](#stamp)                                                             | `WatermarkStampSource`          |                                                                   |
| rotate           | `.rotate()`                                                                     | `RotateAngle`                   |                                                                   |
| encrypt          | `.user_password()` / `.owner_password()`                                        | `str`                           |                                                                   |
| embeds           | `.embed()` / `.embed_files()`                                                   | `Path` / `list[Path]`           |                                                                   |
| downloadFrom     | `.download_from()`                                                              | `list[DownloadFromUrl]`         |                                                                   |

```python
from gotenberg_client import GotenbergClient
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.split.split()
    response = route.split(Path("large.pdf")).split_mode("pages").split_span("1-3").run()
    # Split produces a ZIP containing the resulting pages
    response.to_file(Path("split.zip"))
```

## Flatten PDFs

[Gotenberg Documentation](https://gotenberg.dev/docs/routes#flatten-pdfs-route)

Route Access: `client.flatten.flatten()`

Required Properties:

- At least one file via `.flatten(Path("file.pdf"))` or `.flatten_files([...])`

```python
from gotenberg_client import GotenbergClient
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.flatten.flatten()
    response = route.flatten(Path("my.pdf")).run()
    response.to_file(Path("flattened.pdf"))
```

## Optimize PDFs

[Gotenberg Documentation](https://gotenberg.dev/docs/routes#optimize-pdfs-route)

Requires Gotenberg 8.36 or later. Older versions return a 404 for this route.

Route Access: `client.optimize.optimize()`

Required Properties:

- At least one file via `.optimize(Path("file.pdf"))` or `.optimize_files([...])`

Optional Properties:

| Gotenberg Option | Route Configuration | Python Type | Notes                                         |
| ---------------- | ------------------- | ----------- | --------------------------------------------- |
| `imageQuality`   | `.image_quality()`  | `int`       | 1 to 100, Gotenberg uses 80 when not provided |

```python
from gotenberg_client import GotenbergClient
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.optimize.optimize()
    response = route.optimize(Path("my.pdf")).image_quality(60).run()
    response.to_file(Path("optimized.pdf"))
```

## Watermark PDFs

[Gotenberg Documentation](https://gotenberg.dev/docs/manipulate-pdfs/watermark-pdfs)

Route Access: `client.watermark.watermark()`

Apply a watermark behind the content of each page of existing PDFs.

Required Properties:

- At least one file via `.add_file(Path("file.pdf"))` or `.add_files([...])`
- `.watermark_source()` with a `WatermarkStampSource` value

```python
from gotenberg_client import GotenbergClient
from gotenberg_client.options import WatermarkStampSource
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.watermark.watermark()
    response = (
        route.add_file(Path("my.pdf")).watermark_source(WatermarkStampSource.Text).watermark_expression("DRAFT").run()
    )
    response.to_file(Path("watermarked.pdf"))
```

See [Watermark](#watermark) in Global Options for all available watermark configuration options. This route also supports [Stamp](#stamp), [Rotate](#rotate), [Encrypt](#encrypt), [Embeds](#embeds), [PDF/A & PDF/UA](#pdfa--pdfua-1), [PDF Metadata Support](#pdf-metadata-support), and [Download From](#download-from).

## Stamp PDFs

[Gotenberg Documentation](https://gotenberg.dev/docs/manipulate-pdfs/stamp-pdfs)

Route Access: `client.stamp.stamp()`

Apply a stamp on top of the content of each page of existing PDFs.

Required Properties:

- At least one file via `.add_file(Path("file.pdf"))` or `.add_files([...])`
- `.stamp_source()` with a `WatermarkStampSource` value

```python
from gotenberg_client import GotenbergClient
from gotenberg_client.options import WatermarkStampSource
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.stamp.stamp()
    response = (
        route.add_file(Path("my.pdf")).stamp_source(WatermarkStampSource.Text).stamp_expression("CONFIDENTIAL").run()
    )
    response.to_file(Path("stamped.pdf"))
```

See [Stamp](#stamp) in Global Options for all available stamp configuration options. This route also supports [Watermark](#watermark), [Rotate](#rotate), [Encrypt](#encrypt), [Embeds](#embeds), [PDF/A & PDF/UA](#pdfa--pdfua-1), [PDF Metadata Support](#pdf-metadata-support), and [Download From](#download-from).

## Rotate PDFs

[Gotenberg Documentation](https://gotenberg.dev/docs/manipulate-pdfs/rotate-pdfs)

Route Access: `client.rotate.rotate()`

Rotate pages of existing PDFs.

Required Properties:

- At least one file via `.add_file(Path("file.pdf"))` or `.add_files([...])`
- `.rotate()` with a `RotateAngle` value

```python
from gotenberg_client import GotenbergClient
from gotenberg_client.options import RotateAngle
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.rotate.rotate()
    response = route.add_file(Path("my.pdf")).rotate(RotateAngle.Clockwise90).run()
    response.to_file(Path("rotated.pdf"))
```

An optional `pages` string argument limits rotation to specific pages (e.g. `"1-3"`). This route also supports [Encrypt](#encrypt), [Embeds](#embeds), [PDF/A & PDF/UA](#pdfa--pdfua-1), [PDF Metadata Support](#pdf-metadata-support), and [Download From](#download-from).

## Encrypt PDFs

[Gotenberg Documentation](https://gotenberg.dev/docs/manipulate-pdfs/encrypt-pdfs)

Route Access: `client.encrypt.encrypt()`

Password-protect existing PDFs.

Required Properties:

- At least one file via `.add_file(Path("file.pdf"))` or `.add_files([...])`
- `.user_password()` — the password required to open the PDF (required by Gotenberg)

```python
from gotenberg_client import GotenbergClient
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.encrypt.encrypt()
    response = (
        route.add_file(Path("my.pdf"))
        .user_password("open-secret")
        .owner_password("edit-secret")  # optional
        .run()
    )
    response.to_file(Path("encrypted.pdf"))
```

!!! note

    `userPassword` is required by the API. Providing only `ownerPassword` without `userPassword` will return a 400 error.

## Embed Attachments

[Gotenberg Documentation](https://gotenberg.dev/docs/manipulate-pdfs/attachments)

Route Access: `client.embed.embed()`

Embed external files as attachments inside existing PDFs (e.g. for ZUGFeRD/Factur-X XML invoices).

Required Properties:

- At least one PDF via `.add_pdf(Path("file.pdf"))` or `.add_pdfs([...])`
- At least one file to embed via `.embed(Path("attachment.xml"))` or `.embed_files([...])`

```python
from gotenberg_client import GotenbergClient
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.embed.embed()
    response = route.add_pdf(Path("invoice.pdf")).embed(Path("factur-x.xml")).run()
    response.to_file(Path("invoice-with-attachment.pdf"))
```

This route also supports [Download From](#download-from).

## Read PDF Bookmarks

[Gotenberg Documentation](https://gotenberg.dev/docs/manipulate-pdfs/read-bookmarks)

Route Access: `client.bookmarks.read()`

Extract the bookmark outline from existing PDFs.

Required Properties:

- At least one file via `.read(Path("file.pdf"))` or `.read_files([...])`

!!! note

    Unlike other routes, `.run()` returns `dict[str, list[BookmarkEntry]]` — one entry per input file mapping to that file's bookmark list — rather than a file response.

```python
from gotenberg_client import GotenbergClient, BookmarkEntry
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.bookmarks.read()
    bookmarks = route.read(Path("my.pdf")).run()
    # bookmarks == {"my.pdf": [{"title": "Chapter 1", "page": 1, "children": []}]}
```

## Write PDF Bookmarks

[Gotenberg Documentation](https://gotenberg.dev/docs/manipulate-pdfs/write-bookmarks)

Route Access: `client.bookmarks.write()`

Write a bookmark outline into existing PDFs.

Required Properties:

- At least one file via `.add_file(Path("file.pdf"))` or `.add_files([...])`
- A bookmark list via `.bookmarks(bookmark_list)`

```python
from gotenberg_client import GotenbergClient, BookmarkEntry
from pathlib import Path

bookmarks: list[BookmarkEntry] = [
    {"title": "Chapter 1", "page": 1, "children": []},
    {
        "title": "Chapter 2",
        "page": 5,
        "children": [
            {"title": "Section 2.1", "page": 6, "children": []},
        ],
    },
]

with GotenbergClient("http://localhost:3000") as client:
    route = client.bookmarks.write()
    response = route.add_file(Path("my.pdf")).bookmarks(bookmarks).run()
    response.to_file(Path("my-with-bookmarks.pdf"))
```

`BookmarkEntry` is a typed dict with fields:

| Field      | Type                  | Notes                     |
| ---------- | --------------------- | ------------------------- |
| `title`    | `str`                 | Display name of the entry |
| `page`     | `int`                 | 1-based destination page  |
| `children` | `list[BookmarkEntry]` | Nested child bookmarks    |

## Health Check

[Gotenberg Documentation](https://gotenberg.dev/docs/routes#health-check-route)

Route Access: `client.health.health()`

Returns a `HealthStatus` object with:

- `overall`: overall service status (`StatusOptions.Up` or `StatusOptions.Down`)
- `chromium`: `ModuleStatus` for the Chromium module (or `None` if not present)
- `uno`: `ModuleStatus` for the LibreOffice/UNO module (or `None` if not present)

## Metrics

!!! warning

    This route is not implemented

## Version

[Gotenberg Documentation](https://gotenberg.dev/docs/routes#version-route)

Route Access: `client.version.get()`

Returns the Gotenberg server version as a string (e.g. `"8.29.1"`).

```python
from gotenberg_client import GotenbergClient

with GotenbergClient("http://localhost:3000") as client:
    version = client.version.get()
    print(version)  # e.g. "8.29.1"
```

## Debug

!!! warning

    This route is not implemented

## Global Options

### Request Tracing

[Gotenberg Documentation](https://gotenberg.dev/docs/routes#request-tracing)

Set a trace ID on any route to correlate Gotenberg server logs with your requests:

```python
route = client.chromium.html_to_pdf()
response = route.index(Path("index.html")).trace_id("my-request-123").run()
```

### Output Filename

[Gotenberg Documentation](https://gotenberg.dev/docs/routes#output-filename)

Control the filename Gotenberg sets in the `Content-Disposition` response header:

```python
route = client.chromium.html_to_pdf()
response = route.index(Path("index.html")).output_filename("report.pdf").run()
```

### Download From

[Gotenberg Documentation](https://gotenberg.dev/docs/webhook-download)

Instruct Gotenberg to fetch input files from URLs instead of requiring direct uploads.
Available on Chromium, LibreOffice, Merge, Split, Watermark, Stamp, Rotate, Encrypt, and Embed routes.

```python
from gotenberg_client import GotenbergClient
from gotenberg_client.options import DownloadFromUrl
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.chromium.url_to_pdf()
    response = route.download_from(
        [
            DownloadFromUrl(url="https://example.com/my.html"),
        ]
    ).run()
    response.to_file(Path("output.pdf"))
```

`DownloadFromUrl` fields:

| Field                | Type                     | Notes                        |
| -------------------- | ------------------------ | ---------------------------- |
| `url`                | `str`                    | Required                     |
| `extra_http_headers` | `dict[str, str] \| None` | Additional request headers   |
| `filename`           | `str \| None`            | Name for the downloaded file |

### Optimize Images

Re-encodes the images of the resulting PDF as JPEG to reduce the file size. Supported by the Merge and Split routes. Gotenberg 9 has no equivalent on the Chromium routes. The [Optimize PDFs](#optimize-pdfs) route does the same for existing PDFs.

!!! note

    Requires Gotenberg 8.36 or later. Older versions ignore these fields.

| Gotenberg Option | Route Configuration                 | Python Type   | Notes                                                                           |
| ---------------- | ----------------------------------- | ------------- | ------------------------------------------------------------------------------- |
| `optimizeImages` | `.optimize_images(*, quality=None)` | `int \| None` | `quality` is 1 to 100 and sets `imageQuality`, Gotenberg uses 80 when not given |

Only lossless images of at least 30 KiB are re-encoded. Text, vectors, JPEG images, images with transparency and CMYK images are left alone.

```python
route = client.chromium.html_to_pdf()
route.index(Path("index.html")).optimize_images(quality=60).run()
```

### Watermark

[Gotenberg Documentation](https://gotenberg.dev/docs/manipulate-pdfs/watermark-pdfs)

Apply a watermark behind the content of each page. Available on
Merge, Split, Watermark, and Stamp routes. See also the standalone [Watermark PDFs](#watermark-pdfs) route.

| Route Method              | Python Type             | Notes                                                                |
| ------------------------- | ----------------------- | -------------------------------------------------------------------- |
| `.watermark_source()`     | `WatermarkStampSource`  | `Text`, `Image`, or `Pdf`                                            |
| `.watermark_expression()` | `str`                   | Text string or expression (when source is `Text`)                    |
| `.watermark_pages()`      | `str`                   | Page range (e.g. `"1-3"`)                                            |
| `.watermark_options()`    | `WatermarkStampOptions` | Font, size, color, rotation, opacity, scale                          |
| `.watermark_file()`       | `Path`                  | Image or PDF file to use as watermark (when source is `Image`/`Pdf`) |

### Stamp

[Gotenberg Documentation](https://gotenberg.dev/docs/manipulate-pdfs/stamp-pdfs)

Apply a stamp on top of the content of each page. Available on
Merge, Split, Watermark, and Stamp routes. Uses the same option types as Watermark. See also the standalone [Stamp PDFs](#stamp-pdfs) route.

| Route Method          | Python Type             | Notes                                             |
| --------------------- | ----------------------- | ------------------------------------------------- |
| `.stamp_source()`     | `WatermarkStampSource`  | `Text`, `Image`, or `Pdf`                         |
| `.stamp_expression()` | `str`                   | Text string or expression (when source is `Text`) |
| `.stamp_pages()`      | `str`                   | Page range (e.g. `"1-3"`)                         |
| `.stamp_options()`    | `WatermarkStampOptions` | Font, size, color, rotation, opacity, scale       |
| `.stamp_file()`       | `Path`                  | Image or PDF file to use as stamp                 |

### Rotate

[Gotenberg Documentation](https://gotenberg.dev/docs/manipulate-pdfs/rotate-pdfs)

Rotate PDF pages. Available on Merge, Split, Watermark, Stamp, and Rotate routes. See also the standalone [Rotate PDFs](#rotate-pdfs) route.

| Route Method | Python Type   | Notes                                         |
| ------------ | ------------- | --------------------------------------------- |
| `.rotate()`  | `RotateAngle` | `Clockwise90`, `Clockwise180`, `Clockwise270` |

An optional `pages` string argument limits rotation to specific pages (e.g. `"1-3"`).

### Encrypt

[Gotenberg Documentation](https://gotenberg.dev/docs/manipulate-pdfs/encrypt-pdfs)

Password-protect the output PDF. Available on Merge, Split, Watermark, Stamp, and Rotate routes. See also the standalone [Encrypt PDFs](#encrypt-pdfs) route.

| Route Method        | Python Type | Notes                        |
| ------------------- | ----------- | ---------------------------- |
| `.user_password()`  | `str`       | User (open) password         |
| `.owner_password()` | `str`       | Owner (permissions) password |

### Embeds

[Gotenberg Documentation](https://gotenberg.dev/docs/manipulate-pdfs/attachments)

Attach external files as embedded attachments inside the PDF container. Available on
Merge, Split, Watermark, and Stamp routes. See also the standalone [Embed Attachments](#embed-attachments) route.

| Route Method     | Python Type  | Notes                                   |
| ---------------- | ------------ | --------------------------------------- |
| `.embed()`       | `Path`       | Attach a single file                    |
| `.embed_files()` | `list[Path]` | Convenience method to attach many files |
