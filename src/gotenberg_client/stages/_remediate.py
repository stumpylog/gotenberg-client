# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from gotenberg_client.options import FacturXLevel
from gotenberg_client.options import PdfAFormat
from gotenberg_client.options import PdfUaFormat
from gotenberg_client.stages._protocol import JsonValue
from gotenberg_client.stages._protocol import StageFiles

RemediationProfile = PdfAFormat | PdfUaFormat | Literal["Factur-X"]


@dataclass(frozen=True, slots=True)
class Remediate:
    """
    Repair the PDF until it conforms to a profile, or to a PDF/A profile and a PDF/UA one together.

    https://gotenberg.dev/docs/pdf/remediate

    Upstream allows at most one remediate stage, and it must come before encrypt and sign. The response
    carries a `Gotenberg-Remediation-Residual` header counting the violations left: 0 means it conforms.

    Pass a single profile, or a sequence pairing a PDF/A profile (or `Factur-X`) with the PDF/UA profile of its
    PDF version: PDF/A-1 to PDF/A-3 with `PdfUaFormat.UA1`, PDF/A-4 with `PdfUaFormat.UA2`.

    Args:
        profile (RemediationProfile | Sequence[RemediationProfile]): The profile, or profiles, to conform to.
        language (str | None): The document's language as a BCP 47 tag. Upstream defaults to `en`.
        aggressive (bool | None): Allow fixes that may change how pages look. Upstream defaults to False.
        figure_alt_text (str | None): The alternate text for figures that lack one.
        xml (Path | bytes | None): Factur-X only: the invoice XML to embed. Needs `level`.
        level (FacturXLevel | None): The Factur-X level, required with `xml`.
        document_type (str | None): Factur-X with `xml`: the document type written in the metadata. Upstream
            defaults to `INVOICE`.
    """

    profile: RemediationProfile | Sequence[RemediationProfile]
    language: str | None = None
    aggressive: bool | None = None
    figure_alt_text: str | None = None
    xml: Path | bytes | None = None
    level: FacturXLevel | None = None
    document_type: str | None = None

    def __post_init__(self) -> None:
        profiles = self._profiles()
        if not profiles:
            msg = "Remediate needs at least one profile"
            raise ValueError(msg)
        if self.xml is None:
            if self.level is not None or self.document_type is not None:
                msg = "Remediate 'level' and 'document_type' apply only with 'xml'"
                raise ValueError(msg)
            return
        if "Factur-X" not in profiles:
            msg = "Remediate 'xml' applies only to the Factur-X profile"
            raise ValueError(msg)
        if self.level is None:
            msg = "Remediate needs a 'level' when 'xml' is given"
            raise ValueError(msg)

    def _profiles(self) -> list[str]:
        # Every profile is a str, an enum member or a plain string: str.__str__ gives the wire text of either
        if isinstance(self.profile, str):
            return [str.__str__(self.profile)]
        return [str.__str__(p) for p in self.profile]

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:
        profiles = self._profiles()
        stage: dict[str, JsonValue] = {"op": "remediate"}
        stage["profile"] = profiles[0] if isinstance(self.profile, str) else list(profiles)
        if self.language is not None:
            stage["language"] = self.language
        if self.aggressive is not None:
            stage["aggressive"] = self.aggressive
        if self.figure_alt_text is not None:
            stage["figureAltText"] = self.figure_alt_text
        if self.xml is not None and self.level is not None:
            name = self.xml.name if isinstance(self.xml, Path) else "factur-x.xml"
            stage["xml"] = files.add(self.xml, name=name)
            stage["level"] = self.level.value
        if self.document_type is not None:
            stage["documentType"] = self.document_type
        return stage


@dataclass(frozen=True, slots=True)
class Optimize:
    """
    Rewrite the PDF to shrink it. Every option is on upstream unless turned off.

    https://gotenberg.dev/docs/pdf/optimize

    Upstream answers 400 for a signed PDF, and for an encrypted one unless the stages decrypt or encrypt it.

    Args:
        object_streams (bool | None): Pack objects into compressed object streams.
        dedup (bool | None): Store identical streams once.
        recompress_images (bool | None): Recompress images without losing quality.
        subset_fonts (bool | None): Keep only the glyphs the document shows.
    """

    object_streams: bool | None = None
    dedup: bool | None = None
    recompress_images: bool | None = None
    subset_fonts: bool | None = None

    def to_stage(self, files: StageFiles) -> dict[str, JsonValue]:  # noqa: ARG002
        options = {
            "objectStreams": self.object_streams,
            "dedup": self.dedup,
            "recompressImages": self.recompress_images,
            "subsetFonts": self.subset_fonts,
        }
        stage: dict[str, JsonValue] = {"op": "optimize"}
        stage.update({key: value for key, value in options.items() if value is not None})
        return stage
