"""Tests for Phase 3 Xiaomi RTOS (5A A5 34 12) container, RLE v1/v2, and encoder."""

from pathlib import Path

import pytest
from PIL import Image

from compiler import (
    COMPRESSED_IMAGE_MAGIC,
    EZIP_IMAGE_MAGIC_FLAGS,
    EZIP_SF52_MAGIC,
    PREVIEW_HEIGHT,
    PREVIEW_WIDTH,
    SIGN_BGRA,
    SIGN_PALETTE,
    XIAOMI_RTOS_MAGIC,
    build_xiaomi_container,
    compile_project_to_bin,
    decode_image_block,
    decode_rle_v1,
    decode_rle_v2,
    decode_xiaomi_ezip_block,
    encode_image_block,
    encode_preview_block,
    encode_rle_v1,
    encode_rle_v2,
    encode_xiaomi_ezip_block,
    inspect_binary_bytes,
    inspect_binary_file,
    is_ezip_available,
    parse_xiaomi_container,
    verify_binary_report,
)
from project.loader import load_project

TEMPLATE_PATH = Path(__file__).resolve().parents[1] / "templates" / "default_digital_410x502.rwfs"


def test_rle_v2_palette_image_pixel_exact_round_trip() -> None:
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for x in range(4, 12):
        for y in range(4, 12):
            img.putpixel((x, y), (34, 211, 238, 255))

    block = encode_image_block(img, compress=True)
    assert block[0] == SIGN_PALETTE
    assert block[12:16] == COMPRESSED_IMAGE_MAGIC

    decoded, consumed = decode_image_block(block)
    assert consumed == len(block)
    assert decoded.size == (16, 16)
    assert decoded.tobytes() == img.tobytes()


def test_rle_v1_bgra_truecolor_image_pixel_exact_round_trip() -> None:
    # > 256 unique colours forces 32-bit BGRA + RLE v1
    img = Image.new("RGBA", (20, 20))
    for y in range(20):
        for x in range(20):
            img.putpixel((x, y), ((x * 12) % 256, (y * 12) % 256, (x + y) * 6 % 256, 255))

    block = encode_image_block(img, compress=True)
    assert block[0] == SIGN_BGRA
    assert block[12:16] == COMPRESSED_IMAGE_MAGIC

    decoded, consumed = decode_image_block(block)
    assert consumed == len(block)
    assert decoded.tobytes() == img.tobytes()


def test_rle_v1_and_v2_raw_streams() -> None:
    raw_v1 = b"\x01\x02\x03\x04" * 5 + b"\xaa\xbb\xcc\xdd"
    enc_v1 = encode_rle_v1(raw_v1, 4)
    assert decode_rle_v1(enc_v1, len(raw_v1), 4) == raw_v1

    raw_v2 = bytes([0] * 10 + [1, 2, 3, 4] + [7] * 5)
    enc_v2 = encode_rle_v2(raw_v2)
    assert decode_rle_v2(enc_v2, len(raw_v2)) == raw_v2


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

    # Preview block inside the compiled container must also decode cleanly
    decoded_preview, _ = decode_image_block(raw, summary.preview.offset)
    assert decoded_preview.size == (PREVIEW_WIDTH, PREVIEW_HEIGHT)


def test_compile_starter_template_round_trip(tmp_path: Path) -> None:
    project = load_project(TEMPLATE_PATH)
    out_bin = tmp_path / "starter_410x502.bin"

    result = compile_project_to_bin(project, out_bin)
    assert out_bin.is_file()
    assert result.byte_size == out_bin.stat().st_size
    assert result.widget_count == 3
    assert result.verification.structural_valid is True
    assert result.verification.errors == []
    # Remains not flash_ready until verified on a physical Redmi Watch 5 Lite
    assert result.experimental is True
    assert result.verification.flash_ready is False

    inspected = inspect_binary_file(out_bin)
    assert inspected.detected_format == "xiaomi_rtos_candidate"
    assert inspected.xiaomi_container is not None
    assert inspected.xiaomi_container.watchface_name == "Starter Digital 410x502"
    assert inspected.xiaomi_container.watchface_id == "167210065"
    assert inspected.xiaomi_container.screen_count == 1
    assert inspected.xiaomi_container.image_array_table_count == 3
    assert inspected.xiaomi_container.preview_offset % 4 == 0
    assert len(inspected.xiaomi_container.value_descriptors) == 3
    assert inspected.xiaomi_container.value_descriptors[0].binding_code == 0x14011108

    # Verify explicit watchface_id override works
    out_override = tmp_path / "starter_override.bin"
    res_ov = compile_project_to_bin(project, out_override, watchface_id="167210066")
    assert res_ov.watchface_id == "167210066"

    # Verify static-only mode omits 0x03/0x07 tables so widget_count == count_0x02
    out_static = tmp_path / "starter_static_only.bin"
    res_static = compile_project_to_bin(project, out_static, include_bindings=False)
    assert res_static.verification.structural_valid is True
    insp_static = inspect_binary_file(out_static)
    assert insp_static.xiaomi_container is not None
    static_c = insp_static.xiaomi_container
    assert static_c.widget_count == static_c.digit_table_count
    assert static_c.value_table_count == 0
    assert static_c.image_array_table_count == 0

    # Verify embedded preview decodes back to 244x298 RGBA
    raw = out_bin.read_bytes()
    preview_img, _ = decode_image_block(raw, inspected.xiaomi_container.preview.offset)  # type: ignore[union-attr]
    assert preview_img.size == (PREVIEW_WIDTH, PREVIEW_HEIGHT)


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


def test_sifli_ezip_4308_round_trip_when_available() -> None:
    if not is_ezip_available():
        pytest.skip("Local SiFli ezip.exe not installed in CI environment")

    # Use 20 distinct colors so SiFli SF52x selects 8-bit indexed palette (`43 08 20 00`)
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 255))
    for i in range(20):
        img.putpixel((i, 0), (i * 12, 115, 255 - i * 10, 255))
    for x in range(8, 24):
        for y in range(8, 24):
            img.putpixel((x, y), (249, 115, 22, 255))

    block = encode_xiaomi_ezip_block(img)
    assert int.from_bytes(block[:4], "little") == EZIP_IMAGE_MAGIC_FLAGS
    assert block[24:28] == EZIP_SF52_MAGIC

    decoded, consumed = decode_xiaomi_ezip_block(block)
    assert consumed == len(block)
    assert decoded.size == (32, 32)
    assert decoded.tobytes() == img.tobytes()

    # Also verify automatic dispatch through decode_image_block
    decoded_auto, consumed_auto = decode_image_block(block)
    assert consumed_auto == len(block)
    assert decoded_auto.tobytes() == img.tobytes()
