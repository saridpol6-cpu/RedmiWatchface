"""Tests for Phase 1 Binary Parser Prototype and Structural Verifier."""

from pathlib import Path

from compiler import (
    XIAOMI_RTOS_CANDIDATE_MAGIC,
    build_research_container,
    inspect_binary_bytes,
    inspect_binary_file,
    verify_binary_report,
)
from compiler.parser import PNG_MAGIC


def test_research_container_round_trip_and_verification(tmp_path: Path) -> None:
    payload_meta = b'{"name":"TestFace"}'
    payload_img = PNG_MAGIC + b"\x00\x00\x00\x0dIHDR"
    raw = build_research_container(
        [
            (1, 1, 0, payload_meta),
            (2, 2, 0, payload_img),
        ],
        device_type=3652,
        screen_width=410,
        screen_height=502,
        flags=0x01,
    )
    bin_path = tmp_path / "fixture.bin"
    bin_path.write_bytes(raw)

    report = inspect_binary_file(bin_path)
    assert report.detected_format == "rwfs_research_fixture"
    assert report.native_verified is False
    assert report.research_header is not None
    assert report.research_header.device_type == 3652
    assert report.research_header.screen_width == 410
    assert report.research_header.screen_height == 502
    assert report.research_header.has_aod_flag is True
    assert len(report.resources) == 2
    assert len(report.embedded_png_offsets) == 1

    verification = verify_binary_report(report)
    assert verification.structural_valid is True
    # Research fixture must never be marked flash_ready for a real watch
    assert verification.flash_ready is False
    assert verification.errors == []


def test_verifier_detects_adler32_corruption() -> None:
    raw = bytearray(build_research_container([(1, 1, 0, b"hello world")]))
    raw[-1] ^= 0xFF  # Corrupt last payload byte

    report = inspect_binary_bytes(bytes(raw), source_name="corrupt.bin")
    verification = verify_binary_report(report)
    assert verification.structural_valid is False
    assert any("Adler-32 mismatch" in err for err in verification.errors)


def test_verifier_detects_resolution_and_size_limit_violations() -> None:
    raw = build_research_container(
        [(1, 1, 0, b"x" * 200)],
        screen_width=320,
        screen_height=320,
    )
    report = inspect_binary_bytes(raw)
    verification = verify_binary_report(
        report,
        expected_width=410,
        expected_height=502,
        max_flash_bytes=100,
    )
    assert verification.structural_valid is False
    assert any("does not match expected 410x502" in err for err in verification.errors)
    assert any("exceeds max_flash_bytes=100" in err for err in verification.errors)


def test_detects_xiaomi_rtos_candidate_magic() -> None:
    raw = XIAOMI_RTOS_CANDIDATE_MAGIC + b"\x01\x00\x00\x00" + b"\x00" * 32
    report = inspect_binary_bytes(raw, source_name="candidate.bin")
    assert report.detected_format == "xiaomi_rtos_candidate"
    assert report.native_verified is False

    verification = verify_binary_report(report)
    assert verification.flash_ready is False


def test_unknown_and_short_binaries_handled_safely() -> None:
    short_report = inspect_binary_bytes(b"\x01\x02")
    assert short_report.detected_format == "unknown"
    assert any("shorter than 4 bytes" in w for w in short_report.warnings)

    unknown_report = inspect_binary_bytes(b"ABCD12345678")
    assert unknown_report.detected_format == "unknown"
    assert unknown_report.file_size == 12
