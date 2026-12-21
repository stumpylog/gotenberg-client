# Migrating from v1 to v2

gotenberg-client 2.0.0 targets Gotenberg 9 only. Gotenberg 9 moved every PDF operation into an ordered list of stages, moved the PDF routes from `/forms/pdfengines/*` to `/forms/pdf/*`, renamed many options and dropped several features. A client cannot speak to both Gotenberg 8 and 9, so v2 follows Gotenberg 9 and its vocabulary instead of porting the v1 API one option at a time.

!!! warning

    Release 1.2.0 is the last v1 release. There is no 1.x maintenance branch. If you run Gotenberg 8, stay on `gotenberg-client` 1.x (`pip install "gotenberg-client<2"`). This page is the only support offered for moving from v1 to v2, and v2 does not keep aliases for v1 method names.

## What changed at a glance

- The client is the only context manager. Routes are plain builders.
- Every `.run()` on a conversion route or on `client.pdf.pipe()` returns one type, `GotenbergResponse`.
- Merge, split, PDF/A, metadata, encrypt, embed, stamp, rotate, flatten, optimize and the other PDF operations are stages: small objects from `gotenberg_client.stages`, added with `add_stage()` or `add_stages()` and run by Gotenberg in order.
- Existing PDFs go through one route, `client.pdf.pipe()`, and six read routes answer typed dicts about PDFs.
- The Chromium and LibreOffice option methods use Gotenberg 9 names.

## Context managers

Only the client is a context manager, in both the sync and async flavors. Routes are plain builder objects: `run()` and `run_with_retry()` open the files they upload for the duration of each request attempt and close them again, including when the request fails.

```python
# v1
with GotenbergClient("http://localhost:3000") as client:
    with client.chromium.html_to_pdf() as route:
        response = route.index(Path("index.html")).run()

# v2
with GotenbergClient("http://localhost:3000") as client:
    response = client.chromium.html_to_pdf().index(Path("index.html")).run()
```

`with client.chromium.html_to_pdf() as route:` no longer works, because routes no longer define `__enter__` and `__exit__`. Remove the `with` around the route, and the `route.close()` calls if you had them.

## One response type

`SingleFileResponse` and `ZipFileResponse` are gone, and so are the `isinstance` checks on them. Whether Gotenberg answers one file or a ZIP depends on the stages, which a type checker cannot see, so every `run()` returns a `GotenbergResponse` and the response decides its kind from the `Content-Type` header.

| v1                                             | v2                                                                                                                                          |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| `SingleFileResponse.content`, `.to_file(path)` | `response.single()` returns the bytes, `response.to_file(path)` writes them                                                                 |
| `ZipFileResponse.extract_to(directory)`        | `response.extract_to(directory)`                                                                                                            |
| Reading the ZIP members yourself               | `response.files()` returns a dict of member name -> bytes                                                                                   |
| `isinstance(response, ZipFileResponse)`        | `response.is_zip`                                                                                                                           |
| The file name                                  | `response.filename`, parsed from `Content-Disposition`                                                                                      |
| Nothing                                        | `response.remediation_residual` and `response.remediation_rolled_back`, from the `Gotenberg-Remediation-*` headers a `Remediate` stage sets |

Asking for the wrong kind raises `WrongResponseKindError` with a message saying which accessor to use, for example "Response is a ZIP archive of 3 files, not a single file; use files() instead".

```python
response = client.pdf.pipe().add_file(Path("report.pdf")).add_stage(Split(every=1)).run()
if response.is_zip:
    parts = response.files()
else:
    pdf_bytes = response.single()
```

A `Split` that produces one part answers a plain PDF, so check `is_zip` when the number of parts is not known up front.

## Where each v1 method went

Every PDF operation that was a route, a route option or a `client.<name>` entry in v1 is now a stage. Add stages to a Chromium conversion route, to the LibreOffice route, or to `client.pdf.pipe()`.

| v1                                                                  | v2                                                                                                                                                             |
| ------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `client.merge.merge()` and `.merge([...])`                          | `client.pdf.pipe().add_file(...).add_stage(Merge())`, or `Merge()` as a stage on a Chromium or LibreOffice route                                               |
| LibreOffice `.merge()`, `.do_merge()`, `.no_merge()`                | `add_stage(Merge())`. Several documents answer a ZIP unless a `Merge` stage joins them                                                                         |
| Merge `.auto_index_bookmarks()`, `.merge_bookmarks()`               | Dropped. Merged files keep their own bookmarks, and a `SetBookmarks` stage can add more                                                                        |
| `client.split.split()`, `.split_mode()`, `.split_span()`            | `Split(every=n)` or `Split(ranges=["1-3", "4,6"])`                                                                                                             |
| `.split_unify()`                                                    | `Select(pages="1-3,5")` keeps the pages you list in one PDF                                                                                                    |
| `client.pdf_convert.to_pdfa()`, `.pdf_format(PdfAFormat.A2b)`       | `Remediate(PdfAFormat.A2b)`                                                                                                                                    |
| `.universal_access()`, `.enable_universal_access()`                 | `Remediate(PdfUaFormat.UA1)`, or `Remediate([PdfAFormat.A2b, PdfUaFormat.UA1])` for both together. `Autotag()` infers the structure tree an untagged PDF lacks |
| `client.metadata.write()` and the `.metadata(...)` option           | `SetMetadata(title=..., author=..., subject=..., keywords=..., creator=..., producer=..., creation_date=..., mod_date=...)`                                    |
| `client.metadata.read()`                                            | `client.pdf.metadata().add_file(...).run()`, a dict keyed by upload name holding a `PdfMetadata`                                                               |
| `client.bookmarks.write()`                                          | `SetBookmarks([BookmarkEntry(title="Intro", page_number=1)])`                                                                                                  |
| `client.bookmarks.read()`                                           | `client.pdf.bookmarks().add_file(...).run()`                                                                                                                   |
| `client.encrypt.encrypt()`, `.user_password()`, `.owner_password()` | `Encrypt(user_password=..., owner_password=..., algorithm=..., permissions=EncryptPermissions(...))`                                                           |
| Opening an encrypted PDF                                            | `Decrypt(password=...)` as the first stage                                                                                                                     |
| `client.embed.embed()`, `.embed()`, `.embed_files()`                | `Attach(Path("invoice.xml"), relationship="Data")`, one stage per file                                                                                         |
| `client.watermark.watermark()` and the `.watermark_*` options       | `StampText`, `StampImage` or `StampPdf`. See the stamp note below                                                                                              |
| `client.stamp.stamp()` and the `.stamp_*` options                   | `StampText`, `StampImage` or `StampPdf`                                                                                                                        |
| `client.flatten.flatten()` and `.flatten()`                         | `FlattenForm()` burns form fields into the pages, `FlattenTransparency()` replaces transparent content                                                         |
| `client.rotate.rotate()` and `.rotate(angle, pages)`                | `Rotate(angle=90, pages="1-3")`                                                                                                                                |
| `client.optimize.optimize()` and `.optimize_images()`               | `Optimize()`                                                                                                                                                   |
| `.image_quality()`                                                  | Dropped, see below                                                                                                                                             |

The route no longer takes `.metadata()`, `.flatten()` and the other options directly. The sections below cover the details that differ.

### Stamps and watermarks

v1 had a watermark that sat behind the page content and a stamp that sat on top, each with anchors, relative sizes, page numbers and a font choice. Gotenberg 9 only draws over the pages, from a position in points measured from the bottom-left corner of the page.

- `StampText(text, pages=, x=, y=, font_size=, font=, color=, opacity=, rotation=)`, where `font` is one of the 14 standard PDF fonts in `gotenberg_client.options.StampFont`.
- `StampImage(Path("logo.png"), pages=, x=, y=, width=, height=, opacity=, rotation=)` for a PNG or JPEG. Set `width` or `height` to keep the proportions.
- `StampPdf(Path("letterhead.pdf"), source_page=, pages=, x=, y=, scale=, opacity=, rotation=)` draws a page of another PDF.

The stamp stages upload their file for you: pass a `Path` or `bytes`, and the route uploads it under a name it owns.

### LibreOffice native watermark

`nativeWatermarkText` and `nativeTiledWatermarkText` stay as LibreOffice route options (`native_watermark_text()`, `native_tiled_watermark_text()` and their companions). `StampText` does the same job on any route.

## Index: how to find the stage for X

All stages live in `gotenberg_client.stages`. Look up the task here, or run `dir(gotenberg_client.stages)` in a shell.

| I want to                                                          | Stage                                                          |
| ------------------------------------------------------------------ | -------------------------------------------------------------- |
| Join PDFs into one                                                 | `Merge`                                                        |
| Cut a PDF into parts, every N pages or by ranges                   | `Split`                                                        |
| Keep only some pages, in the order I list them                     | `Select`                                                       |
| Remove some pages                                                  | `Delete`                                                       |
| Put pages of another PDF into this one                             | `Insert`                                                       |
| Turn pages                                                         | `Rotate`                                                       |
| Make the PDF archival (PDF/A) or accessible (PDF/UA), or repair it | `Remediate`                                                    |
| Make an untagged PDF readable by screen readers                    | `Autotag`                                                      |
| Embed an invoice or any file                                       | `Attach`, or `Remediate` with `xml=` and `level=` for Factur-X |
| Remove an embedded file                                            | `Detach`                                                       |
| Write the title, author and the other document information         | `SetMetadata`                                                  |
| Write the bookmarks                                                | `SetBookmarks` with `BookmarkEntry`                            |
| Fill form fields                                                   | `SetForm`                                                      |
| Burn form fields into the pages                                    | `FlattenForm`                                                  |
| Make transparent content opaque                                    | `FlattenTransparency`                                          |
| Convert colors to CMYK, RGB or gray                                | `ConvertColors`                                                |
| Remove content under a region for good                             | `Redact` with `RedactRegion`                                   |
| Draw text, an image or a page of another PDF over the pages        | `StampText`, `StampImage`, `StampPdf`                          |
| Shrink the file                                                    | `Optimize`                                                     |
| Password-protect                                                   | `Encrypt` with `EncryptPermissions`                            |
| Open a password-protected PDF                                      | `Decrypt`                                                      |
| Sign                                                               | `Sign`, then `Timestamp` to timestamp the document             |
| Draw pages as images                                               | `Render`                                                       |

If Gotenberg adds a stage before this client does, write a small class with a `to_stage(files)` method that returns the stage's JSON object. Any object like that is a `Stage`, no base class needed. See [Stages](usage.md#stages).

## Existing PDFs: `client.pdf.pipe()`

`client.pdf.pipe()` is the one entry point for running stages on PDFs you already have. Add the inputs with `add_file()` or `add_files()` and the stages with `add_stage()` or `add_stages()`. Gotenberg needs at least one stage, so `run()` raises `ValueError` without one.

```python
with GotenbergClient("http://localhost:3000") as client:
    response = (
        client.pdf.pipe()
        .add_file(Path("report.pdf"), name="1-report.pdf")
        .add_file(Path("annex.pdf"), name="2-annex.pdf")
        .add_stage(Merge())
        .run()
    )
    response.to_file(Path("merged.pdf"))
```

The client uploads each input under exactly the name you give it and never reorders or renames inputs. Gotenberg orders the inputs, and so the order a `Merge` stage joins them in, by the alphanumeric upload name. Pass `name=` to control the order, it is the only way to. Two inputs with the same name raise `ValueError`, and so does a name that begins with `stage-`, a number and a dash (such as `stage-1-annex.pdf`), which belongs to the files the stages upload.

Names flow through: the merged output takes the name of the first input, ZIP members and read-route result keys use the names you passed.

## Read routes

Six routes on `client.pdf` answer JSON about a PDF instead of returning one: `info()`, `validate()`, `metadata()`, `bookmarks()`, `attachments()` and `form()`. `run()` returns a dict keyed by each input's upload name, with a typed value for each.

| Route                                | Value for each PDF                             |
| ------------------------------------ | ---------------------------------------------- |
| `client.pdf.info()`                  | `PdfInfo`                                      |
| `client.pdf.validate().profile(...)` | `PdfValidation`, with a list of `PdfViolation` |
| `client.pdf.metadata()`              | `PdfMetadata`                                  |
| `client.pdf.bookmarks()`             | `list[PdfBookmark]`                            |
| `client.pdf.attachments()`           | `list[PdfAttachment]`                          |
| `client.pdf.form()`                  | `list[PdfFormField]`                           |

```python
info = client.pdf.info().add_file(Path("report.pdf")).run()
print(info["report.pdf"]["pages"])
```

The typed dicts are importable from `gotenberg_client.responses`. The `PdfMetadata` exported at the top level is the new Gotenberg 9 shape with the eight keys `title`, `author`, `subject`, `keywords`, `creator`, `producer`, `creationDate` and `modDate`. It replaces the v1 ExifTool-style dict with keys such as `Author`, `CreateDate` and `PageCount`. Page counts and the like now come from `client.pdf.info()`.

## Renamed options

No old names are kept as aliases. Every option is one method named after the Gotenberg 9 form field, and a boolean field takes its value as a keyword argument, such as `print_background(print_background=True)`, instead of a pair of methods.

### Chromium

| v1                                                                                                                                                                                                        | v2                                                                                      |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| `page_ranges()`                                                                                                                                                                                           | `native_pages()`                                                                        |
| `generate_document_outline(generate_document_outline=)`                                                                                                                                                   | `native_bookmarks(generate=)`                                                           |
| `generate_tagged_pdf()`                                                                                                                                                                                   | `native_tagged_pdf(generate=)`                                                          |
| `skip_network_almost_idle()`                                                                                                                                                                              | `skip_network_almost_idle_event()`                                                      |
| `background_graphics()`, `no_background_graphics()`                                                                                                                                                       | `print_background(print_background=True)` or `print_background(print_background=False)` |
| `hide_background()`, `show_background()`                                                                                                                                                                  | `omit_background(omit_background=True)` or `omit_background(omit_background=False)`     |
| `prefer_css_page_size()`, `prefer_set_page_size()`                                                                                                                                                        | `prefer_css_page_size(prefer=True)` or `prefer_css_page_size(prefer=False)`             |
| `fail_on_console_exception(fail_on_console_exception=)`, `fail_on_exceptions()`, `dont_fail_on_exceptions()`                                                                                              | `fail_on_console_exceptions(fail=)`                                                     |
| `performance_mode(use_performance_mode=)`, `skip_network_idle()`, `use_network_idle()`                                                                                                                    | `skip_network_idle_event(skip=)`                                                        |
| `clip_to_dimensions()`, `no_clip_to_dimensions()`                                                                                                                                                         | `clip(clip=True)` or `clip(clip=False)`                                                 |
| `image_optimize(optimize_for_speed=)`, `image_optimize_for_speed()`, `image_optimize_for_quality()`                                                                                                       | `optimize_for_speed(optimize=)`, `False` for the smaller image                          |
| `output_format()`                                                                                                                                                                                         | `format()`, which no longer defaults to `"png"`: leave it unset for PNG                 |
| `render_wait()`                                                                                                                                                                                           | `wait_delay()`                                                                          |
| `render_expression()`                                                                                                                                                                                     | `wait_for_expression()`                                                                 |
| `media_type()`                                                                                                                                                                                            | `emulated_media_type()`                                                                 |
| `headers()`                                                                                                                                                                                               | `extra_http_headers()`                                                                  |
| `fail_on_status_codes()`                                                                                                                                                                                  | `fail_on_http_status_codes()`                                                           |
| `fail_on_resource_status_codes()`                                                                                                                                                                         | `fail_on_resource_http_status_codes()`                                                  |
| `ignore_resource_status_domains()`                                                                                                                                                                        | `ignore_resource_http_status_domains()`                                                 |
| `emulated_media_features([{"prefers-color-scheme": "dark"}])`, a list of dicts                                                                                                                            | `emulated_media_features({"prefers-color-scheme": "dark"})`, a mapping                  |
| `reset_form_fields_on_pdf_start()`, `reset_form_fields_on_pdf_end()`                                                                                                                                      | Removed, Gotenberg 9 rejects them                                                       |
| `.pdf_format()`, `.universal_access()`, `.metadata()`, `.flatten()`, `.watermark_*()`, `.stamp_*()`, `.rotate()`, `.split_*()`, `.user_password()`, `.owner_password()`, `.embed()`, `.optimize_images()` | The stage listed in the table above                                                     |

New in v2: `paper_size()` taking a `PaperSize`, `wait_for_window_status()`, `selector()` and `device_scale_factor()` on screenshots, `fail_on_console_message_types()` and `archives()`.

`PaperSize` has `A0`, `A1`, `A2`, `A3`, `A4`, `A5`, `B4`, `B5`, `Letter`, `Legal` and `Tabloid`. `A0`, `A1` and `A2` need Gotenberg 9.5.0 or newer; on an older 9.x image use `.size(gotenberg_client.constants.A2)` or build your own `PageSize`.

### LibreOffice

| v1                                    | v2                                                                                           |
| ------------------------------------- | -------------------------------------------------------------------------------------------- |
| `page_ranges()`                       | `native_pages()`                                                                             |
| `export_bookmarks()`                  | `native_bookmarks(generate=)`                                                                |
| `single_page_sheets()`                | `single_page(use_single_page=)`                                                              |
| `quality()`                           | `native_quality()`                                                                           |
| `lossless_image_compression()`        | `native_lossless_image_compression(lossless=)`                                               |
| `reduce_image_resolution()`           | `native_reduce_image_resolution(reduce=)`                                                    |
| `max_image_resolution()`              | `native_max_image_resolution()`                                                              |
| `native_watermark_font_height()`      | `native_watermark_font_size()`                                                               |
| `native_watermark_font_name()`        | `native_watermark_font()`                                                                    |
| `native_watermark_rotate_angle()`     | `native_watermark_rotation()`                                                                |
| `pdf_format()`                        | `native_pdfa()`, or the `Remediate` stage                                                    |
| `universal_access()`                  | `native_pdfua()`, or the `Remediate` stage                                                   |
| `merge()`, `do_merge()`, `no_merge()` | `add_stage(Merge())`                                                                         |
| `first_page_on_left()`                | Removed, LibreOffice ignored it. `PageLayout.TWO_COLUMN_RIGHT` is the only two-column layout |

New in v2: `paper_size()`, `size()`, `native_tagged_pdf()`, `native_pdfa()`, `native_pdfua()` and `archives()`.

- `native_pdfa()` takes only `PdfAFormat.A1b`, `A2b`, `A3b` and `A4`. Any other member raises `ValueError`: use `Remediate` for the other levels.
- `native_pdfua()` takes only `PdfUaFormat.UA1`. `UA2` raises `ValueError`: use `Remediate`.
- `.epub` files are no longer converted. `convert()`, `convert_files()` and `convert_in_memory_file()` raise `ValueError` for them before anything is sent.
- `InitialView`, `MagnificationOption` and `PageLayout` are now `StrEnum`s, no longer `IntEnum`s. Use the members, not their old integer values.

## Features Gotenberg 9 dropped

Each of these is dropped, with the nearest alternative where one exists.

| Dropped                                                                                                | Gotenberg 9 alternative                                                                                                                                         |
| ------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `optimize_images()` and `image_quality()` options, and the `client.optimize` route (added in 1.2.0)    | `Optimize()` recompresses images losslessly. There is no quality control. LibreOffice's own `native_quality()` still sets the JPEG quality of images it exports |
| Merge bookmark options `bookmarks`, `auto_index_bookmarks`, `title_bookmarks`                          | Merged files keep their own bookmarks. Add more with a `SetBookmarks` stage                                                                                     |
| Watermark and stamp anchors, relative sizing, page numbers and font choice                             | Stamps use points from the bottom-left corner and one of the 14 standard PDF fonts (`StampFont`)                                                                |
| Arbitrary metadata tags, `pdf_copyright`, `pdf_version`, `marked`, `trapped`, and `keywords` as a list | `SetMetadata` writes only title, author, subject, keywords (one string), creator, producer, creation date and modification date                                 |
| `downloadFrom[].embedded`                                                                              | None. Download the file yourself and add it with an `Attach` stage                                                                                              |
| `.epub` for LibreOffice                                                                                | None. Convert the file to another format first                                                                                                                  |
| Split `unify`                                                                                          | `Select(pages=...)` keeps the listed pages in one PDF                                                                                                           |

`DownloadFromUrl` also lost `field` and gained `filename`, the name to give the downloaded file. Gotenberg 9.2.0 and newer use `filename` for a server that sends no `Content-Disposition` header. Older 9.x images ignore it, so there the file needs a `Content-Disposition` header or a URL path with an extension.

## Webhooks

Gotenberg 9 changed the webhook headers:

- The error URL and error method headers are gone, errors now arrive as `webhook.error` events. `add_error_webhook_url()` and `set_error_webhook_http_method()` are removed from the clients.
- `set_webhook_events_url()` is new and Gotenberg requires it together with `add_webhook_url()`. Setting one without the other raises `ValueError` before the request is sent.
- The read routes do not accept webhook headers. A client with webhook headers set gets a 400 from the server when it runs a read route, so use a separate client for them.

## Options and exports that changed

- `PdfAFormat` is now a `StrEnum` whose members are the names Gotenberg 9 uses on the wire, such as `"PDF/A-2b"`. It has eleven members, all of which `Remediate` accepts. `PdfUaFormat` (`UA1`, `UA2`) is new.
- `PaperSize`, `PdfUaFormat`, `StampFont`, `RenderFormat` and `FacturXLevel` are new in `gotenberg_client.options`.
- `BookmarkEntry` moved from the top-level package to `gotenberg_client.stages`.
- `PdfMetadata` is the new Gotenberg 9 typed dict, see above.
- `SingleFileResponse` and `ZipFileResponse` are replaced by `GotenbergResponse`.
- `InvalidKeywordError` and `InvalidPdfRevisionError` are removed, since nothing raises them any more. `WrongResponseKindError` and `InvalidResponseError` (a read route got a body that is not the JSON object it should be) are new.
- `WatermarkStampOptions`, `WatermarkStampSource`, `RotateAngle` and `TrappedStatus` are removed with the options that used them.
- Gotenberg's output filenames changed: a merge takes the name of its first input alphanumerically, and LibreOffice names the PDF after the document. `.output_filename()` still overrides.

## Checklist

1. Install `gotenberg-client` 2 and run Gotenberg 9 (`gotenberg/gotenberg:9`).
2. Remove `with` around routes and `route.close()`.
3. Replace `isinstance` checks on response classes with `response.is_zip`, `response.single()` and `response.files()`.
4. Move every PDF operation to a stage, with the index above.
5. Rename the Chromium and LibreOffice options, with the tables above.
6. Move webhook configuration to the v9 headers.
7. Re-read your output files: filenames, bookmarks and metadata follow Gotenberg 9.
