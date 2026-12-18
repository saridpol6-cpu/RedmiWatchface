"""Watch face binary research parser, Phase 3 container encoder, and verifier."""

from compiler.compression import (
    PREVIEW_HEIGHT,
    PREVIEW_WIDTH,
    encode_image_frame,
    encode_preview_block,
    quantize_rgba_to_palette,
    rle_decode_indices,
    rle_encode_indices,
)
from compiler.container import (
    XIAOMI_RTOS_MAGIC,
    XiaomiContainerSummary,
    XiaomiPreviewHeader,
    XiaomiValueDescriptor,
    XiaomiWidgetPlacement,
    build_xiaomi_container,
    parse_xiaomi_container,
)
from compiler.encoder import CompileResult, compile_project_bytes, compile_project_to_bin
from compiler.parser import (
    RWFS_RESEARCH_MAGIC,
    XIAOMI_RTOS_CANDIDATE_MAGIC,
    BinaryInspectionReport,
    ResearchContainerHeader,
    ResourceEntry,
    build_research_container,
    inspect_binary_bytes,
    inspect_binary_file,
)
from compiler.verifier import BinaryVerificationResult, verify_binary_report

__all__ = [
    "BinaryInspectionReport",
    "BinaryVerificationResult",
    "CompileResult",
    "PREVIEW_HEIGHT",
    "PREVIEW_WIDTH",
    "RWFS_RESEARCH_MAGIC",
    "ResearchContainerHeader",
    "ResourceEntry",
    "XIAOMI_RTOS_CANDIDATE_MAGIC",
    "XIAOMI_RTOS_MAGIC",
    "XiaomiContainerSummary",
    "XiaomiPreviewHeader",
    "XiaomiValueDescriptor",
    "XiaomiWidgetPlacement",
    "build_research_container",
    "build_xiaomi_container",
    "compile_project_bytes",
    "compile_project_to_bin",
    "encode_image_frame",
    "encode_preview_block",
    "inspect_binary_bytes",
    "inspect_binary_file",
    "parse_xiaomi_container",
    "quantize_rgba_to_palette",
    "rle_decode_indices",
    "rle_encode_indices",
    "verify_binary_report",
]
