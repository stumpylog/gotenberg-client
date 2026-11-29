# SPDX-FileCopyrightText: 2026-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
from pathlib import Path

import pytest

from gotenberg_client import stages
from gotenberg_client.options import FacturXLevel
from gotenberg_client.options import PdfAFormat
from gotenberg_client.options import PdfUaFormat
from gotenberg_client.options import RenderFormat
from gotenberg_client.options import StampFont
from gotenberg_client.stages import Autotag
from gotenberg_client.stages import ConvertColors
from gotenberg_client.stages import FlattenForm
from gotenberg_client.stages import FlattenTransparency
from gotenberg_client.stages import JsonValue
from gotenberg_client.stages import Optimize
from gotenberg_client.stages import Redact
from gotenberg_client.stages import RedactRegion
from gotenberg_client.stages import Remediate
from gotenberg_client.stages import Render
from gotenberg_client.stages import SetForm
from gotenberg_client.stages import Sign
from gotenberg_client.stages import Stage
from gotenberg_client.stages import StampImage
from gotenberg_client.stages import StampPdf
from gotenberg_client.stages import StampText
from gotenberg_client.stages import Timestamp
from tests.test_stages_core_ops import FakeStageFiles

UPSTREAM_OPS = [
    "merge",
    "split",
    "select",
    "delete",
    "insert",
    "rotate",
    "stamp-text",
    "stamp-image",
    "stamp-pdf",
    "set-metadata",
    "set-bookmarks",
    "set-form",
    "flatten-form",
    "flatten-transparency",
    "convert-colors",
    "redact",
    "autotag",
    "attach",
    "detach",
    "optimize",
    "encrypt",
    "decrypt",
    "remediate",
    "sign",
    "timestamp",
    "render",
]


def _stage(stage: Stage) -> dict[str, JsonValue]:
    return stage.to_stage(FakeStageFiles())


def _minimal_stages() -> list[Stage]:
    return [
        stages.Merge(),
        stages.Split(every=1),
        stages.Select("1"),
        stages.Delete("1"),
        stages.Insert(b"%PDF"),
        stages.Rotate(90),
        StampText("x"),
        StampImage(b"png", name="a.png"),
        StampPdf(b"%PDF"),
        stages.SetMetadata(),
        stages.SetBookmarks([]),
        SetForm({"a": "b"}),
        FlattenForm(),
        FlattenTransparency(),
        ConvertColors("rgb"),
        Redact([RedactRegion(1, 0, 0, 1, 1)]),
        Autotag(),
        stages.Attach(b"x", name="x.txt"),
        stages.Detach("x.txt"),
        Optimize(),
        stages.Encrypt(user_password="u"),
        stages.Decrypt(),
        Remediate(PdfAFormat.A2b),
        Sign(b"p12"),
        Timestamp("https://tsa.example.com"),
        Render(),
    ]


def test_every_upstream_op_has_a_stage() -> None:
    assert len(UPSTREAM_OPS) == 26
    exported = [getattr(stages, name) for name in stages.__all__]
    exported_stage_classes = {cls for cls in exported if isinstance(cls, type) and hasattr(cls, "to_stage")}
    built = _minimal_stages()
    assert {type(s) for s in built} <= exported_stage_classes
    assert {str(_stage(s)["op"]) for s in built} == set(UPSTREAM_OPS)
    assert len(built) == len(UPSTREAM_OPS)


@pytest.mark.parametrize(
    ("stage", "expected"),
    [
        pytest.param(Remediate(PdfAFormat.A2b), {"op": "remediate", "profile": "PDF/A-2b"}, id="remediate-pdfa"),
        pytest.param(Remediate(PdfUaFormat.UA1), {"op": "remediate", "profile": "PDF/UA-1"}, id="remediate-pdfua"),
        pytest.param(Remediate("Factur-X"), {"op": "remediate", "profile": "Factur-X"}, id="remediate-facturx"),
        pytest.param(
            Remediate(PdfAFormat.A4, language="de-DE", aggressive=True, figure_alt_text="A figure"),
            {
                "op": "remediate",
                "profile": "PDF/A-4",
                "language": "de-DE",
                "aggressive": True,
                "figureAltText": "A figure",
            },
            id="remediate-options",
        ),
        pytest.param(Optimize(), {"op": "optimize"}, id="optimize"),
        pytest.param(
            Optimize(object_streams=False, dedup=True, recompress_images=False, subset_fonts=False),
            {
                "op": "optimize",
                "objectStreams": False,
                "dedup": True,
                "recompressImages": False,
                "subsetFonts": False,
            },
            id="optimize-options",
        ),
        pytest.param(FlattenForm(), {"op": "flatten-form"}, id="flatten-form"),
        pytest.param(FlattenTransparency(), {"op": "flatten-transparency"}, id="flatten-transparency"),
        pytest.param(Autotag(), {"op": "autotag"}, id="autotag"),
        pytest.param(
            SetForm({"name": "Ada", "colors": ["red", "blue"], "tuple": ("a", "b")}),
            {"op": "set-form", "fields": {"name": "Ada", "colors": ["red", "blue"], "tuple": ["a", "b"]}},
            id="set-form",
        ),
        pytest.param(StampText("Draft"), {"op": "stamp-text", "text": "Draft"}, id="stamp-text"),
        pytest.param(
            StampText(
                "Draft",
                pages="1-2",
                x=10,
                y=20.5,
                font_size=14,
                font=StampFont.TIMES_BOLD_ITALIC,
                color="#ff0000",
                opacity=0.5,
                rotation=45,
            ),
            {
                "op": "stamp-text",
                "text": "Draft",
                "pages": "1-2",
                "x": 10,
                "y": 20.5,
                "fontSize": 14,
                "font": "Times-BoldItalic",
                "color": "#ff0000",
                "opacity": 0.5,
                "rotation": 45,
            },
            id="stamp-text-options",
        ),
        pytest.param(ConvertColors("cmyk"), {"op": "convert-colors", "target": "cmyk"}, id="convert-colors"),
        pytest.param(
            ConvertColors("output-intent"),
            {"op": "convert-colors", "target": "output-intent"},
            id="convert-oi",
        ),
        pytest.param(
            Redact([RedactRegion(1, 10, 20, 30, 40), RedactRegion(2, 0, 0, 5.5, 6)]),
            {
                "op": "redact",
                "regions": [
                    {"page": 1, "x": 10, "y": 20, "width": 30, "height": 40},
                    {"page": 2, "x": 0, "y": 0, "width": 5.5, "height": 6},
                ],
            },
            id="redact",
        ),
        pytest.param(
            Timestamp("http://tsa.example.com"),
            {"op": "timestamp", "timestampUrl": "http://tsa.example.com"},
            id="timestamp",
        ),
        pytest.param(Render(), {"op": "render"}, id="render"),
        pytest.param(
            Render(pages="1", dpi=72, format=RenderFormat.JPEG, quality=80),
            {"op": "render", "pages": "1", "dpi": 72, "format": "jpeg", "quality": 80},
            id="render-jpeg",
        ),
        pytest.param(Render(format=RenderFormat.PNG), {"op": "render", "format": "png"}, id="render-png"),
    ],
)
def test_to_stage(stage: Stage, expected: dict[str, JsonValue]) -> None:
    assert _stage(stage) == expected


def test_remediate_profile_list() -> None:
    assert _stage(Remediate([PdfAFormat.A3b, PdfUaFormat.UA1])) == {
        "op": "remediate",
        "profile": ["PDF/A-3b", "PDF/UA-1"],
    }
    assert _stage(Remediate(("Factur-X", PdfUaFormat.UA1))) == {"op": "remediate", "profile": ["Factur-X", "PDF/UA-1"]}


def test_remediate_facturx_uploads_xml() -> None:
    files = FakeStageFiles()
    stage = Remediate("Factur-X", xml=b"<xml/>", level=FacturXLevel.EN_16931, document_type="INVOICE").to_stage(files)
    assert stage == {
        "op": "remediate",
        "profile": "Factur-X",
        "xml": "stage-1-factur-x.xml",
        "level": "EN 16931",
        "documentType": "INVOICE",
    }
    assert files.added == [(b"<xml/>", "factur-x.xml")]


def test_remediate_xml_path_keeps_its_name() -> None:
    files = FakeStageFiles()
    Remediate("Factur-X", xml=Path("/x/invoice.xml"), level=FacturXLevel.BASIC_WL).to_stage(files)
    assert files.added == [(Path("/x/invoice.xml"), "invoice.xml")]


def test_stamp_image_uploads_file() -> None:
    files = FakeStageFiles()
    stage = StampImage(Path("/x/seal.png"), pages="1", x=1, y=2, width=3, height=4, opacity=0.2, rotation=5).to_stage(
        files,
    )
    assert stage == {
        "op": "stamp-image",
        "image": "stage-1-seal.png",
        "pages": "1",
        "x": 1,
        "y": 2,
        "width": 3,
        "height": 4,
        "opacity": 0.2,
        "rotation": 5,
    }
    assert files.added == [(Path("/x/seal.png"), "seal.png")]


def test_stamp_image_bytes_uses_name() -> None:
    files = FakeStageFiles()
    assert StampImage(b"png", name="a.jpg").to_stage(files) == {"op": "stamp-image", "image": "stage-1-a.jpg"}
    assert files.added == [(b"png", "a.jpg")]


def test_stamp_pdf_uploads_source() -> None:
    files = FakeStageFiles()
    stage = StampPdf(Path("/x/letterhead.pdf"), source_page=2, pages="odd", scale=0.5, opacity=1).to_stage(files)
    assert stage == {
        "op": "stamp-pdf",
        "source": "stage-1-file",
        "sourcePage": 2,
        "pages": "odd",
        "scale": 0.5,
        "opacity": 1,
    }
    assert files.added == [(Path("/x/letterhead.pdf"), None)]


def test_sign_uploads_certificate_and_key() -> None:
    files = FakeStageFiles()
    stage = Sign(
        Path("/x/cert.pem"),
        key=Path("/x/key.pem"),
        certificate_password="pw",
        reason="r",
        location="l",
        contact_info="c",
        name="Ada",
        pades=True,
        timestamp_url="https://tsa.example.com",
    ).to_stage(files)
    assert stage == {
        "op": "sign",
        "certificate": "stage-1-file",
        "key": "stage-2-file",
        "certificatePassword": "pw",
        "reason": "r",
        "location": "l",
        "contactInfo": "c",
        "name": "Ada",
        "pades": True,
        "timestampUrl": "https://tsa.example.com",
    }
    assert files.added == [(Path("/x/cert.pem"), None), (Path("/x/key.pem"), None)]


def test_sign_minimal_bytes() -> None:
    files = FakeStageFiles()
    assert Sign(b"p12", certificate_password="pw").to_stage(files) == {
        "op": "sign",
        "certificate": "stage-1-file",
        "certificatePassword": "pw",
    }
    assert files.added == [(b"p12", None)]


@pytest.mark.parametrize(
    "build",
    [
        pytest.param(lambda: Remediate([]), id="remediate-empty-list"),
        pytest.param(lambda: Remediate("Factur-X", xml=b"<x/>"), id="remediate-xml-no-level"),
        pytest.param(lambda: Remediate("Factur-X", level=FacturXLevel.BASIC), id="remediate-level-no-xml"),
        pytest.param(lambda: Remediate(PdfAFormat.A2b, xml=b"<x/>", level=FacturXLevel.BASIC), id="xml-not-facturx"),
        pytest.param(lambda: SetForm({}), id="set-form-empty"),
        pytest.param(lambda: StampText("x", font_size=0), id="stamp-text-size"),
        pytest.param(lambda: StampText("x", opacity=1.5), id="stamp-text-opacity"),
        pytest.param(lambda: StampImage(b"png"), id="stamp-image-bytes-no-name"),
        pytest.param(lambda: StampImage(Path("a.png"), opacity=-0.1), id="stamp-image-opacity"),
        pytest.param(lambda: StampImage(Path("a.png"), width=0), id="stamp-image-width"),
        pytest.param(lambda: StampPdf(b"x", source_page=0), id="stamp-pdf-page"),
        pytest.param(lambda: StampPdf(b"x", scale=0), id="stamp-pdf-scale"),
        pytest.param(lambda: Redact([]), id="redact-empty"),
        pytest.param(lambda: RedactRegion(0, 0, 0, 1, 1), id="redact-page"),
        pytest.param(lambda: RedactRegion(1, 0, 0, 0, 1), id="redact-width"),
        pytest.param(lambda: ConvertColors("hsl"), id="convert-colors-target"),  # type: ignore[arg-type]
        pytest.param(lambda: Timestamp("ftp://tsa"), id="timestamp-scheme"),
        pytest.param(lambda: Render(dpi=0), id="render-dpi"),
        pytest.param(lambda: Render(quality=80), id="render-quality-png-default"),
        pytest.param(lambda: Render(format=RenderFormat.PNG, quality=80), id="render-quality-png"),
        pytest.param(lambda: Render(format=RenderFormat.JPEG, quality=101), id="render-quality-range"),
        pytest.param(lambda: Sign(b"x", timestamp_url="ftp://x"), id="sign-timestamp-scheme"),
    ],
)
def test_invalid_combinations_raise(build: object) -> None:
    with pytest.raises(ValueError):  # noqa: PT011
        build()  # type: ignore[operator]


def test_bare_string_where_sequence_expected_is_a_single_value() -> None:
    # A str profile is the single-profile form, a str field value is a single value, never iterated per character
    assert _stage(Remediate("PDF/A-2b")) == {"op": "remediate", "profile": "PDF/A-2b"}
    assert _stage(SetForm({"a": "abc"})) == {"op": "set-form", "fields": {"a": "abc"}}


def test_set_form_rejects_bare_string_fields() -> None:
    with pytest.raises(ValueError):  # noqa: PT011
        SetForm("abc")  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "build",
    [
        pytest.param(lambda: Remediate("Factur-X", xml=b"<x/>", level=FacturXLevel.BASIC), id="remediate"),
        pytest.param(lambda: StampText("x", font=StampFont.COURIER), id="stamp-text"),
        pytest.param(lambda: StampImage(b"p", name="a.png"), id="stamp-image"),
        pytest.param(lambda: StampPdf(b"p"), id="stamp-pdf"),
        pytest.param(lambda: Sign(b"c", key=b"k"), id="sign"),
        pytest.param(lambda: Redact([RedactRegion(1, 0, 0, 1, 1)]), id="redact"),
        pytest.param(lambda: SetForm({"a": ["x"]}), id="set-form"),
        pytest.param(lambda: Remediate([PdfAFormat.A2b, PdfUaFormat.UA1]), id="remediate-list"),
    ],
)
def test_to_stage_is_pure(build: object) -> None:
    stage: Stage = build()  # type: ignore[operator]
    first_files, second_files = FakeStageFiles(), FakeStageFiles()
    first = stage.to_stage(first_files)
    second = stage.to_stage(second_files)
    assert first == second
    # Every file is uploaded exactly once per call
    assert len(first_files.added) == len(second_files.added)
    # Mutating the returned JSON must not affect the next call
    for value in first.values():
        if isinstance(value, list):
            value.append("mutated")
        elif isinstance(value, dict):
            value["mutated"] = "x"
    assert stage.to_stage(FakeStageFiles()) == second


def test_files_add_called_once_per_upload() -> None:
    for stage, count in [
        (Remediate("Factur-X", xml=b"x", level=FacturXLevel.BASIC), 1),
        (Remediate(PdfAFormat.A2b), 0),
        (StampImage(b"p", name="a.png"), 1),
        (StampPdf(b"p"), 1),
        (Sign(b"c"), 1),
        (Sign(b"c", key=b"k"), 2),
        (StampText("x"), 0),
    ]:
        files = FakeStageFiles()
        stage.to_stage(files)
        assert len(files.added) == count


def test_stages_are_frozen() -> None:
    with pytest.raises(AttributeError):
        Optimize().dedup = False  # type: ignore[misc]


@pytest.mark.parametrize(
    "stage",
    [
        pytest.param(
            Sign(b"SECRET-CERT-BYTES", key=b"SECRET-KEY-BYTES", certificate_password="SECRET-PW"),
            id="sign-bytes",
        ),
        pytest.param(Sign(Path("/x/SECRET-PATH.p12"), certificate_password="SECRET-PW"), id="sign-path"),
        pytest.param(stages.Encrypt(user_password="SECRET-PW", owner_password="SECRET-OWNER"), id="encrypt"),
        pytest.param(stages.Decrypt("SECRET-PW"), id="decrypt"),
    ],
)
def test_secrets_not_in_repr(stage: Stage) -> None:
    text = repr(stage)
    assert "SECRET" not in text
