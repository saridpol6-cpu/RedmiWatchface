"""Watch face binary research parser and validator (Phase 1 Prototype)."""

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
    "RWFS_RESEARCH_MAGIC",
    "ResearchContainerHeader",
    "ResourceEntry",
    "XIAOMI_RTOS_CANDIDATE_MAGIC",
    "build_research_container",
    "inspect_binary_bytes",
    "inspect_binary_file",
    "verify_binary_report",
]
