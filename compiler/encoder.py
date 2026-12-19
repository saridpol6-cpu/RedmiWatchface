"""Phase 3 Native Watch Face Compiler (.rwfs -> 5A A5 34 12 container).

Builds a Xiaomi RTOS `5A A5 34 12` container from a `.rwfs` project using
SiFli SF52x eZip (`43 08 20 00`) when `ezip.exe` is available (with pure-Python
RLE v1/v2 fallback) and runs immediate round-trip verification (`inspect` + `verify`).

Live Data Mode (`include_bindings=True`, default) emits hardware-aligned `0x07`
live data descriptors + `0x03` multi-frame image arrays (11-frame digits `0..9,-`,
7-frame weekdays, and multi-frame battery/sensor image switches) with
`widget_count == count_0x02 + count_0x07`, matching `CleanFace.face`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from PIL import Image, ImageDraw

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
from project.schema import LayerType, WatchFaceLayer, WatchFaceProject
from renderer.engine import (
    RenderContext,
    ordered_layers,
    parse_color,
    render_layer_tile,
    render_project,
)
from renderer.fonts import resolve_font
from renderer.preview import SimulatedData

# Hardware-verified EasyFace slot ID on Redmi Watch 5 Lite (M2352W1):
# CleanFace.bin and CleanFace_SameId.bin (167210065) passed, whereas changing
# the ID (167210066 / 990000001) froze during upload via Gadgetbridge.
DEFAULT_WATCHFACE_ID = "167210065"
# CleanFaceKms.bin (724 KB) froze during upload; warn above 250 KB.
RECOMMENDED_MAX_BIN_BYTES = 250 * 1024

# Xiaomi RTOS low-16-bit data source IDs observed in CleanFace.face / CleanFaceKms.face
SOURCE_HOUR = 0x1108
SOURCE_MINUTE = 0x1110
SOURCE_SECOND = 0x1118
SOURCE_MONTH = 0x1210
SOURCE_DAY = 0x1218
SOURCE_WEEKDAY = 0x1220
SOURCE_STEPS = 0x2108
SOURCE_HEART_RATE = 0x2208
SOURCE_CALORIES = 0x2308
SOURCE_BATTERY = 0x4108

# High-16-bit display mode flags for 0x07 value descriptors
MODE_NUM_RIGHT = 0x1001
MODE_NUM_LEFT = 0x1101
MODE_NUM_CENTER = 0x1201
MODE_NUM_PAD2_RIGHT = 0x1401
MODE_NUM_PAD2_LEFT = 0x1501
MODE_IMAGE_SWITCH = 0x2000

DIGIT_GLYPHS = ("0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "-")
WEEKDAY_LABELS = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")

# Retained for external callers / diagnostics
LAYER_BINDING_CODES: dict[LayerType, int] = {
    LayerType.DIGITAL_CLOCK: (MODE_NUM_PAD2_RIGHT << 16) | SOURCE_HOUR,
    LayerType.DATE: (MODE_NUM_RIGHT << 16) | SOURCE_DAY,
    LayerType.BATTERY: (MODE_NUM_RIGHT << 16) | SOURCE_BATTERY,
    LayerType.STEPS: (MODE_NUM_RIGHT << 16) | SOURCE_STEPS,
    LayerType.CALORIES: (MODE_NUM_RIGHT << 16) | SOURCE_CALORIES,
    LayerType.HEART_RATE: (MODE_NUM_RIGHT << 16) | SOURCE_HEART_RATE,
    LayerType.PROGRESS: (MODE_IMAGE_SWITCH << 16) | SOURCE_BATTERY,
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


def _pad4_bytes(blob: bytes) -> bytes:
    rem = len(blob) % 4
    return blob if rem == 0 else blob + b"\x00" * (4 - rem)


def _encode_single_frame(img: Image.Image, *, use_ezip: bool) -> bytes:
    return encode_xiaomi_ezip_block(img) if use_ezip else encode_image_block(img, compress=True)


def _encode_image_array_0x03(frames: list[Image.Image], *, use_ezip: bool) -> bytes:
    """Pack N uniform-sized RGBA frames into a Xiaomi `0x03` (`sig=0x28`) image array.

    Layout verified against `CleanFace.face` (`A[0]..A[5]`):
      - `<BBBBHH`: `(0x28, nframes, 12, 0, width, height)`
      - `<I`: `total_payload_bytes`
      - `<{nframes}I`: individual frame byte sizes
      - concatenated raw frame payloads (`ezip_block[12:]` for eZip, or RLE blocks)
    """
    if not frames:
        raise ValueError("Cannot encode an empty 0x03 image array.")
    w, h = frames[0].size
    encoded_frames: list[bytes] = []
    for frame in frames:
        rgba = frame.convert("RGBA")
        if rgba.size != (w, h):
            rgba = rgba.resize((w, h), Image.Resampling.LANCZOS)
        block = _encode_single_frame(rgba, use_ezip=use_ezip)
        payload = block[12:] if use_ezip else block
        encoded_frames.append(_pad4_bytes(payload))

    total_payload = sum(len(f) for f in encoded_frames)
    header = struct.pack(
        f"<BBBBHHI{len(encoded_frames)}I",
        0x28,
        len(encoded_frames),
        12,
        0,
        w,
        h,
        total_payload,
        *(len(f) for f in encoded_frames),
    )
    return header + b"".join(encoded_frames)


def _build_numeric_descriptor(binding_code: int, array_id: int) -> bytes:
    return struct.pack("<5I", binding_code, 0x03E80000, array_id, 0, 0)


def _build_image_switch_descriptor(
    binding_code: int, array_id: int, thresholds: list[int]
) -> bytes:
    return struct.pack(
        f"<4I{len(thresholds)}I",
        binding_code,
        0,
        array_id,
        0x00000200,
        *thresholds,
    )


def _layer_font_spec(layer: WatchFaceLayer) -> tuple[int, str | None, bool, str | None]:
    props = layer.properties
    size = max(8, int(props.get("font_size") or max(8, int(layer.height * 0.7))))
    return size, layer.font_ref, bool(props.get("bold")), layer.color


def _layer_format_pattern(layer: WatchFaceLayer, default: str) -> str:
    if layer.binding and layer.binding.format_pattern:
        return layer.binding.format_pattern.strip()
    fmt = layer.properties.get("format")
    return str(fmt).strip() if fmt else default


def _render_text_glyphs(
    chars: tuple[str, ...],
    layer: WatchFaceLayer,
    ctx: RenderContext,
    *,
    fixed_size: tuple[int, int] | None = None,
) -> tuple[list[Image.Image], int, int]:
    """Render uniform-sized RGBA glyph images for a 0x03 digit/weekday array."""
    font_size, font_ref, bold, raw_color = _layer_font_spec(layer)
    font = resolve_font(font_size, font_ref, ctx.fonts, ctx.base_dir, bold=bold)
    color = parse_color(raw_color, (255, 255, 255, 255))

    scratch = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    draw = ImageDraw.Draw(scratch)
    if fixed_size is not None:
        gw, gh = max(4, fixed_size[0]), max(4, fixed_size[1])
    else:
        max_w = 8
        max_h = font_size
        for ch in chars:
            bbox = draw.textbbox((0, 0), ch, font=font)
            max_w = max(max_w, int(bbox[2] - bbox[0]))
            max_h = max(max_h, int(bbox[3] - bbox[1]))
        gw = max(8, max_w + 4)
        gh = max(12, max_h + 6)

    frames: list[Image.Image] = []
    for ch in chars:
        tile = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
        d = ImageDraw.Draw(tile)
        bbox = d.textbbox((0, 0), ch, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        tx = (gw - tw) / 2 - bbox[0]
        ty = (gh - th) / 2 - bbox[1]
        d.text((tx, ty), ch, font=font, fill=color)
        frames.append(tile)
    return frames, gw, gh


def _render_static_symbol(
    symbol: str, layer: WatchFaceLayer, ctx: RenderContext, gh: int
) -> Image.Image:
    font_size, font_ref, bold, raw_color = _layer_font_spec(layer)
    font = resolve_font(font_size, font_ref, ctx.fonts, ctx.base_dir, bold=bold)
    color = parse_color(raw_color, (255, 255, 255, 255))
    scratch = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    bbox = ImageDraw.Draw(scratch).textbbox((0, 0), symbol, font=font)
    sw = max(8, int(bbox[2] - bbox[0]) + 6)
    sh = max(gh, int(bbox[3] - bbox[1]) + 6)
    tile = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    tx = (sw - (bbox[2] - bbox[0])) / 2 - bbox[0]
    ty = (sh - (bbox[3] - bbox[1])) / 2 - bbox[1]
    d.text((tx, ty), symbol, font=font, fill=color)
    return tile


def _numeric_anchor_and_mode(
    layer: WatchFaceLayer, *, pad2: bool, max_x: int
) -> tuple[int, int]:
    """Return `(mode_hi16, anchor_x)` matching Xiaomi RTOS numeric alignment."""
    align = str(layer.properties.get("alignment", "right")).lower()
    if align == "left":
        mode = MODE_NUM_PAD2_LEFT if pad2 else MODE_NUM_LEFT
        return mode, max(0, min(max_x, layer.x))
    if align == "center" and not pad2:
        return MODE_NUM_CENTER, max(0, min(max_x, layer.x + layer.width // 2))
    mode = MODE_NUM_PAD2_RIGHT if pad2 else MODE_NUM_RIGHT
    return mode, max(1, min(max_x, layer.x + layer.width))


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
    - `True` (default): emit hardware-aligned live `0x07` widgets + `0x03` multi-frame
      image arrays (time, date, weekday, battery, steps, calories, heart rate, and
      multi-frame bound images) with `widget_count == count_0x02 + count_0x07`.
    - `False`: emit a pure `0x02` static-image container (`count_0x03 == 0`,
      `count_0x07 == 0`) for static-only diagnostics.
    """
    target_profile = profile or get_default_device_profile()
    max_x = target_profile.display.width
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

    static_widgets: list[tuple[int, int, int, bytes]] = []
    image_arrays: list[tuple[int, bytes]] = []
    value_descriptors_raw: list[tuple[int, bytes]] = []
    placements: list[tuple[int, int, int]] = []

    # Cache 11-frame digit arrays by (font_size, font_ref, bold, color) to keep .bin compact
    digit_array_cache: dict[tuple[int, str | None, bool, str | None], tuple[int, int, int]] = {}

    def add_static(x: int, y: int, img: Image.Image) -> None:
        elem_id = 0x02000000 + len(static_widgets)
        frame_bytes = _encode_single_frame(img, use_ezip=use_ezip)
        px, py = max(0, x), max(0, y)
        static_widgets.append((elem_id, px, py, frame_bytes))
        placements.append((elem_id, px, py))

    def add_value_widget(x: int, y: int, desc_bytes: bytes) -> None:
        val_id = 0x07000000 + len(value_descriptors_raw)
        value_descriptors_raw.append((val_id, desc_bytes))
        placements.append((val_id, max(0, x), max(0, y)))

    def get_digit_array(layer: WatchFaceLayer) -> tuple[int, int, int]:
        key = _layer_font_spec(layer)
        cached = digit_array_cache.get(key)
        if cached is not None:
            return cached
        frames, gw, gh = _render_text_glyphs(DIGIT_GLYPHS, layer, ctx)
        arr_id = 0x03000000 + len(image_arrays)
        image_arrays.append((arr_id, _encode_image_array_0x03(frames, use_ezip=use_ezip)))
        digit_array_cache[key] = (arr_id, gw, gh)
        return arr_id, gw, gh

    for layer in ordered_layers(project.layers):
        if not layer.visible:
            continue

        if not include_bindings:
            add_static(layer.x, layer.y, render_layer_tile(layer, ctx))
            continue

        # 1. Multi-frame bound IMAGE (e.g., 22-frame battery icon)
        frame_refs = layer.properties.get("frames")
        if (
            layer.type == LayerType.IMAGE
            and isinstance(frame_refs, list)
            and len(frame_refs) >= 2
            and layer.binding is not None
            and layer.binding.source == "battery.percent"
        ):
            loaded_frames: list[Image.Image] = []
            for ref in frame_refs:
                im = ctx.get_image(str(ref))
                if im is not None:
                    loaded_frames.append(
                        im.convert("RGBA").resize(
                            (max(1, layer.width), max(1, layer.height)),
                            Image.Resampling.LANCZOS,
                        )
                    )
            if len(loaded_frames) >= 2:
                arr_id = 0x03000000 + len(image_arrays)
                image_arrays.append(
                    (arr_id, _encode_image_array_0x03(loaded_frames, use_ezip=use_ezip))
                )
                n = len(loaded_frames)
                thresholds = [round(i * 100 / (n - 1)) for i in range(n)]
                desc = _build_image_switch_descriptor(
                    (MODE_IMAGE_SWITCH << 16) | SOURCE_BATTERY, arr_id, thresholds
                )
                add_value_widget(layer.x, layer.y, desc)
                continue

        # 2. Live DIGITAL_CLOCK (%H/HH, %M/mm, %S/ss, %H:%M/HH:mm, %H:%M:%S/HH:mm:ss)
        if layer.type == LayerType.DIGITAL_CLOCK:
            fmt = _layer_format_pattern(layer, "HH:mm")
            arr_id, gw, gh = get_digit_array(layer)
            y_pos = layer.y + max(0, (layer.height - gh) // 2)
            if fmt in ("%H", "HH", "H"):
                mode, ax = _numeric_anchor_and_mode(layer, pad2=True, max_x=max_x)
                add_value_widget(
                    ax, y_pos, _build_numeric_descriptor((mode << 16) | SOURCE_HOUR, arr_id)
                )
                continue
            if fmt in ("%M", "mm", "m"):
                mode, ax = _numeric_anchor_and_mode(layer, pad2=True, max_x=max_x)
                add_value_widget(
                    ax, y_pos, _build_numeric_descriptor((mode << 16) | SOURCE_MINUTE, arr_id)
                )
                continue
            if fmt in ("%S", "ss", "s"):
                mode, ax = _numeric_anchor_and_mode(layer, pad2=True, max_x=max_x)
                add_value_widget(
                    ax, y_pos, _build_numeric_descriptor((mode << 16) | SOURCE_SECOND, arr_id)
                )
                continue
            # Combined HH:MM or HH:MM:SS
            has_sec = "%S" in fmt or "ss" in fmt
            colon_img = _render_static_symbol(":", layer, ctx, gh)
            cw = colon_img.width
            total_w = (2 * gw + cw + 2 * gw + cw + 2 * gw) if has_sec else (2 * gw + cw + 2 * gw)
            align = str(layer.properties.get("alignment", "center")).lower()
            if align == "left":
                start_x = layer.x
            elif align == "right":
                start_x = layer.x + layer.width - total_w
            else:
                start_x = layer.x + (layer.width - total_w) // 2
            h_right = max(1, min(max_x, start_x + 2 * gw))
            add_value_widget(
                h_right,
                y_pos,
                _build_numeric_descriptor((MODE_NUM_PAD2_RIGHT << 16) | SOURCE_HOUR, arr_id),
            )
            add_static(start_x + 2 * gw, y_pos, colon_img)
            m_right = max(1, min(max_x, start_x + 2 * gw + cw + 2 * gw))
            add_value_widget(
                m_right,
                y_pos,
                _build_numeric_descriptor((MODE_NUM_PAD2_RIGHT << 16) | SOURCE_MINUTE, arr_id),
            )
            if has_sec:
                add_static(start_x + 4 * gw + cw, y_pos, colon_img)
                s_right = max(1, min(max_x, start_x + total_w))
                add_value_widget(
                    s_right,
                    y_pos,
                    _build_numeric_descriptor((MODE_NUM_PAD2_RIGHT << 16) | SOURCE_SECOND, arr_id),
                )
            continue

        # 3. Live DATE (%a/%A/EEE weekday, %d/dd day, %m/MM month, or combined DD/MM)
        if layer.type == LayerType.DATE:
            fmt = _layer_format_pattern(layer, "dd/MM")
            if fmt in ("%a", "%A", "EEE", "EEEE"):
                wd_frames, _, _ = _render_text_glyphs(
                    WEEKDAY_LABELS,
                    layer,
                    ctx,
                    fixed_size=(max(16, layer.width), max(16, layer.height)),
                )
                arr_id = 0x03000000 + len(image_arrays)
                image_arrays.append(
                    (arr_id, _encode_image_array_0x03(wd_frames, use_ezip=use_ezip))
                )
                desc = _build_image_switch_descriptor(
                    (MODE_IMAGE_SWITCH << 16) | SOURCE_WEEKDAY, arr_id, list(range(7))
                )
                add_value_widget(layer.x, layer.y, desc)
                continue
            arr_id, gw, gh = get_digit_array(layer)
            y_pos = layer.y + max(0, (layer.height - gh) // 2)
            if fmt in ("%d", "dd", "d"):
                mode, ax = _numeric_anchor_and_mode(layer, pad2=False, max_x=max_x)
                add_value_widget(
                    ax, y_pos, _build_numeric_descriptor((mode << 16) | SOURCE_DAY, arr_id)
                )
                continue
            if fmt in ("%m", "MM", "M"):
                mode, ax = _numeric_anchor_and_mode(layer, pad2=False, max_x=max_x)
                add_value_widget(
                    ax, y_pos, _build_numeric_descriptor((mode << 16) | SOURCE_MONTH, arr_id)
                )
                continue
            # Combined date -> live Day + static '/' + live Month
            slash_img = _render_static_symbol("/", layer, ctx, gh)
            sw = slash_img.width
            total_w = 2 * gw + sw + 2 * gw
            start_x = layer.x + max(0, (layer.width - total_w) // 2)
            add_value_widget(
                max(1, min(max_x, start_x + 2 * gw)),
                y_pos,
                _build_numeric_descriptor((MODE_NUM_RIGHT << 16) | SOURCE_DAY, arr_id),
            )
            add_static(start_x + 2 * gw, y_pos, slash_img)
            add_value_widget(
                max(0, min(max_x, start_x + 2 * gw + sw)),
                y_pos,
                _build_numeric_descriptor((MODE_NUM_LEFT << 16) | SOURCE_MONTH, arr_id),
            )
            continue

        # 4. Live numeric sensors (BATTERY, STEPS, CALORIES, HEART_RATE)
        sensor_source_map = {
            LayerType.BATTERY: SOURCE_BATTERY,
            LayerType.STEPS: SOURCE_STEPS,
            LayerType.CALORIES: SOURCE_CALORIES,
            LayerType.HEART_RATE: SOURCE_HEART_RATE,
        }
        source_id = sensor_source_map.get(layer.type)
        if source_id is not None:
            arr_id, _gw, gh = get_digit_array(layer)
            y_pos = layer.y + max(0, (layer.height - gh) // 2)
            mode, ax = _numeric_anchor_and_mode(layer, pad2=False, max_x=max_x)
            add_value_widget(
                ax, y_pos, _build_numeric_descriptor((mode << 16) | source_id, arr_id)
            )
            continue

        # 5. Static layer fallback (BACKGROUND, SHAPE, TEXT, ICON, PROGRESS, plain IMAGE)
        add_static(layer.x, layer.y, render_layer_tile(layer, ctx))

    wf_id = watchface_id if watchface_id is not None else DEFAULT_WATCHFACE_ID
    wf_name = project.metadata.name or "RedmiWatchFace"

    raw = build_xiaomi_container(
        watchface_id=wf_id,
        watchface_name=wf_name,
        widgets=static_widgets,
        preview_block=preview_block,
        value_descriptors_raw=value_descriptors_raw,
        image_arrays=image_arrays,
        placements=placements,
        screen_count=1,
    )

    report = inspect_binary_bytes(raw, source_name=f"{wf_name}.bin")
    verification = verify_binary_report(
        report,
        expected_width=target_profile.display.width,
        expected_height=target_profile.display.height,
        max_flash_bytes=target_profile.constraints.max_flash_bytes,
    )
    return raw, wf_id, wf_name, len(placements), verification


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
        help="Emit pure 0x02 static widgets only (omit live 0x03/0x07 tables)",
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
