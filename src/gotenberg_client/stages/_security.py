# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
from dataclasses import dataclass
from dataclasses import field
from pathlib import Path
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

    Upstream allows at most one encrypt stage, and it must come before sign.

    Args:
        user_password (str | None): The password to open the PDF.
        owner_password (str | None): The password to lift the permissions.
        algorithm (Literal["aes256", "aes128", "rc4-128", "rc4-40"] | None): Upstream defaults to aes256.
        permissions (EncryptPermissions | None): What a reader without the owner password may do.
    """

    user_password: str | None = field(default=None, repr=False)
    owner_password: str | None = field(default=None, repr=False)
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

    password: str | None = field(default=None, repr=False)

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        stage: dict[str, JsonValue] = {"op": "decrypt"}
        if self.password is not None:
            stage["password"] = self.password
        return stage


def _check_tsa(stage: str, url: str | None) -> None:
    if url is not None and not url.startswith(("http://", "https://")):
        msg = f"{stage} 'timestamp_url' must be an http:// or https:// URL"
        raise ValueError(msg)


@dataclass(frozen=True, slots=True)
class Sign:
    """
    Sign the PDF with a certificate you upload.

    https://gotenberg.dev/docs/pdf/sign

    Upstream allows at most one sign stage, and it must come after remediate and encrypt. Only a
    timestamp stage may follow it.

    Args:
        certificate (Path | bytes): A PKCS#12 file, or a PEM certificate with `key`.
        key (Path | bytes | None): The PEM private key that goes with a PEM certificate.
        certificate_password (str | None): The password that opens a PKCS#12 certificate.
        reason (str | None): Why the PDF is signed.
        location (str | None): Where it is signed.
        contact_info (str | None): How to reach the signer.
        name (str | None): The signer's name.
        pades (bool | None): Make a PAdES signature, the format eIDAS recognizes. Upstream defaults to False.
        timestamp_url (str | None): An RFC 3161 timestamp authority to timestamp the signature with.
    """

    certificate: Path | bytes = field(repr=False)
    key: Path | bytes | None = field(default=None, repr=False)
    certificate_password: str | None = field(default=None, repr=False)
    reason: str | None = None
    location: str | None = None
    contact_info: str | None = None
    name: str | None = None
    pades: bool | None = None
    timestamp_url: str | None = None

    def __post_init__(self) -> None:
        _check_tsa("Sign", self.timestamp_url)

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:
        stage: dict[str, JsonValue] = {"op": "sign", "certificate": files.add(self.certificate)}
        if self.key is not None:
            stage["key"] = files.add(self.key)
        optional: dict[str, str | bool | None] = {
            "certificatePassword": self.certificate_password,
            "reason": self.reason,
            "location": self.location,
            "contactInfo": self.contact_info,
            "name": self.name,
            "pades": self.pades,
            "timestampUrl": self.timestamp_url,
        }
        stage.update({key: value for key, value in optional.items() if value is not None})
        return stage


@dataclass(frozen=True, slots=True)
class Timestamp:
    """
    Add a document timestamp from an RFC 3161 timestamp authority: proof the PDF existed, unchanged, at that time.

    https://gotenberg.dev/docs/pdf/timestamp

    Upstream allows at most one timestamp stage, and it must come after sign if there is one.

    Args:
        timestamp_url (str): The authority's `http://` or `https://` URL.
    """

    timestamp_url: str

    def __post_init__(self) -> None:
        _check_tsa("Timestamp", self.timestamp_url)

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        return {"op": "timestamp", "timestampUrl": self.timestamp_url}
