# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
from dataclasses import dataclass
from typing import Literal

from gotenberg_client.stages._protocol import JsonValue
from gotenberg_client.stages._protocol import StageFiles


@dataclass(frozen=True, slots=True)
class EncryptPermissions:
    """
    What a reader without the owner password may do. Upstream allows each unless it is set to False.
    """

    print: bool | None = None
    print_high_quality: bool | None = None
    modify_content: bool | None = None
    extract_text: bool | None = None
    modify_annotations: bool | None = None
    fill_forms: bool | None = None
    assemble: bool | None = None

    def to_json(self) -> dict[str, JsonValue]:
        flags = {
            "print": self.print,
            "printHighQuality": self.print_high_quality,
            "modifyContent": self.modify_content,
            "extractText": self.extract_text,
            "modifyAnnotations": self.modify_annotations,
            "fillForms": self.fill_forms,
            "assemble": self.assemble,
        }
        return {key: value for key, value in flags.items() if value is not None}


@dataclass(frozen=True, slots=True)
class Encrypt:
    """
    Protect the PDF with passwords. Set `user_password`, `owner_password`, or both.

    https://gotenberg.dev/docs/pdf/encrypt

    Args:
        user_password (str | None): The password to open the PDF.
        owner_password (str | None): The password to lift the permissions.
        algorithm (Literal["aes256", "aes128", "rc4-128", "rc4-40"] | None): Upstream defaults to aes256.
        permissions (EncryptPermissions | None): What a reader without the owner password may do.
    """

    user_password: str | None = None
    owner_password: str | None = None
    algorithm: Literal["aes256", "aes128", "rc4-128", "rc4-40"] | None = None
    permissions: EncryptPermissions | None = None

    def __post_init__(self) -> None:
        if self.user_password is None and self.owner_password is None:
            msg = "Encrypt needs a user_password, an owner_password, or both"
            raise ValueError(msg)

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        stage: dict[str, JsonValue] = {"op": "encrypt"}
        if self.user_password is not None:
            stage["userPassword"] = self.user_password
        if self.owner_password is not None:
            stage["ownerPassword"] = self.owner_password
        if self.algorithm is not None:
            stage["algorithm"] = self.algorithm
        if self.permissions is not None:
            stage["permissions"] = self.permissions.to_json()
        return stage


@dataclass(frozen=True, slots=True)
class Decrypt:
    """
    Open encrypted PDFs and remove their encryption. Upstream requires this to be the first stage.

    https://gotenberg.dev/docs/pdf/decrypt

    Args:
        password (str | None): The password that opens the PDFs.
    """

    password: str | None = None

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        stage: dict[str, JsonValue] = {"op": "decrypt"}
        if self.password is not None:
            stage["password"] = self.password
        return stage
