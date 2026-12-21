# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
from pathlib import Path
from typing import BinaryIO
from typing import Protocol
from typing import TypeAlias

# A value that serializes to JSON: the type of every value in a stage's dictionary
JsonValue: TypeAlias = "str | int | float | bool | list[JsonValue] | dict[str, JsonValue] | None"


class StageFiles(Protocol):
    """
    The upload registry a route hands to each stage while it builds a request.

    A stage that references a file (an attachment, a stamp image, Factur-X XML) calls `add`
    with the file and puts the returned upload name in its JSON. The route owns the
    multipart upload and keeps every upload name unique.
    """

    def add(self, source: Path | bytes | BinaryIO, *, name: str | None = None) -> str:
        """
        Upload a file alongside the request and return the name it is uploaded under.

        Args:
            source (Path | bytes | BinaryIO): The file to upload. A path is opened for
                each request attempt and closed when the attempt ends.
            name (str | None, optional): The base name to use. Defaults to the path's
                basename, or `file` for bytes and streams. It must not contain `/` or `\\`,
                since Gotenberg keeps only the base name of an upload.

        Returns:
            str: The unique upload name, for example `stage-1-annex.pdf`.

        Raises:
            ValueError: If `name` contains `/` or `\\`.
        """
        ...  # pragma: no cover


class Stage(Protocol):
    """
    A Gotenberg 9 post-processing stage.

    Any object with a matching `to_stage` method is a stage: no base class is required, so
    a stage upstream adds before this client does can be written in a few lines.
    """

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:
        """
        Build this stage's JSON object, such as `{"op": "merge"}`.

        Called once per request attempt, in the order stages were added to the route.

        Args:
            files (StageFiles): Registers files the stage references and returns their upload names.

        Returns:
            dict[str, JsonValue]: The stage's entry in the `stages` form field.
        """
        ...  # pragma: no cover
