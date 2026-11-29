from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gotenberg_client._http_backends._protocols import ResponseProtocol


class BaseClientError(Exception):
    """
    Base exception for any errors raised directly by this library.

    All custom exceptions in this library inherit from this class,
    allowing for more granular exception handling.
    """


class UnreachableCodeError(BaseClientError):
    """
    Raised when execution reaches code that should be unreachable.

    This exception indicates a logical error in the code flow,
    signaling that a branch of code that should never be executed was reached.

    This error is internal only, only for coverage/mypy
    """


class HttpStatusError(BaseClientError):
    """
    Raised when an HTTP request returns a non-2xx status code.

    This is the backend-independent replacement for httpx.HTTPStatusError.
    Catch this instead of httpx.HTTPStatusError to be backend-agnostic.

    Attributes:
        response (ResponseProtocol): The response that triggered this exception.
    """

    def __init__(self, *, response: "ResponseProtocol") -> None:
        super().__init__()
        self.response = response


class MaxRetriesExceededError(BaseClientError):
    """
    Raised if the number of retries exceeded the configured maximum.

    This exception occurs when an operation fails repeatedly and
    exhausts all retry attempts allowed by the configuration.

    Attributes:
        response (ResponseProtocol): The last failed response that triggered this exception.
    """

    def __init__(self, *, response: "ResponseProtocol") -> None:
        super().__init__()
        self.response = response


class CannotExtractHereError(BaseClientError):
    """
    Raised when extraction of a ZIP response cannot be performed at the specified location.
    """


class WrongResponseKindError(BaseClientError):
    """
    Raised when a response is accessed as the wrong kind.

    For example, asking a ZIP response for its single file, or a single file response for its ZIP members.
    The kind is decided only by the response's ``Content-Type``.
    """


class InvalidResponseError(BaseClientError):
    """
    Raised when Gotenberg answers a read route with a body that is not the JSON object it should be.
    """


class InvalidPdfRevisionError(BaseClientError):
    """
    Raised when attempting to set the PDF version using the metadata to an invalid value.
    """


class InvalidKeywordError(BaseClientError):
    """
    Raised when an invalid keyword is provided to the PDF metadata
    """


class NegativeWaitDurationError(BaseClientError):
    """
    Raised when a negative wait duration is provided as a waiting time.
    """
