# Usage

## Installation

An HTTP backend is required. Pick the one that suits your project:

```console
pip install "gotenberg-client[httpx]"      # recommended, HTTP/2 and async support
pip install "gotenberg-client[httpx2]"     # alternative, HTTP/2 and async support
pip install "gotenberg-client[niquests]"   # alternative, HTTP/2 and async support
pip install "gotenberg-client[requests]"   # sync-only
```

## How

All the routes and options from the Gotenberg routes are implemented, with the exception of the Prometheus metrics endpoint and the debug route. All the routes use the same format and general idea.

1. First, you add the file or files you want to process
1. Then, configure the endpoint with its various options the route supports, including any [stages](#stages) to run on the resulting PDF
1. Finally, run the route and receive your resulting file

- The result is a `GotenbergResponse` holding a single file (a PDF, or an image) or a ZIP archive, depending on the endpoint and its configuration. Endpoints which handle multiple files, but don't merge them, return a ZIP archive of the resulting PDFs

Coming from v1? See [Migrating from v1 to v2](migrating-to-v2.md).

## Client

First, you obtain a `GotenbergClient`. As seen below, the host where Gotenberg can be
found is required, with optional configuration of global timeouts, the log level (for
this library and the underlying HTTP library) as well as control over the HTTP backend
and HTTP/2 usage.

```python
class GotenbergClient:

    def __init__(
        self,
        host: str,
        user_agent: str = "gotenberg-client/<version>",
        auth: AuthType = None,
        *,
        timeout: float = 30.0,
        log_level: int = logging.ERROR,
        http2: bool = True,
        backend: BackendType = "auto",
    ):
        ....
```

The `backend` parameter selects the HTTP library used to communicate with Gotenberg:

| Value              | Behaviour                                                                                |
| ------------------ | ---------------------------------------------------------------------------------------- |
| `"auto"` (default) | Select the native auth object's backend, otherwise try httpx, niquests, then httpx2      |
| `"httpx"`          | Always use httpx (install with `pip install "gotenberg-client[httpx]"`)                  |
| `"httpx2"`         | Always use httpx2 (install with `pip install "gotenberg-client[httpx2]"`)                |
| `"niquests"`       | Always use niquests (install with `pip install "gotenberg-client[niquests]"`)            |
| `"requests"`       | Always use requests (sync-only; install with `pip install "gotenberg-client[requests]"`) |

## Authentication

The `auth` parameter accepts a `(username, password)` tuple for HTTP Basic Authentication
with every backend. Omit it or pass `None` to use the backend's default authentication
behavior:

```python
with GotenbergClient("http://localhost:3000", auth=("user", "secret")) as client:
    ...
```

You can also pass an instance of your selected backend's native authentication base
class. The client validates its type before constructing the backend client and passes
matching authentication through unchanged:

| Backend                           | Native authentication                                                                           | Client support                                            |
| --------------------------------- | ----------------------------------------------------------------------------------------------- | --------------------------------------------------------- |
| `"httpx"`                         | `httpx.Auth`, including `BasicAuth`, `DigestAuth`, and custom subclasses                        | Sync and async; custom flows must support the chosen mode |
| `"httpx2"`                        | `httpx2.Auth` and subclasses                                                                    | Sync and async; custom flows must support the chosen mode |
| `"requests"`                      | `requests.auth.AuthBase` and subclasses                                                         | Sync only                                                 |
| `"niquests"`                      | `niquests.auth.AuthBase` and subclasses                                                         | Sync and async                                            |
| `"niquests"` with an async client | `niquests.auth.AsyncAuthBase` and subclasses, where supported by the installed Niquests version | Async only                                                |

With `backend="auto"`, a native auth object selects its backend. This also works for
custom subclasses defined in your application or a third-party package, by inspecting
their native base classes. With a username/password tuple or `None`, auto-selection tries
httpx, then niquests, then httpx2 as before.

You can set `backend=` explicitly to choose a backend. Native auth objects belong to
their backend; they are not interchangeable between backends. A mismatched object raises
a `TypeError` identifying the backend and expected authentication types. Malformed
username/password tuples and other unsupported values also raise `TypeError`.
Requests authentication selects the sync-only Requests backend, so using it with
`AsyncGotenbergClient` raises `ValueError`, including in auto mode.

For custom authentication, subclass the selected backend's auth base class. Bare callables
are not accepted. See the [Niquests authentication API](https://niquests.readthedocs.io/en/latest/api.html#authentication)
and [Requests custom authentication guide](https://requests.readthedocs.io/en/latest/user/advanced/#custom-authentication).

```python
import httpx

from gotenberg_client import AsyncGotenbergClient, SyncGotenbergClient

auth = httpx.DigestAuth("user", "secret")  # Or your own httpx.Auth subclass

with SyncGotenbergClient("https://gotenberg.example", backend="httpx", auth=auth) as client:
    ...

async with AsyncGotenbergClient("https://gotenberg.example", backend="httpx", auth=auth) as client:
    ...
```

For multipart request signing with a custom `httpx.Auth`, set
`requires_request_body = True` on the auth class. HTTPX then buffers the complete encoded
multipart body before calling `auth_flow()`, making it available as `request.content` in
both sync and async clients. This includes form fields, uploaded files, and multipart
boundaries. The body is sent intact after authentication. For custom `sync_auth_flow()`
or `async_auth_flow()` overrides, manage body reads with `request.read()` or
`await request.aread()` as needed. See [HTTPX custom authentication](https://www.python-httpx.org/advanced/authentication/#custom-authentication-schemes).
Body buffering uses memory proportional to the encoded upload size. Requests and Niquests
prepare multipart uploads before invoking authentication, exposing the encoded body as
`PreparedRequest.body`.

For static type checking, the public `AuthType` alias is a union of `(username, password)`
tuples, `None`, and the native auth base classes listed above. At runtime it uses
`tuple[str, str] | object | None`, allowing `typing.get_type_hints()` to resolve client
annotations without importing optional backends. Runtime validation enforces the native
auth classes and rejects foreign-backend auth or Niquests async auth used with a
synchronous client.

## Client lifetime

The client should live as long as you will be communicating with Gotenberg as this
allows the connection to remain open, saving some time to re-negotiate a connection.

To ensure proper cleanup of connection, it is suggested to use the client as a context
manager. If not using as a context manager, the user should call `.close()`, preferably
inside a `finally` block.

Routes are not context managers. A route opens the files it uploads only while a request is in flight and closes them when the request finishes, including when it fails.

## Routes

The library supports all the [routes](https://gotenberg.dev/docs/getting-started/routes) defined
by the Gotenberg API, with the exception of the Prometheus metrics endpoint.

To utilize a route, you first select the module which provides it, then the actual
operation to carry out. For example, using Chromium to convert HTML into a PDF would
look like this:

```python
with GotenbergClient("http://localhost:3000") as client:
    route = client.chromium.html_to_pdf()
    ...
```

The exact options of each route vary, according to the Gotenberg documentation. Many
routes share some common options, such as controlling page size or setting the PDF/A
format output.

Configuration of a route will always return the the route, allowing chaining of
configuration, as seen here:

```python
from pathlib import Path

from gotenberg_client import GotenbergClient
from gotenberg_client.constants import A4

with GotenbergClient("http://localhost:3000") as client:
    route = client.chromium.markdown_to_pdf()
    response = (
        route.index(Path("main.html"))
        .markdown_file(Path("readme.md"))
        .size(A4)
        .resource(Path("styles.css"))
        .fail_on_console_exceptions(fail=True)
        .run()
    )
```

Once all configuration is completed, call `.run()`. This sends the request to Gotenberg
with all configured files and form data. It returns a `GotenbergResponse`, holding either a single
PDF or image (`single()`) or a ZIP archive when multiple output files are produced (`files()`),
as reported by the response's `Content-Type` (`is_zip`).

For more details, see the [routes](routes.md) page for a detailed breakdown of the
implemented routes, and the linkage to the Gotenberg route documentation.

## Stages

Gotenberg 9 does its PDF post-processing with an ordered list of stages. A stage is a small object from `gotenberg_client.stages`: `Merge`, `Split`, `Remediate`, `SetMetadata`, `Encrypt`, `StampText` and 20 more. Add them to the Chromium conversion routes, to the LibreOffice route, or to `client.pdf.pipe()` for PDFs you already have. The screenshot routes take no stages. Gotenberg runs the stages in the order they were added. The [migration guide](migrating-to-v2.md#index-how-to-find-the-stage-for-x) has an index from task to stage, and the [stage reference](ref_stages.md) lists every field.

`add_stage()` appends one stage and `add_stages()` appends several, both return the route:

```python
from pathlib import Path

from gotenberg_client import GotenbergClient
from gotenberg_client.options import PdfAFormat
from gotenberg_client.stages import Encrypt
from gotenberg_client.stages import Remediate
from gotenberg_client.stages import SetMetadata

with GotenbergClient("http://localhost:3000") as client:
    response = (
        client.chromium.html_to_pdf()
        .index(Path("index.html"))
        .add_stage(SetMetadata(title="Quarterly report"))
        .add_stages([Remediate(PdfAFormat.A2b), Encrypt(owner_password="secret")])
        .run()
    )
    response.to_file(Path("report.pdf"))
```

For PDFs you already have, add them to `client.pdf.pipe()`. The input names pass through unchanged, and Gotenberg orders inputs by the alphanumeric upload name, so use `name=` to control the order a `Merge` joins them in:

```python
from pathlib import Path

from gotenberg_client import GotenbergClient
from gotenberg_client.stages import Merge
from gotenberg_client.stages import Rotate

with GotenbergClient("http://localhost:3000") as client:
    response = (
        client.pdf.pipe()
        .add_file(Path("report.pdf"), name="1-report.pdf")
        .add_file(Path("annex.pdf"), name="2-annex.pdf")
        .add_stages([Merge(), Rotate(angle=90, pages="1")])
        .run()
    )
    response.to_file(Path("merged.pdf"))
```

### Ordering rules

The client does not check the order of stages or the number of inputs a stage expects. A mistake comes back from Gotenberg as a 400, which raises `HttpStatusError`, with a message naming the problem, such as `stage 1: "decrypt" must be the first stage`. The rules Gotenberg enforces:

- `Decrypt` must be the first stage.
- `Render` must be the last stage.
- At most one each of `Remediate`, `Encrypt`, `Sign` and `Timestamp`.
- `Remediate` must come before `Encrypt` and `Sign`.
- `Encrypt` must come before `Sign`.
- `Sign` must come after `Remediate` and `Encrypt`, and only a `Timestamp` may follow it.
- `Timestamp` must come after `Sign` if there is one.
- `Optimize` answers 400 for a signed PDF, and for an encrypted one unless the stages decrypt or encrypt it.

A stage that makes several files, such as `Split`, makes the stages after it run on each part, and the response is a ZIP when several PDFs come out, so call `response.files()` for those and `response.single()` otherwise. `Remediate` sets the `Gotenberg-Remediation-Residual` header, the number of violations left: `response.remediation_residual` is `0` when the PDF conforms.

### Your own stage

A stage is any object with a `to_stage(files)` method that returns the stage's JSON object. No base class is needed, so a stage that Gotenberg adds before this client does can be a few lines. A stage that references an uploaded file calls `files.add(path_or_bytes)` and puts the returned upload name in its JSON.

```python
from dataclasses import dataclass

from gotenberg_client.stages import JsonValue
from gotenberg_client.stages import StageFiles


@dataclass(frozen=True)
class Watermark:
    text: str

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:
        return {"op": "stamp-text", "text": self.text}
```

## Webhooks

Gotenberg supports [webhooks](https://gotenberg.dev/docs/webhook-download#send-a-webhook). Instead of waiting for the response, Gotenberg POSTs the result to a URL you provide. Configure webhooks on the client before making requests:

```python
from gotenberg_client import GotenbergClient
from pathlib import Path

with GotenbergClient("http://localhost:3000") as client:
    client.add_webhook_url("https://my-service.example.com/webhook/result")
    client.set_webhook_events_url("https://my-service.example.com/webhook/events")
    client.set_webhook_http_method("POST")  # "POST", "PATCH", or "PUT"
    client.set_webhook_extra_headers({"Authorization": "Bearer my-token"})

    route = client.chromium.html_to_pdf()
    route.index(Path("index.html")).run()
    # Gotenberg processes the request asynchronously and POSTs to the webhook URL
```

Webhook configuration methods on the client:

| Method                               | Description                                                                                      |
| ------------------------------------ | ------------------------------------------------------------------------------------------------ |
| `add_webhook_url(url)`               | URL Gotenberg will upload the result to                                                          |
| `set_webhook_events_url(url)`        | URL Gotenberg will post `webhook.success` and `webhook.error` events to, required with the above |
| `set_webhook_http_method(method)`    | HTTP method for the upload (`"POST"`, `"PATCH"`, or `"PUT"`)                                     |
| `set_webhook_extra_headers(headers)` | Additional headers to include in webhook requests (e.g. auth)                                    |

Gotenberg 9 requires the webhook URL and the events URL together. Sending one without the other raises `ValueError` before any request is made.

Webhook headers set on the client are sent with every request the client makes, and the PDF read routes (`info`, `validate`, `metadata`, `bookmarks`, `attachments` and `form`) reject them: Gotenberg answers 400. Use a separate client, without webhook headers, for the read routes.

## Error handling

HTTP errors (non-2xx responses) raise `HttpStatusError`, which is exported from
`gotenberg_client` and is independent of the selected HTTP backend:

```python
from pathlib import Path

from gotenberg_client import GotenbergClient, HttpStatusError

with GotenbergClient("http://localhost:3000") as client:
    route = client.chromium.html_to_pdf()
    try:
        resp = route.index(Path("index.html")).run()
    except HttpStatusError as e:
        print(f"Gotenberg returned {e.response.status_code}")
        print(str(e))
```

The message of the error, `str(e)`, is the status code and the body Gotenberg answered, which names the problem. For a pipe request whose stages are in the wrong order it reads `Gotenberg answered 400: Invalid form data: form field 'stages' is invalid: stage 1: "decrypt" must be the first stage`. A body longer than 1000 characters is cut and ends with `[truncated]`, and the full body stays in `e.response.content`.

If you were previously catching `httpx.HTTPStatusError`, update to `HttpStatusError`
when upgrading to this version.

Transient server errors (5xx) can be retried automatically using `.run_with_retry()`,
which raises `MaxRetriesExceededError` after all attempts are exhausted:

```python
from pathlib import Path

from gotenberg_client import GotenbergClient, MaxRetriesExceededError

with GotenbergClient("http://localhost:3000") as client:
    route = client.chromium.html_to_pdf()
    try:
        resp = route.index(Path("index.html")).run_with_retry(
            max_retry_count=5,  # number of attempts (default: 5)
            initial_retry_wait=5.0,  # seconds before first retry (default: 5.0)
            retry_scale=2.0,  # multiplier applied after each attempt (default: 2.0)
        )
    except MaxRetriesExceededError as e:
        print(f"Gave up after {e.attempts} attempts, last status: {e.response.status_code}")
        print(str(e))  # Gave up after 5 attempts, Gotenberg answered 503: ...
```

With the defaults, up to 5 attempts are made, waiting 5 s, 10 s, 20 s and then 40 s between them, with no wait after the last attempt. `max_retry_count` must be at least 1.

What is retried:

- A 5xx answer is retried. When the last attempt also answers 5xx, `MaxRetriesExceededError` is raised, with the last `HttpStatusError` as its `__cause__`.
- A 4xx answer raises `HttpStatusError` immediately, without a retry.
- A transport error, when the request got no answer at all (such as a refused connection or a timeout), is retried too. When the last attempt also fails this way, that last error of the HTTP backend propagates unchanged, such as `httpx.ConnectError`, just as `run()` raises it.
- An error raised while building the request, such as `FileNotFoundError` for a missing input file or an exception from your own stage's `to_stage`, propagates at once, before any request is sent and without a wait.
