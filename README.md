# Gotenberg API Client

A modern, fully-typed Python client for the [Gotenberg](https://gotenberg.dev/) PDF generation API, with sync and async support.

[![PyPI - Version](https://img.shields.io/pypi/v/gotenberg-client.svg)](https://pypi.org/project/gotenberg-client)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/gotenberg-client.svg)](https://pypi.org/project/gotenberg-client)
[![PyPI - Downloads](https://img.shields.io/pypi/dm/gotenberg-client)](https://pypi.org/project/gotenberg-client)
[![codecov](https://codecov.io/gh/stumpylog/gotenberg-client/graph/badge.svg?token=PH25G91Q6J)](https://codecov.io/gh/stumpylog/gotenberg-client)

---

> **Version 2 targets Gotenberg 9 only.** Gotenberg 8 users stay on `gotenberg-client` 1.x. Coming from v1? Read the [migration guide](https://stumpylog.github.io/gotenberg-client/latest/migrating-to-v2/).

## Quick Start

```console
pip install "gotenberg-client[httpx]"
```

```python
from gotenberg_client import GotenbergClient
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.chromium.html_to_pdf()
    response = route.index(Path("my-index.html")).run()
    response.to_file(Path("my-index.pdf"))
```

Four lines (excluding imports) to convert HTML to PDF.

## Why gotenberg-client?

[Gotenberg](https://gotenberg.dev/) is a powerful, Docker-based API for PDF generation and manipulation using
Chromium and LibreOffice under the hood. This client gives you a clean, Pythonic interface to all of its
capabilities, so you can skip the multipart form-data boilerplate and focus on your documents.

### Features

- **Fully typed** with concrete return types and full `py.typed` support
- **Sync and async** APIs with identical interfaces
- **Pluggable HTTP backends** -- [httpx](https://github.com/encode/httpx) (with HTTP/2), [httpx2](https://pypi.org/project/httpx2/) (with HTTP/2), [niquests](https://github.com/jawah/niquests), or [requests](https://github.com/psf/requests), install whichever you prefer
- **Pathlib-native** -- pass `Path` objects directly, no manual file handling
- **Thoroughly tested** against a real Gotenberg server across multiple Python versions
- **Broad route coverage** including Chromium, LibreOffice, PDF stages through `client.pdf.pipe()`, PDF read routes, health checks, and more
    - If there's a route you need, just [ask](https://github.com/stumpylog/gotenberg-client/discussions/categories/ideas)!

## Installation

An HTTP backend is required. Pick the one that suits your project:

```console
pip install "gotenberg-client[httpx]"      # recommended, HTTP/2 and async support
pip install "gotenberg-client[httpx2]"     # alternative, HTTP/2 and async support
pip install "gotenberg-client[niquests]"   # alternative, HTTP/2 and async support
pip install "gotenberg-client[requests]"   # sync-only
```

If you need MIME-type detection for automatic content-type headers, add the `magic` extra:

```console
pip install "gotenberg-client[httpx,magic]"
```

On platforms where libmagic is unavailable or unreliable (such as Windows), use the `magika` extra instead, which needs no native library:

```console
pip install "gotenberg-client[httpx,magika]"
```

If both are installed, `magic` is preferred. With neither, detection falls back to the standard library's `mimetypes`.

## Examples

### HTML to PDF

```python
from gotenberg_client import GotenbergClient
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.chromium.html_to_pdf()
    response = route.index(Path("my-index.html")).run()
    response.to_file(Path("my-index.pdf"))
```

### Async support

```python
from gotenberg_client import AsyncGotenbergClient
from pathlib import Path

async with AsyncGotenbergClient("http://localhost:3000") as client:
    route = client.chromium.html_to_pdf()
    response = await route.index(Path("my-index.html")).run()
    response.to_file(Path("my-index.pdf"))
```

### HTML with additional resources

```python
from gotenberg_client import GotenbergClient
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.chromium.html_to_pdf()
    response = route.index(Path("my-index.html")).resource(Path("image.png")).resource(Path("style.css")).run()
    response.to_file(Path("my-index.pdf"))
```

### URL to PDF in landscape

```python
from gotenberg_client import GotenbergClient
from gotenberg_client.options import PageOrientation
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.chromium.url_to_pdf()
    response = route.url("https://hello.world").orient(PageOrientation.Landscape).run()
    response.to_file(Path("my-world.pdf"))
```

### PDF/A output format

PDF/A, metadata and the other PDF operations are Gotenberg 9 stages that run on the PDF Chromium prints:

```python
from gotenberg_client import GotenbergClient
from gotenberg_client.options import PdfAFormat
from gotenberg_client.stages import Remediate
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.chromium.html_to_pdf()
    response = (
        route.index(Path("my-index.html"))
        .resources([Path("image.png"), Path("style.css")])
        .add_stage(Remediate(PdfAFormat.A2b))
        .run()
    )
    response.to_file(Path("my-index.pdf"))
```

### PDF metadata

```python
from gotenberg_client import GotenbergClient
from gotenberg_client.stages import SetMetadata
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    route = client.chromium.html_to_pdf()
    response = (
        route.index(Path("my-index.html"))
        .add_stage(
            SetMetadata(
                title="My Document",
                author="John Doe",
                subject="Example PDF",
                keywords="sample, document, test",
            ),
        )
        .run()
    )
    response.to_file(Path("my-index.pdf"))
```

### Several stages at once

`add_stages()` takes any iterable of stages and Gotenberg runs them in order. `Decrypt` must be first and `Render` last, and at most one each of `Remediate`, `Encrypt`, `Sign` and `Timestamp` is allowed, with `Remediate` before `Encrypt` before `Sign`. The client does not check the order, Gotenberg answers 400 when it is wrong.

```python
from gotenberg_client import GotenbergClient
from gotenberg_client.options import PdfAFormat
from gotenberg_client.stages import Remediate
from gotenberg_client.stages import SetMetadata
from gotenberg_client.stages import StampText
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    response = (
        client.chromium.html_to_pdf()
        .index(Path("my-index.html"))
        .add_stages(
            [
                SetMetadata(title="My Document"),
                StampText("DRAFT", x=72, y=72, font_size=48, opacity=0.4),
                Remediate(PdfAFormat.A2b),
            ],
        )
        .run()
    )
    response.to_file(Path("my-index.pdf"))
```

### Existing PDFs

`client.pdf.pipe()` runs stages on PDFs you already have. Gotenberg orders the inputs by their upload name, so give each a `name=` to control the order a `Merge` joins them in:

```python
from gotenberg_client import GotenbergClient
from gotenberg_client.stages import Merge
from pathlib import Path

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

### Reading PDFs

The read routes answer JSON about PDFs and return a typed dict keyed by each input's upload name:

```python
from gotenberg_client import GotenbergClient
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    info = client.pdf.info().add_file(Path("report.pdf")).run()
    print(info["report.pdf"]["pages"])
```

### Choosing an HTTP backend

Install the backend you want, then select it explicitly (or rely on auto-detection):

```python
from gotenberg_client import GotenbergClient

# httpx - pip install "gotenberg-client[httpx]"
with GotenbergClient("http://localhost:3000", backend="httpx") as client:
    ...

# httpx2 - pip install "gotenberg-client[httpx2]"
with GotenbergClient("http://localhost:3000", backend="httpx2") as client:
    ...

# niquests - pip install "gotenberg-client[niquests]"
with GotenbergClient("http://localhost:3000", backend="niquests") as client:
    ...

# requests (sync-only) - pip install "gotenberg-client[requests]"
with GotenbergClient("http://localhost:3000", backend="requests") as client:
    ...

# auto - tries httpx first, then niquests, then httpx2 (default)
with GotenbergClient("http://localhost:3000") as client:
    ...
```

### Authentication

Pass a `(username, password)` tuple for HTTP Basic Authentication with any backend,
or omit `auth` / pass `None` for the backend's default behavior:

```python
from gotenberg_client import GotenbergClient
from pathlib import Path

with GotenbergClient("http://localhost:3000", auth=("user", "secret")) as client:
    route = client.chromium.html_to_pdf()
    response = route.index(Path("my-index.html")).run()
    response.to_file(Path("my-index.pdf"))
```

You can also pass native authentication supported by your selected backend:

```python
import httpx

with GotenbergClient(
    "https://gotenberg.example",
    backend="httpx",
    auth=httpx.DigestAuth("user", "secret"),  # Or your own httpx.Auth subclass
) as client:
    ...
```

HTTPX and HTTPX2 accept their own `Auth` instances for sync and async clients. Requests
accepts `requests.auth.AuthBase` instances for sync clients. Niquests accepts its own
`AuthBase` instances, plus `AsyncAuthBase` instances with an async client where supported
by the installed Niquests version. Custom authentication should subclass the selected
backend's auth base class; bare callables are not accepted.

With `backend="auto"`, native authentication selects its backend, including for custom
subclasses. Tuples and `None` retain the default backend preference. You can set `backend=`
explicitly; an incompatible auth object raises `TypeError` during client construction.
Custom HTTPX auth can access the complete multipart upload body for signing by
setting `requires_request_body = True`. See the [authentication guide](https://stumpylog.github.io/gotenberg-client/latest/usage/#authentication)
for details and async usage.

## How It Works

All routes follow the same pattern:

1. Add the file(s) you want to process
2. Configure options the route supports
3. Call `.run()` and receive your result

Every conversion route, and `client.pdf.pipe()`, returns a `GotenbergResponse`. (The PDF read routes return typed dicts instead.) Whether it holds a single file (a PDF or an image) or a ZIP archive is decided by the response's `Content-Type`, which `is_zip` reports. It provides:

- `single()` -- the bytes of a single file result (raises `WrongResponseKindError` on a ZIP)
- `files()` -- a ZIP result's members as filename -> bytes (raises `WrongResponseKindError` on a single file)
- `to_file(path)` -- write a single file result to disk
- `extract_to(directory)` -- extract a ZIP result into a directory
- `filename` -- the name Gotenberg gave the result, from `Content-Disposition`
- Access to `headers`, `status_code`, and `content` from the underlying response

### Resource cleanup

The client is the only context manager. Routes are plain builders: `run()` and `run_with_retry()` open the files they upload for the duration of each request attempt and close them afterwards, including when the request fails. If using the client as a context manager isn't possible, call `.close()` explicitly:

```python
from gotenberg_client import GotenbergClient
from pathlib import Path

client = GotenbergClient("http://localhost:3000")
try:
    response = client.chromium.html_to_pdf().index(Path("my-index.html")).run()
    response.to_file(Path("my-index.pdf"))
finally:
    client.close()
```

## Documentation

For the full API reference and more examples, see the [documentation](https://stumpylog.github.io/gotenberg-client/latest/).

## License

`gotenberg-client` is distributed under the terms of the [MPL 2.0](https://spdx.org/licenses/MPL-2.0.html) license.
