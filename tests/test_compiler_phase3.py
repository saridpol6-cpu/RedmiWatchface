"""Tests for Phase 3 Xiaomi RTOS (5A A5 34 12) container, compression, and encoder."""

from pathlib import Path

from PIL import Image

from compiler import (
    PREVIEW_HEIGHT,
    PREVIEW_WIDTH,
    XIAOMI_RTOS_MAGIC,
    build_xiaomi_container,
    compile_project_to_bin,
    encode_preview_block,
    inspect_binary_bytes,
    inspect_binary_file,
    parse_xiaomi_container,
    quantize_rgba_to_palette,
    rle_decode_indices,
    rle_encode_indices,
    verify_binary_report,
)
from project.loader import load_project

TEMPLATE_PATH = Path(__file__).resolve().parents[1] / "templates" / "default_digital_410x502.rwfs"


def test_rle_and_palette_round_trip() -> None:
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for x in range(4, 12):
        for y in range(4, 12):
            img.putpixel((x, y), (34, 211, 238, 255))

    palette, indices = quantize_rgba_to_palette(img)
    assert 2 <= len(palette) <= 254
    assert len(indices) == 256

    encoded = rle_encode_indices(indices)
    decoded = rle_decode_indices(encoded, expected_pixels=256)
    assert decoded == indices


def test_xiaomi_container_build_and_parse_round_trip() -> None:
    preview_img = Image.new("RGBA", (410, 502), (0, 0, 0, 255))
    preview_block = encode_preview_block(preview_img)

    raw = build_xiaomi_container(
        watchface_id="167210065",
        watchface_name="TestFace",
        widgets=[
            (0x02000000, 109, 159, b"\x01\x02\x03\x04"),
            (0x02000001, 251, 159, b"\x05\x06\x07\x08"),
        ],
        preview_block=preview_block,
    )
    assert raw[:4] == XIAOMI_RTOS_MAGIC

    summary = parse_xiaomi_container(raw)
    assert summary.watchface_id == "167210065"
    assert summary.watchface_name == "TestFace"
    assert summary.widget_count == 2
    assert [(w.x, w.y) for w in summary.widgets] == [(109, 159), (251, 159)]
    assert summary.preview is not None
    assert summary.preview.width == PREVIEW_WIDTH
    assert summary.preview.height == PREVIEW_HEIGHT
    assert summary.preview.offset + 12 + summary.preview.data_size == len(raw)


def test_compile_starter_template_round_trip(tmp_path: Path) -> None:
    project = load_project(TEMPLATE_PATH)
    out_bin = tmp_path / "starter_410x502.bin"

    result = compile_project_to_bin(project, out_bin)
    assert out_bin.is_file()
    assert result.byte_size == out_bin.stat().st_size
    assert result.widget_count == 3
    assert result.verification.structural_valid is True
    assert result.verification.errors == []
    # Must remain experimental / not flash_ready until hardware-verified
    assert result.experimental is True
    assert result.verification.flash_ready is False

    inspected = inspect_binary_file(out_bin)
    assert inspected.detected_format == "xiaomi_rtos_candidate"
    assert inspected.xiaomi_container is not None
    assert inspected.xiaomi_container.watchface_name == "Starter Digital 410x502"
    assert len(inspected.xiaomi_container.value_descriptors) == 3
    assert inspected.xiaomi_container.value_descriptors[0].binding_code == 0x14011108


def test_verifier_catches_truncated_xiaomi_preview() -> None:
    preview_block = encode_preview_block(Image.new("RGBA", (410, 502), (0, 0, 0, 255)))
    raw = build_xiaomi_container(
        watchface_id="100000001",
        watchface_name="Truncated",
        widgets=[(0x02000000, 10, 20, b"\x00\x01")],
        preview_block=preview_block,
    )
    truncated = raw[:-10]
    report = inspect_binary_bytes(truncated, source_name="truncated.bin")
    verification = verify_binary_report(report)
    assert verification.structural_valid is False
    assert any("does not match file size" in err for err in verification.errors)
