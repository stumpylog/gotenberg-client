# SPDX-FileCopyrightText: 2023-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
import logging
from abc import ABC
from abc import abstractmethod
from collections.abc import Coroutine
from contextlib import AbstractAsyncContextManager
from contextlib import AbstractContextManager
from types import TracebackType
from typing import Any
from typing import Generic
from typing import Literal
from typing import TypeVar
from typing import Union

from gotenberg_client.__about__ import __version__
from gotenberg_client._base import AsyncBaseApi
from gotenberg_client._base import SyncBaseApi
from gotenberg_client._chromium import AsyncChromiumApi
from gotenberg_client._chromium import SyncChromiumApi
from gotenberg_client._common import ClientT
from gotenberg_client._health import AsyncHealthCheckApi
from gotenberg_client._health import SyncHealthCheckApi
from gotenberg_client._http_backends import AsyncClientProtocol
from gotenberg_client._http_backends import AuthType
from gotenberg_client._http_backends import BackendType
from gotenberg_client._http_backends import SyncClientProtocol
from gotenberg_client._http_backends import make_async_client
from gotenberg_client._http_backends import make_sync_client
from gotenberg_client._libreoffice import AsyncLibreOfficeApi
from gotenberg_client._libreoffice import SyncLibreOfficeApi
from gotenberg_client._pdf import AsyncPdfApi
from gotenberg_client._pdf import SyncPdfApi
from gotenberg_client._version import AsyncVersionApi
from gotenberg_client._version import SyncVersionApi

SyncOrAsyncApiT = TypeVar("SyncOrAsyncApiT", bound=Union["SyncBaseApi", "AsyncBaseApi"])


class BaseGotenbergClient(ABC, Generic[ClientT, SyncOrAsyncApiT]):
    """
    Internal base class for Gotenberg clients.
    Provides core functionalities for handling HTTP clients and API integrations.
    """

    def __init__(
        self,
        host: str,
        user_agent: str = f"gotenberg-client/{__version__}",
        auth: AuthType = None,
        *,
        timeout: float = 30.0,
        log_level: int = logging.ERROR,
        http2: bool = True,
        backend: BackendType = "auto",
    ):
        """Create a client with optional authentication.

        ``auth`` accepts a (username, password) tuple, None, or authentication
        derived from the selected HTTP backend's native auth base class.
        Matching auth objects are passed through unchanged. With ``backend="auto"``,
        native auth selects its backend. An explicit backend must match the auth
        object; unsupported or mismatched auth raises TypeError.
        """
        # Configure the client
        self._client = self._get_client(host, timeout, user_agent, auth, http2=http2, backend=backend)

        # Set the log level
        logging.getLogger("httpx").setLevel(log_level)
        logging.getLogger("httpcore").setLevel(log_level)
        logging.getLogger("httpx2").setLevel(log_level)
        logging.getLogger("httpcore2").setLevel(log_level)
        self._log = logging.getLogger("gotenberg-client")
        self._log.setLevel(log_level)

    @staticmethod
    @abstractmethod
    def _get_client(
        base_url: str,
        timeout: float,
        user_agent: str,
        auth: AuthType = None,
        *,
        http2: bool,
        backend: BackendType,
    ) -> ClientT:  # pragma: no cover
        pass

    @abstractmethod
    def close(self) -> Coroutine[Any, Any, None] | None:
        """
        Close the underlying HTTP client connection.
        """

    @property
    @abstractmethod
    def chromium(self) -> SyncOrAsyncApiT:  # pragma: no cover
        pass

    @property
    @abstractmethod
    def libre_office(self) -> SyncOrAsyncApiT:  # pragma: no cover
        pass

    @property
    @abstractmethod
    def pdf(self) -> SyncOrAsyncApiT:  # pragma: no cover
        pass

    @property
    @abstractmethod
    def health(self) -> SyncOrAsyncApiT:  # pragma: no cover
        pass

    @property
    @abstractmethod
    def version(self) -> SyncOrAsyncApiT:  # pragma: no cover
        pass

    def add_headers(self, header: dict[str, str]) -> None:
        """
        Add custom headers to the request, such as authentication, etc

        Args:
            header (Dict[str, str]): A dictionary of header names and values to add.
        """
        self._client.headers.update(header)

    def add_webhook_url(self, url: str) -> None:
        """
        Configure the [webhook](https://gotenberg.dev/docs/webhook-download) URL value.

        Gotenberg uploads the result to this URL. It is required with `set_webhook_events_url`.

        Args:
            url (str): The URL to be used as the webhook endpoint.
        """
        self.add_headers({"Gotenberg-Webhook-Url": url})

    def set_webhook_events_url(self, url: str) -> None:
        """
        Configure the [webhook](https://gotenberg.dev/docs/webhook-download) events URL value.

        Gotenberg posts a `webhook.success` or `webhook.error` event to this URL once the result is uploaded.
        It is required with `add_webhook_url`: a request with one and not the other raises `ValueError` before it
        is sent.

        Args:
            url (str): The URL Gotenberg posts events to.
        """
        self.add_headers({"Gotenberg-Webhook-Events-Url": url})

    def set_webhook_http_method(self, method: Literal["POST", "PATCH", "PUT"]) -> None:
        """
        Set the HTTP method Gotenberg will use to call the webhook url.

        See [webhooks](https://gotenberg.dev/docs/webhook-download#the-upload).

        Args:
            method: The HTTP method to use.
        """
        self.add_headers({"Gotenberg-Webhook-Method": method})

    def set_webhook_extra_headers(self, extra_headers: dict[str, str]) -> None:
        """
        Add custom headers to the webhook request, such as authentication, etc.

        See [webhooks](https://gotenberg.dev/docs/webhook-download#authenticate-the-calls).

        Args:
            extra_headers (Dict[str, str]): A dictionary of additional headers to include in webhook calls.
        """
        from json import dumps  # noqa: PLC0415

        self.add_headers({"Gotenberg-Webhook-Extra-Http-Headers": dumps(extra_headers)})


class SyncGotenbergClient(AbstractContextManager, BaseGotenbergClient[SyncClientProtocol, SyncBaseApi]):
    """
    A synchronous client for interacting with a Gotenberg instance.

    This client provides methods to interact with various Gotenberg APIs, including:

      - [Chromium](https://gotenberg.dev/docs/getting-started/routes#chromium)
      - [Libreoffice](https://gotenberg.dev/docs/getting-started/routes#libreoffice)
      - [PDF](https://gotenberg.dev/docs/getting-started/routes#pdf-routes), for PDFs you already have
      - [Health](https://gotenberg.dev/docs/system/health)
      - [Version](https://gotenberg.dev/docs/system/version)
    """

    @staticmethod
    def _get_client(
        base_url: str,
        timeout: float,
        user_agent: str,
        auth: AuthType = None,
        *,
        http2: bool,
        backend: BackendType,
    ) -> SyncClientProtocol:
        """
        Create and configure an HTTP client for synchronous requests.
        """
        return make_sync_client(backend, base_url, timeout, user_agent, auth, http2=http2)

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        """
        Close the underlying HTTP client connection.
        """
        self._client.close()

    @property
    def chromium(self) -> SyncChromiumApi:
        """
        Returns a new instance for interacting with
        [Chromium](https://gotenberg.dev/docs/getting-started/routes#chromium) routes
        for the conversion of URLs, HTML, Markdown into PDFs and the generation of screenshots from those types
        """
        return SyncChromiumApi(self._client, self._log)

    @property
    def libre_office(self) -> SyncLibreOfficeApi:
        """
        Returns a new instance for interacting with
        [Libreoffice](https://gotenberg.dev/docs/getting-started/routes#libreoffice) routes
        for the conversion of a variety of office documents into PDFs
        """
        return SyncLibreOfficeApi(self._client, self._log)

    @property
    def pdf(self) -> SyncPdfApi:
        """
        Returns a new instance for interacting with the
        [PDF](https://gotenberg.dev/docs/getting-started/routes#pdf-routes) routes that work on PDFs you
        already have, such as pipe
        """
        return SyncPdfApi(self._client, self._log)

    @property
    def health(self) -> SyncHealthCheckApi:
        """
        Returns a new instance for reading the [Health](https://gotenberg.dev/docs/system/health) route
        """
        return SyncHealthCheckApi(self._client, self._log)

    @property
    def version(self) -> SyncVersionApi:
        """
        Returns a new instance for reading the
        [Version](https://gotenberg.dev/docs/system/version) route
        """
        return SyncVersionApi(self._client, self._log)


class AsyncGotenbergClient(AbstractAsyncContextManager, BaseGotenbergClient[AsyncClientProtocol, AsyncBaseApi]):
    """
    An asynchronous client for interacting with a Gotenberg instance.

    This client provides methods to interact with various Gotenberg APIs, including:

      - [Chromium](https://gotenberg.dev/docs/getting-started/routes#chromium)
      - [Libreoffice](https://gotenberg.dev/docs/getting-started/routes#libreoffice)
      - [PDF](https://gotenberg.dev/docs/getting-started/routes#pdf-routes), for PDFs you already have
      - [Health](https://gotenberg.dev/docs/system/health)
      - [Version](https://gotenberg.dev/docs/system/version)
    """

    @staticmethod
    def _get_client(
        base_url: str,
        timeout: float,
        user_agent: str,
        auth: AuthType = None,
        *,
        http2: bool,
        backend: BackendType,
    ) -> AsyncClientProtocol:
        """
        Create and configure an HTTP client for asynchronous requests.
        """
        return make_async_client(backend, base_url, timeout, user_agent, auth, http2=http2)

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.close()

    async def close(self) -> None:
        """
        Close the underlying asynchronous HTTP client connection.
        """
        await self._client.aclose()

    @property
    def chromium(self) -> AsyncChromiumApi:
        """
        Returns a new instance for interacting with
        [Chromium](https://gotenberg.dev/docs/getting-started/routes#chromium) routes
        for the conversion of URLs, HTML, Markdown into PDFs and the generation of screenshots from those types
        """
        return AsyncChromiumApi(self._client, self._log)

    @property
    def libre_office(self) -> AsyncLibreOfficeApi:
        """
        Returns a new instance for interacting with
        [Libreoffice](https://gotenberg.dev/docs/getting-started/routes#libreoffice) routes
        for the conversion of a variety of office documents into PDFs
        """
        return AsyncLibreOfficeApi(self._client, self._log)

    @property
    def pdf(self) -> AsyncPdfApi:
        """
        Returns a new instance for interacting with the
        [PDF](https://gotenberg.dev/docs/getting-started/routes#pdf-routes) routes that work on PDFs you
        already have, such as pipe
        """
        return AsyncPdfApi(self._client, self._log)

    @property
    def health(self) -> AsyncHealthCheckApi:
        """
        Returns a new instance for reading the [Health](https://gotenberg.dev/docs/system/health) route
        """
        return AsyncHealthCheckApi(self._client, self._log)

    @property
    def version(self) -> AsyncVersionApi:
        """
        Returns a new instance for reading the
        [Version](https://gotenberg.dev/docs/system/version) route
        """
        return AsyncVersionApi(self._client, self._log)


GotenbergClient = SyncGotenbergClient
