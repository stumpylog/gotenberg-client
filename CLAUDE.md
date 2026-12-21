# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

`AGENTS.md` is a symlink to this file.

## Overview

`gotenberg-client` is a fully-typed Python client for the [Gotenberg](https://gotenberg.dev/) PDF generation API. Version 2 targets **Gotenberg 9 only** (Gotenberg 8 users stay on 1.x). It provides identical **sync and async** interfaces over a **pluggable HTTP backend** (httpx, httpx2, niquests, or requests), exposing Gotenberg's Chromium and LibreOffice conversion routes, its PDF pipe and read routes, and its health and version routes through a fluent builder API.

Gotenberg 9 does all PDF post-processing (merge, split, PDF/A, metadata, encrypt, stamp, rotate, ...) as an ordered list of **stages**. The client mirrors that: there are no per-operation routes or option methods for those, only stage objects added to a route. Use Gotenberg 9's vocabulary and field names; v2 keeps no aliases for v1 names. `docs/migrating-to-v2.md` maps every v1 method to its v2 replacement.

## Commands

The project uses [`hatch`](https://hatch.pypa.io/) for environment management, testing, and tooling. [`uv`](https://astral.sh/uv/) is the configured installer. Git hooks run with [`prek`](https://github.com/j178/prek) (not `pre-commit`), from its own hatch environment.

- Run the full test suite: `hatch test`
- Run with coverage: `hatch test --cover`
- Run a single test file: `hatch test tests/test_pipe.py`
- Run a single test: `hatch test tests/test_pipe.py::test_name` (or `-k <pattern>`)
- Run against one Python version: `hatch test --python 3.12`
- Format & lint (autofix): `hatch fmt`
- Check formatting/lint only: `hatch fmt --check`
- Type check: `hatch run typing:run` (mypy in strict mode against `src/gotenberg_client`)
- Install the Git hooks: `hatch run prek:install`
- All Git hooks on all files: `hatch run prek:check`
- Update hook versions: `hatch run prek:update`
- Build docs: `hatch run docs:build` / serve: `hatch run docs:serve`

CI runs `hatch fmt --check`, `hatch run typing:run`, the prek hooks, and the test matrix across Python 3.11-3.15 before a merge is allowed.

### Testing structure

Tests fall into three tiers. **Pick the lightest tier that proves what you need**, do not reach for the live Docker stack to verify something that is really just request construction.

1. **Pure unit tests**: no client, no network, no Docker. They exercise `options.py` dataclasses/enums, stage `to_stage()` output, response parsing and other pure logic directly (e.g. `Measurement(...).to_form(...)`). See `tests/test_options.py` and `tests/test_stages_core.py`. This is the right tier for anything that can be checked by calling a function and asserting its return value.
2. **Mocked request-construction tests**: verify that a route builds the correct multipart form data and headers, _without_ performing a real conversion. They intercept the outgoing POST with the `httpx_mock` fixture (from `pytest-httpx`), then assert on the captured request with `verify_stream_contains` (see `tests/utils.py`). Conventionally grouped in a `Test*Mocked` class with **no** `@pytest.mark.live`. Use this tier for new option-setting mixin methods and for the `stages` JSON a route sends: add the option or stage, mock the response, assert the field/header is present. `pytest-httpx` only intercepts the **httpx** backend, so mocked tests run against httpx.
3. **Live integration tests**: marked `@pytest.mark.live`, they hit a real Gotenberg 9 server and verify the produced PDF/image with `pikepdf`/`pypdf`. Use only when you genuinely need a real conversion (output correctness, PDF/A status, page counts, screenshots, server-side retry behavior).

**Pick the right client fixture, this controls whether Docker starts.** `pytest-docker` only spins up the Gotenberg + nginx stack when a test (transitively) requests the `gotenberg_host` / `web_server_host` fixtures. So fixture choice decides whether a test needs Docker:

- **No-server tests (tiers 1 and 2)** must use `mock_sync_client` / `mock_async_client` (in `conftest.py`). These build a client against a dummy host with the httpx backend and have **no** `gotenberg_host` dependency, so they never start Docker. Build the route inline from the client (`mock_sync_client.chromium.html_to_pdf()`, `mock_sync_client.pdf.pipe()`).
- **Live tests (tier 3)** use `sync_client` / `async_client` (or the per-route fixtures built on them, e.g. `sync_html_to_pdf_route`, `sync_office_to_pdf_route`, `sync_health_api`). These resolve `gotenberg_host` and therefore require the Docker stack.

Do **not** give a mocked test `sync_client`/`async_client` or a `sync_*_route`/`async_*_route` fixture, that drags the whole Docker stack into a test that never makes a real request. `webserver_docker_internal_url` is just a hostname string (no Docker dependency) and is fine to use as a `.url()` argument in mocked tests. Running `hatch test -m "not live"` exercises tiers 1 and 2 with zero Docker.

**Live tests require Docker.** The live tier spins up Gotenberg + an nginx webserver via `pytest-docker` (compose files in `tests/docker/`). Docker must be available locally. Set `GOTENBERG_CLIENT_EDGE_TEST=1` to test against the Gotenberg `:edge` image instead of the pinned release. `pytest-randomly` randomizes test order and `pytest-xdist` runs in parallel by default.

Pytest markers (see `pyproject.toml`, `--strict-markers` is on): `live`, `chromium`, `libreoffice`, `screenshot`, `httpx`, `httpx2`, `niquests`, `requests`, `async_route`. `asyncio_mode = "auto"`, so `async def` tests run without an explicit decorator. Sync and async variants are tested as separate classes/tests (mirroring the `Sync*`/`Async*` code split), the async ones additionally marked `@pytest.mark.async_route`.

### Test-writing preferences

- **Parametrize over duplication.** Use `@pytest.mark.parametrize` to cover input/output variations rather than copy-pasting near-identical test functions (see `TestMeasurement` in `tests/test_options.py`).
- **`httpx_mock` (`pytest-httpx`)** is the preferred way to assert what request a route sends, and to simulate server responses/status codes (e.g. driving the 5xx retry loop). Pair it with `verify_stream_contains` for form-field assertions.
- **`mocker` (`pytest-mock`)** is the preferred way to patch/stub internals and assert on calls; prefer it over hand-rolled monkeypatching or `unittest.mock` directly.

## Architecture

### Sync/async duplication is the core pattern

Almost every class exists as a `Sync*` and `Async*` pair built on a shared generic base. The bases are parameterized over `ClientT` (the HTTP client protocol). When adding or modifying functionality, **you almost always change both the sync and async variant**, plus the shared base. Backend-agnostic logic lives on the base; only the actual I/O (`_post_data`, context-manager enter/exit, `close`) differs between sync and async.

- `client/base.py`: `BaseGotenbergClient` (abstract) plus `SyncGotenbergClient` / `AsyncGotenbergClient`. `GotenbergClient` is aliased to `SyncGotenbergClient`. The client is the **only** context manager; it holds the HTTP client + logger and exposes each route group as a property (`.chromium`, `.libre_office`, `.pdf`, `.health`, `.version`), each returning a fresh `*Api` instance. Webhook configuration lives here as `add_webhook_url` / `set_webhook_*` helpers that set `Gotenberg-Webhook-*` headers.
- `_base/api.py`: `BaseApi` / `SyncBaseApi` / `AsyncBaseApi`. An "Api" is a thin grouping that hands the client+logger to the routes it constructs.
- `_base/routes.py`: `BaseRoute` and `Sync`/`AsyncBaseRoute`. This is where the real request machinery lives: file maps, in-memory resources, form data, headers, `output_filename()` / `trace_id()`, `run()` / `run_with_retry()`, and the exponential-backoff retry loop that retries only on 5xx (4xx raise `HttpStatusError` immediately). Routes are plain builders, not context managers: each request attempt opens the files it uploads and closes them when the attempt ends. `StagesMixin` (also here) adds `add_stage()` / `add_stages()` and serializes the stages into the `stages` JSON form field, uploading any files a stage references under unique `stage-{n}-{name}` names.

### Route module layout

Each feature area is a package under `src/gotenberg_client/` with a consistent layout:

- `api.py`: the `*Api` class with factory methods that construct route objects (e.g. `chromium.html_to_pdf()` returns a `SyncHtmlToPdfRoute`, `pdf.pipe()` returns a `SyncPipeRoute`).
- `routes.py`: concrete route classes. Each defines an `ENDPOINT_URL` and composes mixins to gain its option-setting methods; route-specific methods like `.index()`, `.url()`, `.resource()`, `.add_file()` add inputs.
- `mixins.py` (where present): feature-area-specific option mixins.

Feature packages:

- `_chromium`: URL/HTML/Markdown to PDF, plus the three screenshot routes (which take no stages).
- `_libreoffice`: office document to PDF.
- `_pdf`: routes on PDFs the user already has. `pipe()` runs stages and returns a `GotenbergResponse`; the read routes (`info`, `validate`, `metadata`, `bookmarks`, `attachments`, `form`) take no stages and return a `dict` keyed by upload name, with `TypedDict` values from `responses.py`.

`_health.py` and `_version.py` are standalone read-only APIs.

### Stages

`stages/` holds the public stage classes (`Merge`, `Split`, `Remediate`, `SetMetadata`, `Encrypt`, `StampText`, `Sign`, `Render`, ...), grouped into private modules (`_merge_split.py`, `_metadata.py`, `_remediate.py`, `_security.py`, `_stamp.py`, `_other.py`) and re-exported from `stages/__init__.py`. `Stage` is a `Protocol` (`stages/_protocol.py`): any object with `to_stage(files: StageFiles) -> dict[str, JsonValue]` is a stage, so users can write their own without subclassing. A stage that references a file calls `files.add(...)` and puts the returned upload name in its JSON. Stage order and per-stage inputs are not validated client-side; Gotenberg answers 400. Stages are added to the Chromium conversion routes, the LibreOffice route, and `client.pdf.pipe()`. A new Gotenberg stage needs: the class, its export in `stages/__init__.py`, an entry in `docs/ref_stages.md`, and unit tests on its `to_stage()` output.

### The mixin/builder pattern

Routes are assembled from many small mixins so that shared Gotenberg options (page size, margins, cookies, wait conditions, archives, download-from, etc.) are defined once and mixed into every route that supports them. Cross-route mixins live in `_common/mixins.py`; Chromium-only ones in `_chromium/mixins.py`, LibreOffice ones in `_libreoffice/mixins.py`. Option methods use the upstream Gotenberg 9 field names (one method per upstream option). Every option method mutates `self._form_data` (or `self._headers` / `self._file_map`) and returns `Self`, enabling the fluent chaining seen in the README. Mixins use `# type: ignore[attr-defined]` because they reference `_form_data` etc. that only exist on the concrete route; this is intentional, not a bug to "fix."

### HTTP backends

`_http_backends/` abstracts the four supported libraries behind `SyncClientProtocol` / `AsyncClientProtocol` (`_protocols.py`). `make_sync_client` / `make_async_client` are factories selected by `BackendType` (`"httpx" | "httpx2" | "niquests" | "requests" | "auto"`). Backend modules are imported **lazily** inside the factory so users only pay the import cost (and only need to install) the backend they actually use. `"auto"` first picks the backend matching a custom `auth` object's module, otherwise prefers httpx, then niquests, then httpx2. `requests` is sync-only and raises if used for an async client. When touching request/response handling, keep all backends and the protocol in sync.

### Public API surface

`src/gotenberg_client/__init__.py` defines `__all__`, the supported public exports (clients, `GotenbergResponse`, `PdfMetadata`, error types, `HealthStatus`, `BackendType`, `AuthType`). Everything under a `_`-prefixed package is internal. Other public modules: `stages` (stage classes, `Stage`, `StageFiles`, `BookmarkEntry`), `options` (user-facing option enums/dataclasses such as `PdfAFormat`, `PageOrientation`, `CookieJar`, `Measurement`), and `responses` (`GotenbergResponse` and the read routes' `TypedDict`s such as `PdfInfo`, `PdfValidation`). `GotenbergResponse` is the single response type for every conversion and pipe `run()`: `.single()` for one file, `.files()` / `.extract_to()` for a zip, `.to_file()`, `.filename`. Errors are in `_errors.py`.

## Documentation

The docs site is MkDocs Material (`mkdocs.yml`, sources in `docs/`, API reference pages generated by `mkdocstrings` from docstrings). `docs/index.md` includes `README.md` as a snippet; the README links to the published site with absolute URLs, and `docs_hooks.py` rewrites them to local links at build time. Links to upstream documentation point at the Gotenberg 9 pages on `gotenberg.dev` (`/docs/chromium/...`, `/docs/libreoffice/...`, `/docs/pdf/<stage>`, `/docs/getting-started/...`, `/docs/system/...`), never the old single-page `/docs/routes#...` anchors or `/docs/8.x/...`. When a public method, stage or option changes, update `docs/routes.md` / `docs/usage.md` and, if it replaces a v1 feature, `docs/migrating-to-v2.md`.

## Conventions

- Every source file starts with the SPDX MPL-2.0 header block.
- Ruff is configured with a large rule set (line length 120, single-line isort imports, relative imports banned). Run `hatch fmt` rather than hand-formatting.
- mypy runs in strict mode (`disallow_any_expr`, `disallow_untyped_defs`, etc.) over `src/` only; tests are excluded. New code must be fully typed.
- Python 3.11 is the minimum, so `Self` comes from `typing` and `StrEnum` from `enum` directly.
- The version is single-sourced from `src/gotenberg_client/__about__.py`.
- Maintain `CHANGELOG.md` in keep-a-changelog format; CI validates it.
- Branch from and PR against `develop`, not `main`.
