from typing import TYPE_CHECKING
from typing import Final

if TYPE_CHECKING:
    from gotenberg_client._http_backends._protocols import ResponseProtocol

# How much of the response body an error message quotes
_MAX_BODY_CHARS: Final = 1000


def _describe_response(response: "ResponseProtocol") -> str:
    """
    Describes a response by its status code and its body, the message Gotenberg wrote, decoded leniently.

    Only the server's own body is quoted, never the request, so no header or credential of the request leaks into
    the message. A body longer than `_MAX_BODY_CHARS` characters is cut and marked `[truncated]`.
    """
    body = response.content.decode("utf-8", errors="replace").strip()
    if not body:
        return f"Gotenberg answered {response.status_code} with an empty body"
    if len(body) > _MAX_BODY_CHARS:
        body = f"{body[:_MAX_BODY_CHARS]} [truncated]"
    return f"Gotenberg answered {response.status_code}: {body}"


class BaseClientError(Exception):
    """
    Base exception for any errors raised directly by this library.

    All custom exceptions in this library inherit from this class,
    allowing for more granular exception handling.
    """


class HttpStatusError(BaseClientError):
    """
    Raised when an HTTP request returns a non-2xx status code.

    This is the backend-independent replacement for httpx.HTTPStatusError.
    Catch this instead of httpx.HTTPStatusError to be backend-agnostic.

    Its message is the status code and the body Gotenberg answered, such as
    `Gotenberg answered 400: Invalid form data: ...`, with the body cut after 1000 characters.

    Attributes:
        response (ResponseProtocol): The response that triggered this exception.
    """

    def __init__(self, *, response: "ResponseProtocol") -> None:
        super().__init__(_describe_response(response))
        self.response = response


class MaxRetriesExceededError(BaseClientError):
    """
    Raised if the number of retries exceeded the configured maximum.

    This exception occurs when every attempt answered a server error (5xx). Its message names the
    number of attempts and the last answer, such as
    `Gave up after 5 attempts, Gotenberg answered 503: ...`, and its `__cause__` is the
    `HttpStatusError` of the last attempt.

    Attributes:
        response (ResponseProtocol): The last failed response that triggered this exception.
        attempts (int | None): How many attempts were made, when known.
    """

    def __init__(self, *, response: "ResponseProtocol", attempts: int | None = None) -> None:
        described = _describe_response(response)
        prefix = f"Gave up after {attempts} attempts" if attempts is not None else "Gave up retrying"
        super().__init__(f"{prefix}, {described}")
        self.response = response
        self.attempts = attempts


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
    Raised when Gotenberg answers with a body that does not match what the response should hold.

    For example, a read route answering something other than the JSON object it should, or a ZIP response whose
    body is not a readable ZIP archive or holds two members with the same name.
    """


class NegativeWaitDurationError(BaseClientError):
    """
    Raised when a negative wait duration is provided as a waiting time.
    """
