# SPDX-FileCopyrightText: 2025-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
import json
import logging
from abc import ABC
from abc import abstractmethod
from asyncio import sleep as async_sleep
from collections.abc import Coroutine
from collections.abc import Iterable
from contextlib import ExitStack
from pathlib import Path
from time import sleep
from typing import Any
from typing import BinaryIO
from typing import Generic

from gotenberg_client._common import ClientT
from gotenberg_client._errors import HttpStatusError
from gotenberg_client._errors import MaxRetriesExceededError
from gotenberg_client._http_backends._protocols import AsyncClientProtocol
from gotenberg_client._http_backends._protocols import RequestFiles
from gotenberg_client._http_backends._protocols import ResponseProtocol
from gotenberg_client._http_backends._protocols import SyncClientProtocol
from gotenberg_client._typing_compat import Self
from gotenberg_client._utils import ForceMultipartList
from gotenberg_client._utils import guess_mime_type
from gotenberg_client.responses import GotenbergResponse
from gotenberg_client.stages._protocol import Stage

_WEBHOOK_URL_HEADER = "Gotenberg-Webhook-Url"
_WEBHOOK_EVENTS_URL_HEADER = "Gotenberg-Webhook-Events-Url"
_PATH_SEPARATORS = ("/", "\\")


def _require_plain_file_name(name: str) -> None:
    """
    Raise `ValueError` for an upload name that the server would not keep as given.

    Gotenberg keeps only the base name of an uploaded file, so `a/x.pdf` and `b/x.pdf` would both arrive as `x.pdf`
    and one would silently replace the other. A name with `/` or `\\`, and the names `.` and `..`, are rejected.
    """
    if any(separator in name for separator in _PATH_SEPARATORS) or name in {".", ".."}:
        msg = f"{name!r} is not a plain file name, upload names must not contain '/' or '\\' or be '.' or '..'"
        raise ValueError(msg)


class BaseRoute(ABC, Generic[ClientT]):
    """
    The base implementation of a Gotenberg API route.

    This abstract class provides shared functionality between all routes and common
    utilities for posting data and processing responses. It handles file management,
    form data, headers, and other common operations.

    A route is a plain builder, not a context manager. Files are only opened while a
    request attempt is in flight and are closed when that attempt ends, so each retry
    re-opens path inputs.

    Attributes:
        _client (ClientT): The HTTP client used to connect to Gotenberg.
        _route_url (str): The URL of the specific Gotenberg route.
        _log (logging.Logger): Logger for recording operations.
        _form_data (dict): Form data options to be sent to Gotenberg.
        _file_map (dict): Mapping of file names to their Path objects.
        _in_memory_resources (dict): Mapping of resource names to their content and MIME types.
    """

    def __init__(self, client: ClientT, route_url: str, log: logging.Logger) -> None:
        """
        Initialize a new BaseRoute instance.

        Args:
            client (ClientT): The HTTP client used to connect to Gotenberg.
            route_url (str): The URL of the specific Gotenberg route.
            log (logging.Logger): Logger for recording operations.
        """
        self._client = client
        self._route_url = route_url
        self._log = log
        # These are the options that will be set to Gotenberg.  Things like PDF/A
        self._form_data: dict[str, str] = {}
        # These are the names of files, mapping to their Path
        self._file_map: dict[str, Path] = {}
        # Additional in memory resources, mapping the referenced name to the content and an optional mimetype
        self._in_memory_resources: dict[str, tuple[str | BinaryIO, str | None]] = {}
        # ZIP files uploaded under the repeated `archives` form field
        self._archive_files: list[Path] = []
        # Any header that will also be sent
        self._headers: dict[str, str] = {}

    def _require_webhook_pair(self) -> None:
        """
        Raise `ValueError` if only one of the two webhook URL headers is set, which Gotenberg answers with a 400.

        The headers can come from the client or from the route. This runs at the top of `_post_data` and of
        `_post_data_with_retry`, ahead of the retry loop, and so before any request is sent.
        """
        names = {name.lower() for name in self._client.headers} | {name.lower() for name in self._headers}
        has_url = _WEBHOOK_URL_HEADER.lower() in names
        has_events = _WEBHOOK_EVENTS_URL_HEADER.lower() in names
        if has_url and not has_events:
            msg = (
                f"The {_WEBHOOK_EVENTS_URL_HEADER!r} header is required with {_WEBHOOK_URL_HEADER!r}, "
                "call `set_webhook_events_url` on the client"
            )
            raise ValueError(msg)
        if has_events and not has_url:
            msg = (
                f"The {_WEBHOOK_URL_HEADER!r} header is required with {_WEBHOOK_EVENTS_URL_HEADER!r}, "
                "call `add_webhook_url` on the client"
            )
            raise ValueError(msg)

    def _retry_decision(self, response: ResponseProtocol, attempt: int, max_retry_count: int) -> None:
        """
        Raise for a response that must not be retried, or log the server error that will be.

        Returns normally for a success, and for a server error (5xx) when attempts remain, which the caller
        retries after its wait.

        Raises:
            HttpStatusError: For a client error (4xx), straight away.
            MaxRetriesExceededError: For a server error (5xx) on the last attempt, chained to its `HttpStatusError`.
        """
        try:
            response.raise_for_status()
        except HttpStatusError as e:
            # Only a server error (5xx) is worth retrying, a client error (4xx) means the request itself is wrong
            if not e.response.is_server_error:
                raise
            if attempt >= max_retry_count:
                raise MaxRetriesExceededError(response=e.response, attempts=attempt) from e
            self._log.warning(f"Attempt {attempt} of {max_retry_count} failed, retrying: {e}", stacklevel=1)

    @staticmethod
    def _require_attempts(max_retry_count: int) -> None:
        if max_retry_count < 1:
            msg = f"max_retry_count must be at least 1, got {max_retry_count}"
            raise ValueError(msg)

    @abstractmethod
    def _post_data(self) -> ResponseProtocol | Coroutine[Any, Any, ResponseProtocol]:
        """
        Execute the configured route request against the Gotenberg server.

        This method sends the request with all configured files, form data, and headers
        to the Gotenberg API endpoint.

        Returns:
            ResponseProtocol or Coroutine[Any, Any, ResponseProtocol]: The HTTP response from Gotenberg
                or a coroutine that will return the response.

        Raises:
            HttpStatusError: If the HTTP request returns an error status code.
        """

    @abstractmethod
    def _post_data_with_retry(
        self,
        *,
        max_retry_count: int = 5,
        initial_retry_wait: float = 5.0,
        retry_scale: float = 2.0,
    ) -> ResponseProtocol | Coroutine[Any, Any, ResponseProtocol]:
        """
        Execute the route request with automatic retries for server errors.

        Gotenberg sometimes returns HTTP 503 errors even with valid inputs. This method
        implements an exponential backoff strategy to retry the request multiple times
        in case of server errors (5xx) and of transport errors (the request never got an answer,
        such as a refused connection or a timeout).

        With the defaults, up to 5 attempts are made, waiting 5s, 10s, 20s and then 40s between
        them. There is no wait after the last attempt.

        Building the request is not retried: an error raised while opening the inputs or while a
        stage's `to_stage` runs propagates unchanged, before any request is sent.

        Args:
            max_retry_count (int, optional): The number of attempts, at least 1. Defaults to 5.
            initial_retry_wait (float or int, optional): Wait in seconds after the first failed attempt.
                Defaults to 5.0.
            retry_scale (float or int, optional): Multiplier for wait time after each attempt. Defaults to 2.0.

        Returns:
            ResponseProtocol or Coroutine[Any, Any, ResponseProtocol]: The successful HTTP response or a
                coroutine that will return the response.

        Raises:
            MaxRetriesExceededError: If every attempt answered a server error (5xx).
            HttpStatusError: If the request fails with a client error (4xx).
            ValueError: If `max_retry_count` is below 1.
            Exception: The last transport error of the HTTP backend, unchanged, when every attempt failed
                with one.
        """

    @abstractmethod
    def run(
        self,
    ) -> GotenbergResponse | Coroutine[Any, Any, GotenbergResponse]:
        """
        Execute the API request to Gotenberg and process the response.

        This method sends the configured request to the Gotenberg service and returns
        the response, which is a single file or a ZIP archive depending on its Content-Type.

        Returns:
            GotenbergResponse or Coroutine: A response object containing
                the result from Gotenberg, or a coroutine that will return such an object.

        Raises:
            HttpStatusError: Any HTTP errors from the client will be raised.
        """

    @abstractmethod
    def run_with_retry(
        self,
        *,
        max_retry_count: int = 5,
        initial_retry_wait: float = 5.0,
        retry_scale: float = 2.0,
    ) -> GotenbergResponse | Coroutine[Any, Any, GotenbergResponse]:
        """
        Execute the API request with automatic retries and process the response.

        This method combines post_data_with_retry() with response processing to provide
        a complete operation with retry capability for server errors.

        See `_post_data_with_retry` for which failures are retried and the waits between attempts.

        Args:
            max_retry_count (int, optional): The number of attempts, at least 1. Defaults to 5.
            initial_retry_wait (float or int, optional): Wait in seconds after the first failed attempt.
                Defaults to 5.0.
            retry_scale (float or int, optional): Multiplier for wait time after each attempt. Defaults to 2.0.

        Returns:
            GotenbergResponse or Coroutine: A response object containing
                the result from Gotenberg, or a coroutine that will return such an object.

        Raises:
            MaxRetriesExceededError: If every attempt answered a server error (5xx).
            HttpStatusError: If the request fails with a client error (4xx).
            ValueError: If `max_retry_count` is below 1.
            Exception: The last transport error of the HTTP backend, unchanged, when every attempt failed
                with one.
        """

    def _build_request(self, stack: ExitStack) -> tuple[dict[str, str], RequestFiles]:
        """
        Build the form data and file uploads for one request attempt.

        Called once per attempt, so each retry rebuilds the request and re-opens path inputs.
        Mixins that add request content (such as `StagesMixin`) extend this and must not
        mutate the route's own state, which keeps every attempt identical.

        Args:
            stack (ExitStack): The stack scoped to the current request attempt.

        Returns:
            tuple[dict[str, str], RequestFiles]: The form fields and the file uploads.
        """
        return self._form_data, self._get_all_resources(stack)

    def _get_all_resources(self, stack: ExitStack) -> RequestFiles:
        """
        Prepare all file resources for upload to Gotenberg.

        Opens all provided files for multi-part uploads, registering each handle on the
        given stack so the caller closes them when the request attempt ends. Handles both
        file system files and in-memory resources.

        Args:
            stack (ExitStack): The stack scoped to the current request attempt.

        Returns:
            RequestFiles: A list of (field_name, file_entry) tuples suitable for use
                as the 'files' parameter in HTTP request methods. The list format allows
                multiple entries with the same field name (the archives).
        """
        resources: RequestFiles = []
        for filename, file_path in self._file_map.items():
            mime_type = guess_mime_type(file_path)
            if mime_type is not None:
                resources.append(
                    (filename, (filename, stack.enter_context(file_path.open("rb")), mime_type)),
                )
            else:  # pragma: no cover
                resources.append(
                    (filename, (filename, stack.enter_context(file_path.open("rb")))),
                )

        for resource_name, (data, mime_type) in self._in_memory_resources.items():
            # A retry sends the same stream again, which requests and niquests leave at its end after the first send
            if not isinstance(data, str) and data.seekable():
                data.seek(0)
            if mime_type is not None:
                resources.append((resource_name, (resource_name, data, mime_type)))
            else:
                resources.append((resource_name, (resource_name, data)))

        for archive_path in self._archive_files:
            mime_type = guess_mime_type(archive_path)
            if mime_type is not None:
                resources.append(
                    ("archives", (archive_path.name, stack.enter_context(archive_path.open("rb")), mime_type)),
                )
            else:  # pragma: no cover
                resources.append(("archives", (archive_path.name, stack.enter_context(archive_path.open("rb")))))

        return resources

    def _add_file_map(self, filepath: Path, *, name: str | None = None) -> None:
        """
        Add a file path to the file map for later processing.

        Args:
            filepath (Path): Path to the file to be uploaded.
            name (Optional[str], optional): Name to use for the file in the request.
                If None, the file's basename will be used. Defaults to None.
        """
        if name is None:
            name = filepath.name

        if name in self._file_map:  # pragma: no cover
            self._log.warning(f"{name} has already been provided, overwriting anyway")

        self._file_map[name] = filepath

    def _add_in_memory_file(self, data: str | BinaryIO, *, name: str, mime_type: str | None = None) -> None:
        """
        Add an in-memory file to the resources to be uploaded.

        Args:
            data (str or BinaryIO): The content of the file.
            name (str): Name to use for the file in the request.
            mime_type (Optional[str], optional): MIME type of the file. Defaults to None.
        """
        if name in self._in_memory_resources:  # pragma: no cover
            self._log.warning(f"{name} has already been provided, overwriting anyway")

        self._in_memory_resources[name] = (data, mime_type)

    def output_filename(self, filename: str) -> Self:
        """
        Set the desired output filename for the generated file.

        Sets the Gotenberg-Output-Filename header to control the output filename.
        See [documentation](https://gotenberg.dev/docs/getting-started/requests#name-the-result) for more details.

        Args:
            filename (str): The desired filename for the output file.

        Returns:
            Self: The route instance for method chaining.

        Note:
            This setting will only be applied for the current route instantiation.
        """
        self._headers.update({"Gotenberg-Output-Filename": filename})
        return self

    def trace_id(self, trace_id: str) -> Self:
        """
        Set a trace ID for request tracing in Gotenberg.

        Sets the Gotenberg-Trace header for request tracing.
        See [documentation](https://gotenberg.dev/docs/getting-started/requests#follow-a-request) for more details.

        Args:
            trace_id (str): The trace ID to use for the request.

        Returns:
            Self: The route instance for method chaining.

        Note:
            This setting will only be applied for the current route instantiation.
        """
        self._headers.update({"Gotenberg-Trace": trace_id})
        return self


class _RouteStageFiles:
    """
    The route-owned `StageFiles` for one request attempt.

    Upload names are `stage-{n}-{name}`, where `n` counts every file added by any stage of
    the route during this attempt, so two files with the same basename never collide. A new
    instance is made for each attempt and the stages run in the same order, so the names are
    identical on every retry.
    """

    def __init__(self, stack: ExitStack) -> None:
        self._stack = stack
        self._counter = 0
        self.resources: RequestFiles = []

    def add(self, source: Path | bytes | BinaryIO, *, name: str | None = None) -> str:
        if name is not None:
            _require_plain_file_name(name)
        self._counter += 1
        if isinstance(source, Path):
            upload_name = f"stage-{self._counter}-{name or source.name}"
            handle = self._stack.enter_context(source.open("rb"))
            mime_type = guess_mime_type(source)
            if mime_type is not None:
                self.resources.append((upload_name, (upload_name, handle, mime_type)))
            else:  # pragma: no cover
                self.resources.append((upload_name, (upload_name, handle)))
            return upload_name

        upload_name = f"stage-{self._counter}-{name or 'file'}"
        # A retry sends the same stream again, which some backends leave at its end after the first send
        if not isinstance(source, bytes) and source.seekable():
            source.seek(0)
        self.resources.append((upload_name, (upload_name, source)))
        return upload_name


class StagesMixin(BaseRoute[ClientT]):
    """
    Adds Gotenberg 9 post-processing stages to a route.

    Stages run on the server in the order they were added. At request build time each
    stage's `to_stage` is called with a route-owned `StageFiles`, the files the stages
    reference are uploaded under the names it returned, and the list is sent as the JSON
    form field `stages`. No `stages` field is sent when no stage was added.

    Stage order and per-stage inputs are not validated client-side: Gotenberg answers 400
    with a message naming the problem.
    """

    def __init__(self, client: ClientT, route_url: str, log: logging.Logger) -> None:
        super().__init__(client, route_url, log)
        self._stages: list[Stage] = []

    def add_stage(self, stage: Stage) -> Self:
        """
        Append a stage to run on the result.

        Args:
            stage (Stage): Any object with a `to_stage(files)` method.

        Returns:
            Self: The route instance for method chaining.
        """
        self._stages.append(stage)
        return self

    def add_stages(self, stages: Iterable[Stage]) -> Self:
        """
        Append several stages, in order, to run on the result.

        Args:
            stages (Iterable[Stage]): The stages to append. An empty iterable adds nothing.

        Returns:
            Self: The route instance for method chaining.
        """
        self._stages.extend(stages)
        return self

    def _build_request(self, stack: ExitStack) -> tuple[dict[str, str], RequestFiles]:
        form_data, files = super()._build_request(stack)
        if not self._stages:
            return form_data, files
        stage_files = _RouteStageFiles(stack)
        stages = [stage.to_stage(stage_files) for stage in self._stages]
        # Gotenberg needs multipart/form-data. A request with stages but no upload (such as a URL conversion) has an
        # empty file list, which every backend would encode as urlencoded, so force multipart.
        uploads = ForceMultipartList([*files, *stage_files.resources])  # type: ignore[misc]
        return {**form_data, "stages": json.dumps(stages)}, uploads


class SyncBaseRoute(BaseRoute[SyncClientProtocol]):
    """
    Synchronous implementation of the BaseRoute for the Gotenberg API.

    This class implements the BaseRoute abstract methods using synchronous HTTP
    requests.
    """

    def _post_data(self) -> ResponseProtocol:
        """
        Send the configured request data to the Gotenberg server synchronously.

        Executes a POST request with all configured files, form data, and headers
        to the Gotenberg API endpoint. Any file opened for this attempt is closed
        before returning, including when the request raises.

        Returns:
            ResponseProtocol: The HTTP response from Gotenberg.

        Raises:
            HttpStatusError: If the HTTP request returns an error status code.
        """
        self._require_webhook_pair()
        with ExitStack() as stack:
            form_data, files = self._build_request(stack)
            resp = self._client.post(
                url=self._route_url,
                headers=self._headers,
                data=form_data,
                files=files,
            )
        resp.raise_for_status()
        return resp

    def _post_data_with_retry(
        self,
        *,
        max_retry_count: int = 5,
        initial_retry_wait: float = 5.0,
        retry_scale: float = 2.0,
    ) -> ResponseProtocol:
        """
        Send the request to Gotenberg with automatic retries for server and transport errors.

        Each attempt builds the request in its own `ExitStack`, so path inputs are re-opened per
        attempt and closed when it ends, on every path. Only the `post` call itself is guarded for
        transport errors: an error raised while building the request propagates at once, without a
        request or a wait. See `BaseRoute._post_data_with_retry` for the full behavior.

        Args:
            max_retry_count (int, optional): The number of attempts, at least 1. Defaults to 5.
            initial_retry_wait (float or int, optional): Wait in seconds after the first failed attempt.
                Defaults to 5.0.
            retry_scale (float or int, optional): Multiplier for wait time after each attempt. Defaults to 2.0.

        Returns:
            ResponseProtocol: The successful HTTP response from Gotenberg.

        Raises:
            MaxRetriesExceededError: If every attempt answered a server error (5xx).
            HttpStatusError: If the request fails with a client error (4xx).
            ValueError: If `max_retry_count` is below 1.
            Exception: The last transport error of the HTTP backend, unchanged, when every attempt failed
                with one.
        """
        self._require_webhook_pair()
        self._require_attempts(max_retry_count)
        retry_time = initial_retry_wait
        attempt = 0

        while True:
            attempt += 1
            response: ResponseProtocol | None = None
            with ExitStack() as stack:
                form_data, files = self._build_request(stack)
                try:
                    response = self._client.post(
                        url=self._route_url,
                        headers=self._headers,
                        data=form_data,
                        files=files,
                    )
                except Exception as e:
                    # A transport error of the backend: each backend raises its own types. The last one propagates
                    # unchanged once no attempt is left.
                    if attempt >= max_retry_count:
                        raise
                    self._log.warning(f"Attempt {attempt} of {max_retry_count} failed, retrying: {e!r}", stacklevel=1)

            if response is not None:
                self._retry_decision(response, attempt, max_retry_count)
                if not response.is_server_error:
                    return response

            sleep(retry_time)
            retry_time = retry_time * retry_scale

    def run(self) -> GotenbergResponse:
        """
        Execute the API request to Gotenberg and process the response.

        Sends the request and returns the response, which is a single file or a ZIP
        archive depending on its Content-Type.

        Returns:
            GotenbergResponse: A response object containing the result.

        Raises:
            HttpStatusError: Any HTTP errors from the client will be raised.
        """
        response = self._post_data()
        return GotenbergResponse(response.status_code, response.headers, response.content)

    def run_with_retry(
        self,
        *,
        max_retry_count: int = 5,
        initial_retry_wait: float = 5.0,
        retry_scale: float = 2.0,
    ) -> GotenbergResponse:
        """
        Execute the API request with retries and process the response.

        Combines post_data_with_retry() with response processing to provide a complete
        operation with retry capability for server errors.

        Args:
            max_retry_count (int, optional): Maximum number of retry attempts. Defaults to 5.
            initial_retry_wait (float or int, optional): Initial wait time in seconds. Defaults to 5.0.
            retry_scale (float or int, optional): Multiplier for wait time after each attempt. Defaults to 2.0.

        Returns:
            GotenbergResponse: A response object containing the result.

        Raises:
            MaxRetriesExceededError: If all retry attempts fail with server errors.
            HttpStatusError: If the request fails with a client error (4xx).
        """
        response = self._post_data_with_retry(
            max_retry_count=max_retry_count,
            initial_retry_wait=initial_retry_wait,
            retry_scale=retry_scale,
        )
        return GotenbergResponse(response.status_code, response.headers, response.content)


class AsyncBaseRoute(BaseRoute[AsyncClientProtocol]):
    """
    Asynchronous implementation of the BaseRoute for the Gotenberg API.

    This class implements the BaseRoute abstract methods using asynchronous HTTP
    requests.
    """

    async def _post_data(self) -> ResponseProtocol:
        """
        Send the configured request data to the Gotenberg server asynchronously.

        Executes an asynchronous POST request with all configured files, form data,
        and headers to the Gotenberg API endpoint. Any file opened for this attempt
        is closed before returning, including when the request raises.

        Returns:
            ResponseProtocol: The HTTP response from Gotenberg.

        Raises:
            HttpStatusError: If the HTTP request returns an error status code.
        """
        self._require_webhook_pair()
        with ExitStack() as stack:
            form_data, files = self._build_request(stack)
            resp = await self._client.post(
                url=self._route_url,
                headers=self._headers,
                data=form_data,
                files=files,
            )
        resp.raise_for_status()
        return resp

    async def _post_data_with_retry(
        self,
        *,
        max_retry_count: int = 5,
        initial_retry_wait: float = 5.0,
        retry_scale: float = 2.0,
    ) -> ResponseProtocol:
        """
        Send the request to Gotenberg asynchronously with automatic retries for server and transport errors.

        Each attempt builds the request in its own `ExitStack`, so path inputs are re-opened per
        attempt and closed when it ends, on every path. Only the `post` call itself is guarded for
        transport errors: an error raised while building the request propagates at once, without a
        request or a wait. See `BaseRoute._post_data_with_retry` for the full behavior.

        Args:
            max_retry_count (int, optional): The number of attempts, at least 1. Defaults to 5.
            initial_retry_wait (float or int, optional): Wait in seconds after the first failed attempt.
                Defaults to 5.0.
            retry_scale (float or int, optional): Multiplier for wait time after each attempt. Defaults to 2.0.

        Returns:
            ResponseProtocol: The successful HTTP response from Gotenberg.

        Raises:
            MaxRetriesExceededError: If every attempt answered a server error (5xx).
            HttpStatusError: If the request fails with a client error (4xx).
            ValueError: If `max_retry_count` is below 1.
            Exception: The last transport error of the HTTP backend, unchanged, when every attempt failed
                with one.
        """
        self._require_webhook_pair()
        self._require_attempts(max_retry_count)
        retry_time = initial_retry_wait
        attempt = 0

        while True:
            attempt += 1
            response: ResponseProtocol | None = None
            with ExitStack() as stack:
                form_data, files = self._build_request(stack)
                try:
                    response = await self._client.post(
                        url=self._route_url,
                        headers=self._headers,
                        data=form_data,
                        files=files,
                    )
                except Exception as e:
                    # A transport error of the backend: each backend raises its own types. The last one propagates
                    # unchanged once no attempt is left.
                    if attempt >= max_retry_count:
                        raise
                    self._log.warning(f"Attempt {attempt} of {max_retry_count} failed, retrying: {e!r}", stacklevel=1)

            if response is not None:
                self._retry_decision(response, attempt, max_retry_count)
                if not response.is_server_error:
                    return response

            await async_sleep(retry_time)
            retry_time = retry_time * retry_scale

    async def run(self) -> GotenbergResponse:
        """
        Execute the asynchronous API request and process the response.

        Sends the request asynchronously and returns the response, which is a single
        file or a ZIP archive depending on its Content-Type.

        Returns:
            GotenbergResponse: A response object containing the result.

        Raises:
            HttpStatusError: Any HTTP errors from the client will be raised.
        """
        response = await self._post_data()
        return GotenbergResponse(response.status_code, response.headers, response.content)

    async def run_with_retry(
        self,
        *,
        max_retry_count: int = 5,
        initial_retry_wait: float = 5.0,
        retry_scale: float = 2.0,
    ) -> GotenbergResponse:
        """
        Execute the asynchronous API request with retries and process the response.

        Combines post_data_with_retry() with response processing to provide a complete
        asynchronous operation with retry capability for server errors.

        Args:
            max_retry_count (int, optional): Maximum number of retry attempts. Defaults to 5.
            initial_retry_wait (float or int, optional): Initial wait time in seconds. Defaults to 5.0.
            retry_scale (float or int, optional): Multiplier for wait time after each attempt. Defaults to 2.0.

        Returns:
            GotenbergResponse: A response object containing the result.

        Raises:
            MaxRetriesExceededError: If all retry attempts fail with server errors.
            HttpStatusError: If the request fails with a client error (4xx).
        """
        response = await self._post_data_with_retry(
            max_retry_count=max_retry_count,
            initial_retry_wait=initial_retry_wait,
            retry_scale=retry_scale,
        )
        return GotenbergResponse(response.status_code, response.headers, response.content)
