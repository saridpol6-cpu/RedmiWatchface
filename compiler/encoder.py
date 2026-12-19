"""Phase 3 Native Watch Face Compiler (.rwfs -> 5A A5 34 12 container).

Builds a structurally valid Xiaomi RTOS `5A A5 34 12` container from a
`.rwfs` project and runs immediate round-trip verification (`inspect` + `verify`).
Because the inner `0x43 0x08` pixel bitstream codec and physical watch flashing
have not yet been verified on real Redmi Watch 5 Lite hardware, outputs are
explicitly flagged `experimental=True` and `verification.flash_ready=False`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from PIL import Image

from compiler.compression import (
    PREVIEW_HEIGHT,
    PREVIEW_WIDTH,
    encode_image_block,
    encode_preview_block,
)
from compiler.container import build_xiaomi_container
from compiler.ezip_codec import encode_xiaomi_ezip_block, is_ezip_available
from compiler.parser import inspect_binary_bytes
from compiler.verifier import BinaryVerificationResult, verify_binary_report
from device.redmi_watch_5_lite import DeviceProfile, get_default_device_profile
from project.loader import load_project
from project.schema import LayerType, WatchFaceProject
from renderer.engine import RenderContext, ordered_layers, render_layer_tile, render_project
from renderer.preview import SimulatedData

# Hardware-verified EasyFace slot ID on Redmi Watch 5 Lite (M2352W1):
# CleanFace.bin and CleanFace_SameId.bin (167210065) passed, whereas changing
# the ID (167210066 / 990000001) froze during upload via Gadgetbridge.
DEFAULT_WATCHFACE_ID = "167210065"
# CleanFaceKms.bin (724 KB) froze during upload; warn above 250 KB.
RECOMMENDED_MAX_BIN_BYTES = 250 * 1024

# Observed 0x07 binding codes from CleanFace.face (Redmi Watch 5 Lite)
LAYER_BINDING_CODES: dict[LayerType, int] = {
    LayerType.DIGITAL_CLOCK: 0x14011108,
    LayerType.DATE: 0x10011218,
    LayerType.BATTERY: 0x10014108,
    LayerType.STEPS: 0x10012108,
    LayerType.CALORIES: 0x10012308,
    LayerType.HEART_RATE: 0x10012308,
    LayerType.PROGRESS: 0x20004108,
}


@dataclass(frozen=True)
class CompileResult:
    """Summary of compiling a .rwfs project into a 5A A5 34 12 container."""

    output_path: Path
    byte_size: int
    watchface_id: str
    watchface_name: str
    widget_count: int
    experimental: bool
    verification: BinaryVerificationResult


def _derive_watchface_id(project: WatchFaceProject) -> str:
    digest = hashlib.sha256(project.metadata.name.encode("utf-8")).hexdigest()
    return str(int(digest[:8], 16) % 900_000_000 + 100_000_000)


def compile_project_bytes(
    project: WatchFaceProject,
    *,
    profile: DeviceProfile | None = None,
    base_dir: Path | None = None,
    sim_data: SimulatedData | None = None,
    watchface_id: str | None = None,
    codec: str = "auto",
    include_bindings: bool = True,
) -> tuple[bytes, str, str, int, BinaryVerificationResult]:
    """Compile a WatchFaceProject into raw `5A A5 34 12` container bytes + verification.

    `codec`:
    - `"auto"`: use SiFli SF52x eZip (`43 08 20 00`) when `ezip.exe` is available locally,
      otherwise fall back to pure-Python RLE v1/v2 (`e0 21 a5 5a`).
    - `"ezip"`: require SiFli SF52x eZip (`43 08 20 00`).
    - `"rle"`: force pure-Python RLE v1/v2 (`e0 21 a5 5a`).

    `include_bindings`:
    - `True`: include experimental `0x07` value descriptors and `0x03` image arrays.
    - `False`: emit a pure `0x02` static-image container (`widget_count == count_0x02`,
      `count_0x03 == 0`, `count_0x07 == 0`) for safer hardware upload testing.
    """
    target_profile = profile or get_default_device_profile()
    data = sim_data or SimulatedData()
    use_ezip = codec == "ezip" or (codec == "auto" and is_ezip_available())

    active_render = render_project(project, data, mode="active", base_dir=base_dir)
    if use_ezip:
        preview_img = active_render.convert("RGBA").resize(
            (PREVIEW_WIDTH, PREVIEW_HEIGHT),
            Image.Resampling.LANCZOS,
        )
        preview_block = encode_xiaomi_ezip_block(preview_img)
    else:
        preview_block = encode_preview_block(active_render)

    ctx = RenderContext(
        data=data,
        images=project.images,
        fonts=project.fonts,
        base_dir=base_dir,
    )

    widgets: list[tuple[int, int, int, bytes]] = []
    image_arrays: list[tuple[int, bytes]] = []
    value_bindings: list[tuple[int, int, int]] = []
    for idx, layer in enumerate(ordered_layers(project.layers)):
        if not layer.visible:
            continue
        tile = render_layer_tile(layer, ctx)
        frame_bytes = (
            encode_xiaomi_ezip_block(tile) if use_ezip else encode_image_block(tile, compress=True)
        )
        elem_id = 0x02000000 + idx
        widgets.append((elem_id, max(0, layer.x), max(0, layer.y), frame_bytes))
        binding_code = LAYER_BINDING_CODES.get(layer.type) if include_bindings else None
        if binding_code is not None:
            val_id = 0x07000000 + len(value_bindings)
            arr_id = 0x03000000 + len(image_arrays)
            value_bindings.append((val_id, binding_code, arr_id))
            if use_ezip:
                # 1-frame Xiaomi 0x03 Image Array Header matching CleanFace.face
                inner = frame_bytes[12:]
                arr_hdr = struct.pack(
                    "<BBBBHHII",
                    0x28,
                    1,
                    12,
                    0,
                    tile.width,
                    tile.height,
                    len(inner),
                    len(inner),
                )
                image_arrays.append((arr_id, arr_hdr + inner))
            else:
                image_arrays.append((arr_id, frame_bytes))

    wf_id = watchface_id if watchface_id is not None else DEFAULT_WATCHFACE_ID
    wf_name = project.metadata.name or "RedmiWatchFace"

    # Current container builder emits 1 screen header; keep screen_count=1 until AOD screen
    # headers are verified against hardware reference dumps.
    raw = build_xiaomi_container(
        watchface_id=wf_id,
        watchface_name=wf_name,
        widgets=widgets,
        preview_block=preview_block,
        value_bindings=value_bindings,
        image_arrays=image_arrays,
        screen_count=1,
    )

    report = inspect_binary_bytes(raw, source_name=f"{wf_name}.bin")
    verification = verify_binary_report(
        report,
        expected_width=target_profile.display.width,
        expected_height=target_profile.display.height,
        max_flash_bytes=target_profile.constraints.max_flash_bytes,
    )
    return raw, wf_id, wf_name, len(widgets), verification


def compile_project_to_bin(
    project: WatchFaceProject,
    output_path: str | Path,
    *,
    profile: DeviceProfile | None = None,
    base_dir: Path | None = None,
    watchface_id: str | None = None,
    codec: str = "auto",
    include_bindings: bool = True,
) -> CompileResult:
    """Compile a WatchFaceProject, verify round-trip structure, and write `.bin`/`.face`."""
    raw, wf_id, wf_name, widget_count, verification = compile_project_bytes(
        project,
        profile=profile,
        base_dir=base_dir,
        watchface_id=watchface_id,
        codec=codec,
        include_bindings=include_bindings,
    )
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    return CompileResult(
        output_path=target,
        byte_size=len(raw),
        watchface_id=wf_id,
        watchface_name=wf_name,
        widget_count=widget_count,
        experimental=not verification.flash_ready,
        verification=verification,
    )


def _main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compile a .rwfs project into an experimental 5A A5 34 12 .bin container."
    )
    parser.add_argument("project_path", type=Path, help="Input .rwfs project file")
    parser.add_argument("output_path", type=Path, help="Output .bin / .face file")
    parser.add_argument(
        "--watchface-id",
        default=DEFAULT_WATCHFACE_ID,
        help=f"Watchface slot ID (default: {DEFAULT_WATCHFACE_ID})",
    )
    parser.add_argument(
        "--codec",
        choices=("auto", "ezip", "rle"),
        default="auto",
        help="Image codec: auto (prefer SiFli eZip 43 08 20 00), ezip, or rle",
    )
    parser.add_argument(
        "--static-only",
        action="store_true",
        help="Emit pure 0x02 static widgets only (omit experimental 0x03/0x07 tables)",
    )
    args = parser.parse_args(argv)

    project = load_project(args.project_path)
    result = compile_project_to_bin(
        project,
        args.output_path,
        base_dir=args.project_path.parent,
        watchface_id=args.watchface_id,
        codec=args.codec,
        include_bindings=not args.static_only,
    )
    payload = asdict(result)
    payload["output_path"] = str(result.output_path)
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if result.verification.structural_valid else 1


if __name__ == "__main__":
    sys.exit(_main())
