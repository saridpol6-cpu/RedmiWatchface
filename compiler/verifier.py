"""Structural integrity checks for parsed watch face binary reports."""

from __future__ import annotations

from dataclasses import dataclass, field

from compiler.parser import (
    RESEARCH_HEADER_SIZE,
    RESOURCE_ENTRY_SIZE,
    BinaryInspectionReport,
)


@dataclass(frozen=True)
class BinaryVerificationResult:
    """Outcome of verifying a parsed binary container."""

    structural_valid: bool
    flash_ready: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def verify_binary_report(
    report: BinaryInspectionReport,
    *,
    expected_width: int = 410,
    expected_height: int = 502,
    max_flash_bytes: int | None = None,
) -> BinaryVerificationResult:
    """Verify checksums, resource pointer bounds, overlaps, and geometry."""
    errors: list[str] = []
    warnings: list[str] = list(report.warnings)

    if report.file_size == 0:
        errors.append("Binary file is empty.")

    if max_flash_bytes is not None and report.file_size > max_flash_bytes:
        errors.append(
            f"Binary size {report.file_size} bytes exceeds max_flash_bytes={max_flash_bytes}."
        )

    if report.detected_format == "rwfs_research_fixture":
        header = report.research_header
        if header is None:
            errors.append("Missing parsed RWFS research header.")
        else:
            if header.screen_width != expected_width or header.screen_height != expected_height:
                errors.append(
                    f"Header resolution {header.screen_width}x{header.screen_height} does not "
                    f"match expected {expected_width}x{expected_height}."
                )
            if (
                report.payload_adler32_computed is not None
                and report.payload_adler32_computed != header.payload_adler32
            ):
                errors.append(
                    f"Payload Adler-32 mismatch: header=0x{header.payload_adler32:08X}, "
                    f"computed=0x{report.payload_adler32_computed:08X}."
                )
            if len(report.resources) != header.resource_count:
                errors.append(
                    f"Parsed resource count ({len(report.resources)}) != header "
                    f"resource_count ({header.resource_count})."
                )

            table_end = RESEARCH_HEADER_SIZE + header.resource_count * RESOURCE_ENTRY_SIZE
            seen_ids: set[int] = set()
            ranges: list[tuple[int, int, int]] = []
            for entry in report.resources:
                if entry.resource_id in seen_ids:
                    errors.append(f"Duplicate resource_id {entry.resource_id} in resource table.")
                seen_ids.add(entry.resource_id)

                if entry.offset < table_end:
                    errors.append(
                        f"Resource {entry.resource_id} offset {entry.offset} overlaps header/table "
                        f"(table ends at {table_end})."
                    )
                if entry.offset + entry.length > report.file_size:
                    errors.append(
                        f"Resource {entry.resource_id} range [{entry.offset}, "
                        f"{entry.offset + entry.length}) exceeds file size {report.file_size}."
                    )
                ranges.append((entry.offset, entry.offset + entry.length, entry.resource_id))

            ranges.sort(key=lambda item: item[0])
            for prev, curr in zip(ranges, ranges[1:]):
                if curr[0] < prev[1]:
                    errors.append(
                        f"Resource {curr[2]} (offset {curr[0]}) overlaps resource {prev[2]} "
                        f"(ends at {prev[1]})."
                    )
    elif report.detected_format == "xiaomi_rtos_candidate":
        container = report.xiaomi_container
        if container is None:
            errors.append("Missing parsed 5A A5 34 12 Xiaomi container summary.")
        else:
            if container.widget_count != len(container.widgets):
                errors.append(
                    f"Widget count mismatch: header={container.widget_count}, "
                    f"parsed={len(container.widgets)}."
                )
            if container.preview is None:
                errors.append("Missing preview block at preview_offset.")
            elif container.preview.offset + 12 + container.preview.data_size != report.file_size:
                preview_end = container.preview.offset + 12 + container.preview.data_size
                errors.append(
                    f"Preview block end ({preview_end}) "
                    f"does not match file size ({report.file_size})."
                )
            for widget in container.widgets:
                if widget.x >= expected_width or widget.y >= expected_height:
                    warnings.append(
                        f"Widget {widget.index} origin ({widget.x}, {widget.y}) is outside "
                        f"{expected_width}x{expected_height}."
                    )
    else:
        warnings.append(
            "Native binary structure for Redmi Watch 5 Lite is not yet verified; "
            "structural validation is limited to raw inspection."
        )

    structural_valid = len(errors) == 0 and report.detected_format in (
        "rwfs_research_fixture",
        "xiaomi_rtos_candidate",
    )
    flash_ready = structural_valid and report.native_verified
    return BinaryVerificationResult(
        structural_valid=structural_valid,
        flash_ready=flash_ready,
        errors=errors,
        warnings=warnings,
    )
