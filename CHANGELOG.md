# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `PaperSize.A0`, `PaperSize.A1` and `PaperSize.A2`, which need Gotenberg 9.5.0 or newer
- `PdfInfo.signed`, whether the PDF carries a digital signature, reported by Gotenberg 9.5.0 and newer

### Changed

- Tests run against Gotenberg 9.14.0 instead of 9.0.0
- The `Select` docs describe open ranges and `!` exclusions in page selections (Gotenberg 9.2.0 and newer), and `DownloadFromUrl.filename` no longer says Gotenberg ignores it (it works from 9.2.0)

## [2.0.0] - 2026-11-29

Version 2 targets Gotenberg 9 only. Gotenberg 8 users stay on 1.x, 1.2.0 is the last v1 release. See the [migration guide](https://stumpylog.github.io/gotenberg-client/latest/migrating-to-v2/) for a table of every v1 method and its v2 replacement.

### Added

- Gotenberg 9 stages: the `gotenberg_client.stages` module has 26 typed stages (`Merge`, `Split`, `Select`, `Delete`, `Insert`, `Rotate`, `StampText`, `StampImage`, `StampPdf`, `SetMetadata`, `SetBookmarks`, `SetForm`, `FlattenForm`, `FlattenTransparency`, `ConvertColors`, `Redact`, `Autotag`, `Attach`, `Detach`, `Optimize`, `Encrypt`, `Decrypt`, `Remediate`, `Sign`, `Timestamp` and `Render`), added to a route with `add_stage()` and `add_stages()` in the order Gotenberg runs them. Any object with a `to_stage(files)` method is a stage, so you can write your own
- `client.pdf.pipe()` runs stages on PDFs you already have. Inputs upload under exactly the names you give with `add_file(source, name=...)`, which sets the order Gotenberg uses for a merge
- `add_file()` on the pipe and read routes raises `ValueError` for a name that is blank, contains `/` or `\`, or is `.` or `..`, because Gotenberg keeps only the base name of an upload and two such inputs would silently replace each other. `StageFiles.add()` rejects a `name` with `/` or `\` the same way
- Six PDF read routes on `client.pdf`: `info()`, `validate()`, `metadata()`, `bookmarks()`, `attachments()` and `form()`. Each returns a typed dict keyed by the upload name of each PDF
- A single `GotenbergResponse` type for every conversion and pipe route, with `single()`, `files()`, `is_zip`, `filename`, `to_file()`, `extract_to()` and the `remediation_residual` and `remediation_rolled_back` properties
- `WrongResponseKindError`, raised when a response is read as the wrong kind, and `InvalidResponseError`, raised when a read route gets a body that is not the expected JSON, and by `files()` when a ZIP body is unreadable or holds two members with the same name
- New Gotenberg 9 options: `paper_size()` with a `PaperSize` enum on Chromium and LibreOffice, `archives()` for ZIP uploads, `wait_for_window_status()`, `selector()`, `device_scale_factor()` and `fail_on_console_message_types()` on Chromium, and `native_pdfa()`, `native_pdfua()`, `native_tagged_pdf()` and `size()` on LibreOffice
- `PdfUaFormat`, `StampFont`, `RenderFormat` and `FacturXLevel` enums in `gotenberg_client.options`
- `DownloadFromUrl.filename`. The pinned Gotenberg 9.0.0 image ignores it
- `SyncGotenbergClient.set_webhook_events_url()` and the async equivalent, for the Gotenberg 9 events URL
- Python 3.15 support

### Changed

- Breaking: Gotenberg 9 is required. Chromium and LibreOffice options use the Gotenberg 9 names: `page_ranges()` is `native_pages()`, `generate_document_outline()` is `native_bookmarks()`, `generate_tagged_pdf()` is `native_tagged_pdf()`, `skip_network_almost_idle()` is `skip_network_almost_idle_event()`, `single_page_sheets()` is `single_page()`, and the LibreOffice image and watermark options gained the `native_` names, such as `native_quality()` and `native_watermark_font_size()`
- Breaking: each Chromium option is one method named after its Gotenberg 9 form field, and a boolean field takes a keyword argument instead of a pair of methods: `render_wait()` is `wait_delay()`, `render_expression()` is `wait_for_expression()`, `media_type()` is `emulated_media_type()`, `headers()` is `extra_http_headers()`, `fail_on_status_codes()` is `fail_on_http_status_codes()`, `fail_on_resource_status_codes()` is `fail_on_resource_http_status_codes()`, `ignore_resource_status_domains()` is `ignore_resource_http_status_domains()`, `output_format()` is `format()`, `fail_on_console_exception()` is `fail_on_console_exceptions(fail=)`, `performance_mode()` is `skip_network_idle_event(skip=)`, `image_optimize()` is `optimize_for_speed(optimize=)`, and `prefer_css_page_size()` takes `prefer=`
- Breaking: the client is the only context manager. Routes are plain builders and `run()` closes the files it opened, including when the request fails
- Breaking: `emulated_media_features()` takes a mapping, such as `{"prefers-color-scheme": "dark"}`, instead of a list of dicts
- Breaking: `PdfAFormat` is a `StrEnum` with eleven members, and `InitialView`, `MagnificationOption` and `PageLayout` are `StrEnum`s instead of `IntEnum`s
- Breaking: `PdfMetadata` is the Gotenberg 9 typed dict, and `BookmarkEntry` moved to `gotenberg_client.stages`
- Breaking: the LibreOffice route raises `ValueError` for `.epub` files, `native_pdfa()` accepts only `A1b`, `A2b`, `A3b` and `A4`, and `native_pdfua()` only `UA1`. Use the `Remediate` stage for other levels
- Breaking: a webhook URL now requires an events URL. Setting one without the other raises `ValueError` before the request is sent, and the PDF read routes answer 400 to webhook headers
- A route that sends stages always sends `multipart/form-data`, even with no uploaded file
- `HttpStatusError` and `MaxRetriesExceededError` have a message: the status code and the body Gotenberg answered, such as `Gotenberg answered 400: Invalid form data: ...`, cut after 1000 characters. `MaxRetriesExceededError` also names the number of attempts in its message and its new `attempts` attribute
- `run_with_retry()` no longer swallows errors. An error raised while building the request, such as a missing input file or a failing `to_stage`, propagates at once without a request or a wait. A transport error of the HTTP backend, such as a refused connection, is retried like a 5xx answer, and the last one propagates unchanged once the attempts run out. A `max_retry_count` below 1 raises `ValueError`

### Removed

- Breaking: Python 3.10 support, which reached end of life. Python 3.11 is the minimum and `typing-extensions` is no longer a dependency

- Breaking: the PDF operation routes and the client properties for them (`merge`, `pdf_convert`, `metadata`, `split`, `flatten`, `optimize`, `watermark`, `stamp`, `rotate`, `encrypt`, `embed` and `bookmarks`), and the matching route options on the Chromium and LibreOffice routes, which are stages now. See the migration guide for each replacement
- Breaking: `SingleFileResponse` and `ZipFileResponse`, replaced by `GotenbergResponse`
- Breaking: the options Gotenberg 9 dropped: `optimize_images()` and `image_quality()`, the merge bookmark options, watermark and stamp anchors, relative sizing, page numbers and font choice, arbitrary metadata tags, `DownloadFromUrl.field` and `DownloadFromUrl.embedded`, `first_page_on_left()` and the Chromium form reset options
- Breaking: the Chromium alias methods `background_graphics()`, `no_background_graphics()`, `hide_background()`, `show_background()`, `prefer_set_page_size()`, `fail_on_exceptions()`, `dont_fail_on_exceptions()`, `skip_network_idle()`, `use_network_idle()`, `clip_to_dimensions()`, `no_clip_to_dimensions()`, `image_optimize_for_speed()` and `image_optimize_for_quality()`. Use the single method for the field, such as `print_background(print_background=False)`
- Breaking: `add_error_webhook_url()` and `set_error_webhook_http_method()`, since errors arrive as `webhook.error` events
- Breaking: `PdfAFormat.to_form()`, which sent the Gotenberg 8 `pdfa` field. `native_pdfa()` and the `Remediate` stage send the value themselves
- Breaking: `WatermarkStampOptions`, `WatermarkStampSource`, `RotateAngle`, `TrappedStatus`, `InvalidKeywordError` and `InvalidPdfRevisionError`

## [1.2.0] - 2026-11-05

### Added

- Image optimization, which requires Gotenberg 8.36 or later: `.optimize_images(*, quality)` on the Chromium, LibreOffice, merge and split routes, and a new `client.optimize.optimize()` route for existing PDFs with `.image_quality()`
- Support each HTTP backend's native auth base classes through the typed public `auth` parameter, including custom HTTPX authentication that reads multipart request bodies in sync and async clients. Username/password tuples and `None` remain supported; `backend="auto"` recognizes native auth classes, and incompatible authentication raises a clear `TypeError`

### Fixed

- An in-memory file added with `convert_in_memory_file` was sent empty when `run_with_retry` retried a request with the `requests` or `niquests` backend

## [1.1.0] - 2026-10-28

### Added

- `httpx2` HTTP backend: select via `backend="httpx2"` or install with `pip install "gotenberg-client[httpx2]"`
- `magika` extra for MIME-type detection without libmagic: `pip install "gotenberg-client[magika]"`. `magic` is still preferred when both are installed

## [1.0.0] - 2026-08-06

### Breaking Changes

- `httpx` is no longer installed by default - install the backend you want explicitly:
    - `pip install "gotenberg-client[httpx]"` - recommended; HTTP/2 and async support
    - `pip install "gotenberg-client[niquests]"` - HTTP/2 and async support
    - `pip install "gotenberg-client[requests]"` - sync-only
- `httpx.BasicAuth` is no longer accepted for the `auth` parameter; use a `(username, password)` tuple instead

### Added

- Pluggable HTTP backend: choose between `httpx`, `niquests`, or `requests` via the `backend` parameter
    - `backend="auto"` (default) - uses httpx if installed, falls back to niquests
    - `backend="httpx"`, `backend="niquests"`, `backend="requests"` - pin a specific backend
- `HttpStatusError` - a backend-agnostic exception raised on non-2xx responses, replacing `httpx.HTTPStatusError`
- New PDF manipulation options available on Chromium, LibreOffice, Merge, and Split routes:
    - Watermark - apply a watermark behind page content
    - Stamp - apply a stamp on top of page content
    - Rotate - rotate pages by 90°, 180°, or 270°
    - Encrypt - password-protect the output PDF
    - Embed - attach external files inside the PDF container
    - Download-from - instruct Gotenberg to fetch inputs from URLs instead of uploading them
- Flatten option extended to Chromium conversion routes
- New Chromium options: wait for a CSS selector, override CSS media features, fail on resource HTTP status codes, skip network idle events, generate tagged (accessible) PDFs
- New Chromium convenience methods: set header/footer from an in-memory HTML string
- New LibreOffice options: export placeholder fields, native watermark/tiled watermark, PDF viewer preferences (initial view, zoom, page layout, window controls, etc.)
- New Merge PDF options: auto-index bookmarks from inputs, set custom bookmarks on the merged output
- New standalone PDF manipulation routes (operate on existing PDFs):
    - `client.watermark.watermark()` - watermark existing PDFs
    - `client.stamp.stamp()` - stamp existing PDFs
    - `client.rotate.rotate()` - rotate pages of existing PDFs
    - `client.encrypt.encrypt()` - password-protect existing PDFs
    - `client.embed.embed()` - embed file attachments into existing PDFs (e.g. ZUGFeRD/Factur-X XML)
    - `client.bookmarks.read()` - extract the bookmark outline from existing PDFs
    - `client.bookmarks.write()` - write a bookmark outline into existing PDFs
    - `client.version.get()` - retrieve the Gotenberg server version

### Changed

- HTTP errors now raise `HttpStatusError` instead of `httpx.HTTPStatusError`
    - **Migration**: replace `except httpx.HTTPStatusError` with `except HttpStatusError` (imported from `gotenberg_client`)
- File ordering is now preserved when multiple files are submitted in a single request
- CI testing now runs against Gotenberg 8.29.1

### Security

- GitHub Actions pinned to full commit SHAs to prevent supply-chain attacks via mutable tags

### Fixed

- Compatibility with Gotenberg 8.29's modified read metadata route (see [this discussion](https://github.com/gotenberg/gotenberg/discussions/1506))

## [0.14.0] - 2023-03-11

### Changed

- [BREAKING]: Drop support for Python 3.9
    - This modernizes typing annotations and allows adding `slots` to all dataclasses

### Fixed

- A bug in the retry logic which would have raised almost immediately
- Minor internal class names were spelled incorrectly
- PDF/A-1b was missing as a PDF output option

## [0.13.1] - 2025-12-04

### Fixed

- Allow for more than 10 Documents to be merged while keeping the sorting intact
- Loosen restrictions on hatchling for building

## [0.13.0] - 2025-11-18

### Changed

- Bumps astral-sh/setup-uv from 6.8.0 to 7.1.2
- Bumps actions/upload-artifact from 4.6.2 to 5.0.0
- Bumps actions/download-artifact from 5.0.0 to 6.0.0
- Bumps github/codeql-action from 3 to 4

### Fixed

- Replaces bad import from gotenberg_client.options to gotenberg_client.constants to align with the updated Gotenberg client API on usage docs
- Incorrect form field for Libreoffice maximum image resolution

## [0.12.0] - 2025-10-15

### Added

- Validates the changelog format is correct during CI linting job
- LibreOffice route can use in-memory buffer for conversions by @gunnar-rydberg ([#68](https://github.com/stumpylog/gotenberg-client/pull/68))

### Changed

- Bumps pypa/gh-action-pypi-publish from 1.12.4 to 1.13.0
- Bumps astral-sh/setup-uv from 6.6.0 to 6.8.0
- Bumps actions/setup-python from 5.6.0 to 6.0.0
- Bumps actions/cache from 4.2.4 to 4.3.0
- Bumps ncipollo/release-action from 1.18.0 to 1.20.0
- Transitions from pre-commit to prek

### Fixed

- Some note callouts were not properly formatted in the documentation

## [0.11.0] - 2025-08-28

### Added

- [zizmor](https://woodruffw.github.io/zizmor/) is now enabled to audit the workflows
- yamlfmt is now used to format all YAML files
- Fixes examples around route.index

### Changed

- Drops testing against pypy, as pikepdf no longer provides wheels for it
- Updates CI testing to use Gotenberg 8.22.0
- Updates development dependencies
- Updates GitHub Action versions

### Fixed

- Fixes an issue with the actions lockdown preventing documentation deployment

## [0.10.0] - 2025-04-21

### Changed

- Reworked Codecov integration ([#50](https://github.com/stumpylog/gotenberg-client/pull/50))
- Update CI to use astral-sh/setup-uv instead of pip ([#51](https://github.com/stumpylog/gotenberg-client/pull/51))
- Test in CI using Gotenberg 8.17.3 ([#52](https://github.com/stumpylog/gotenberg-client/pull/52))
- Bump pypa/gh-action-pypi-publish from 1.12.3 to 1.12.4 by @dependabot ([#49](https://github.com/stumpylog/gotenberg-client/pull/49))

### Added

- Asynchronous support for all implemented routes ([#53](https://github.com/stumpylog/gotenberg-client/pull/53))
    - Also implemented split and flatten routes
    - Also added support for cookies, and other new fields as of Gotenberg 8.19
    - Be sure to check the documentation for more!
- Add automatic API documentation as well ([#54](https://github.com/stumpylog/gotenberg-client/pull/54))

## [0.9.0] - 2025-01-09

### Breaking Change

- Drop testing on PyPy3.9 ([#45](https://github.com/stumpylog/gotenberg-client/pull/45))
    - The library should still work, but required wheels for testing are no longer built against pypy3.9. Flagging this as breaking just for an FYI

### Added

- Allow setting user agent string and provide a default ([#46](https://github.com/stumpylog/gotenberg-client/pull/46))
- Allow providing an instance of [httpx.BasicAuth](https://www.python-httpx.org/advanced/authentication/#basic-authentication) when creating the client ([#47](https://github.com/stumpylog/gotenberg-client/pull/47))
- Documentation and project management updates ([#48](https://github.com/stumpylog/gotenberg-client/pull/48))
    - Enabled discussions for Q&A and Feature Requests
    - Created a bug report template
    - Created a contributing guide

## [0.8.2] - 2024-12-17

### Fixed

- Bump pypa/gh-action-pypi-publish from 1.12.2 to 1.12.3, fixing core metadata publishing issue

## [0.8.1] - 2024-12-17

### Fixed

- Relaxed version restriction on `httpx`

### Changed

- Test in CI using Gotenberg 8.14.1

## [0.8.0] - 2024-12-11

### Breaking Change

- Dropped support for Python 3.8 ([#43](https://github.com/stumpylog/gotenberg-client/pull/43))

### Added

- Official support and testing for Python 3.13 ([#25](https://github.com/stumpylog/gotenberg-client/pull/25))
- Support for setting PDF metadata ([#42](https://github.com/stumpylog/gotenberg-client/pull/42))
    - Initial work by @spechtx in ([#40](https://github.com/stumpylog/gotenberg-client/pull/40))
- Integrated Codecov test analytics ([#44](https://github.com/stumpylog/gotenberg-client/pull/44))

### Changed

- Use `pytest-docker` to manage Docker image services ([#36](https://github.com/stumpylog/gotenberg-client/pull/36))
- Bump Bump pypa/gh-action-pypi-publish from 1.10.2 to 1.12.2 by @dependabot ([#41](https://github.com/stumpylog/gotenberg-client/pull/41))
- Bump codecov/codecov-action from 4 to 5 by @dependabot ([#41](https://github.com/stumpylog/gotenberg-client/pull/41))

## [0.7.0] - 2024-10-08

### Fixed

- `mike` deployment mis-ordered the version and alias, this has been corrected
- `mypy` wasn't running correctly in CI
- Wrong paper size preset for A4 by [@mannerydhe](https://github.com/mannerydhe) ([#24](https://github.com/stumpylog/gotenberg-client/pull/24))

### Added

- All routes now return a stronger typed response than just an `httpx.Response` ([#23](https://github.com/stumpylog/gotenberg-client/pull/23))
- All public methods now include docstrings ([#33](https://github.com/stumpylog/gotenberg-client/pull/33))
- The Chromium based HTML and Markdown to PDF routes can now accept accept a `str`, containing either HTML text, Markdown or other text based resources for conversion ([#30](https://github.com/stumpylog/gotenberg-client/pull/30))
    - See `string_index`, `string_resource` and `string_resources` for those routes

### Changed

- Bump pypa/gh-action-pypi-publish from 1.8.14 to 1.9.0 by @dependabot ([#25](https://github.com/stumpylog/gotenberg-client/pull/25))
- Bump pypa/gh-action-pypi-publish from 1.9.0 to 1.10.2 by @dependabot ([#31](https://github.com/stumpylog/gotenberg-client/pull/31))
- CI testing now runs against Gotenberg 8.11 ([#32](https://github.com/stumpylog/gotenberg-client/pull/32))
- Development tool updates in `pyproject.toml` and pre-commit hook updates
- Properly use `pytest` fixtures in all testing ([#34](https://github.com/stumpylog/gotenberg-client/pull/34))
- Upgrade `pre-commit` to 4.0.1 ([#35](https://github.com/stumpylog/gotenberg-client/pull/35))

## [0.6.0] - 2024-06-13

### Breaking Change

- Only Gotenberg 8 is now supported

### Fixed

- The documentation site's changelog was not updating with the changes

### Added

- `codespell` pre-commit hook
- Link to the full documentation from the README
- Documentation of all implemented routes ([#16](https://github.com/stumpylog/gotenberg-client/pull/16))
- Page margins may now specify the units of the margin ([#21](https://github.com/stumpylog/gotenberg-client/pull/21))

### Changed

- Bump codecov/codecov-action from 3 to 4 by @dependabot ([#11](https://github.com/stumpylog/gotenberg-client/pull/11))
- Bump release-flow/keep-a-changelog-action from 2 to 3 by @dependabot ([#12](https://github.com/stumpylog/gotenberg-client/pull/12))
- Bump pypa/gh-action-pypi-publish from 1.8.11 to 1.8.12 by @dependabot ([#13](https://github.com/stumpylog/gotenberg-client/pull/13))
- Bump pre-commit/action from 3.0.0 to 3.0.1 by @dependabot ([#14](https://github.com/stumpylog/gotenberg-client/pull/14))
- Bump pypa/gh-action-pypi-publish from 1.8.12 to 1.8.14 by @dependabot ([#15](https://github.com/stumpylog/gotenberg-client/pull/15))
- Use hatch commands for testing and linting ([#17](https://github.com/stumpylog/gotenberg-client/pull/17))
- Update testing Docker image to Gotenberg 8.5.0 ([#18](https://github.com/stumpylog/gotenberg-client/pull/18))
- chore: Formats JSON files with prettier ([#19](https://github.com/stumpylog/gotenberg-client/pull/19))
- chore: Updates Gotenberg test image to 8.5.1 ([#20](https://github.com/stumpylog/gotenberg-client/pull/20))
- chore: Updates mike to ~2.1.1 ([#22](https://github.com/stumpylog/gotenberg-client/pull/22))

## [0.5.0] - 2024-01-11

### Added

- Documentation site built with Github Pages and Material for MkDocs
- New method `.run_with_retry` for routes, which allows the route to be rerun as configured, with progressive backoff if the server returns a server error
- Support for Gotenberg [Webhooks](https://gotenberg.dev/docs/webhook)

### Deprecated

- Support for Gotenberg 7.x. This will likely be the last release to support 7.x, as the options for PDF/A have been changed

## [0.4.1] - 2023-12-11

### Fixed

- Implemented an internal workaround for older Gotenberg versions and their handling of non-latin filenames.
    - When detected, the files will be copied into a temporary directory and the filename cleaned
    - Gotenberg 8.0.0 will start implementing something similar once released
- The pulled Gotenberg image is now inspected, allowing local re-creation of failures against specific digests
- The `:edge` tag testing is now allowed to fail

## [0.4.0] - 2023-12-04

### Changed

- Removed some certain special cases from coverage
- Updated `pre-commit` hook versions
- Updated how pytest is configured, so it will apply to any invocation
- Updated test running image to log at warning or lower using text format
- Updated test running image from 7.9.2 to 7.10.1
- For the moment, send both `pdfa` and `pdfFormat` for compatibility with 7.9 and 7.10
    - See [here](https://github.com/stumpylog/gotenberg-client/issues/5#issuecomment-1839081129) for some subtle differences in what these options mean

### Added

- Added new test job against Gotenberg's `:edge` tag

## [0.3.0] - 2023-10-17

### Added

- Support for the output filename and request tracing for all routes

### Removed

- References to compression and Brotli. Gotenberg doesn't seem to ever compress response data

### Fixed

- An issue with the sorting of merging PDFs. Expanded testing to cover the merged ordering

### Changed

- Multiple merge calls on the same route will maintain the ordering of all files, rather than just per merge call

## [0.2.0] - 2023-10-16

### Added

- CodeQL scanning via GitHub
- Codecov.io coverage shield

### Changed

- Updated pypa/gh-action-pypi-publish from 1.8.8 to 1.8.10
- Updated actions/checkout from 3 to 4
- Mis-spelled `gotenerg_url` for a `Client` is now `host` and no longer keyword only

## [0.1.0] - 2023-10-15

### Added

- Chromium conversion routes
- LibreOffice conversion routes
- PDF/A conversion route
- PDF merge route
- Health status route
- Testing and typing all setup and passing
