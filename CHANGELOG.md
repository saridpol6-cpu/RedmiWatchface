# ประวัติการเปลี่ยนแปลง (CHANGELOG) — REDMI WATCH FACE STUDIO

บันทึกเฉพาะการเปลี่ยนแปลงที่เกิดขึ้นจริงในโครงการนี้

---

## ยังไม่ออกเวอร์ชัน (Unreleased)
วันที่ปรับปรุง: 2026-12-19 16:33 (Asia/Bangkok, UTC+7)

### Milestone สำคัญ — เปิดติดบน Redmi Watch 5 Lite จริง + เพิ่ม Live Data Mode (`0x07` + `0x03`) (2026-12-19 16:33 Asia/Bangkok, UTC+7)
- **ยืนยันบนฮาร์ดแวร์จริง (`M2352W1`, `v5.2.154`):** ไฟล์ `.bin` ที่ Compile จาก `RedmiWatchFaceStudio.exe` (SiFli SF52x eZip `43 08 20 00` + Slot ID `167210065`) **อัปโหลดผ่าน Gadgetbridge และแสดงผลบนหน้าจอนาฬิกาได้สำเร็จเป็นครั้งแรก** (โหมด Static `0x02`-only ภาพขึ้นครบ แต่ค่ายังไม่เดินตามเวลาจริง)
- **อัปเกรด `compiler/container.py` และ `compiler/encoder.py` เป็น Live Data Mode ตรงโครงสร้าง `CleanFace.face`:**
  - `build_xiaomi_container` รองรับ `placements` (รวมทั้ง `0x02` และ `0x07` ทำให้ `widget_count == count_0x02 + count_0x07`) และ `value_descriptors_raw` (รองรับทั้ง 20B numeric และ variable-length image switch)
  - สร้าง `_encode_image_array_0x03` (`sig=0x28`, แคชอาร์เรย์ตัวเลข 11 เฟรม `0..9,-`, 7 เฟรมวันในสัปดาห์ `Sun..Sat`, และอาร์เรย์ภาพหลายเฟรมเช่นแบต 22 เฟรม)
  - ผูกข้อมูลจริงครบทุกชนิด: ชั่วโมง (`0x14011108`), นาที (`0x14011110`), วินาที (`0x14011118`), วัน (`0x10011218`), เดือน (`0x11011210`), วันในสัปดาห์ (`0x20001220`), แบตเตอรี่ % (`0x10014108`), แบตหลายเฟรม (`0x20004108`), ก้าว (`0x10012108`), แคลอรี่ (`0x10012308`), ชีพจร (`0x10012208`)
  - เปลี่ยน GUI ใน `app/window.py` ให้ส่งออกแบบ **Live Data (`0x02 + 0x07 + 0x03`)** เป็นค่าเริ่มต้น (คง `flash_ready=False` จนกว่าจะยืนยันค่าเวลาและเซนเซอร์อัปเดตจริงบนนาฬิกา)
- อัปเดต `tests/test_compiler_phase3.py` (ผ่าน **46/46 tests** + `ruff check .`) และ Rebuild `RedmiWatchFaceStudio.exe`

### แก้ไขสำคัญ — ฝัง `ezip.exe` ใน `.exe` และโหมดส่งออก Static Safe (`0x02`-only) (2026-12-19 16:21 Asia/Bangkok, UTC+7)
- **สาเหตุที่ไฟล์ที่ส่งออกจาก `RedmiWatchFaceStudio.exe` (`CleanFaceKms_Editable2.bin`) อัปโหลดค้างบนเครื่องจริง:**
  1. ชุด `PyInstaller` เดิมไม่ได้ฝัง `ezip.exe` ใน `_internal/tools/` ทำให้เมื่อรันผ่าน `.exe` โปรแกรม fallback ไปใช้ Band-10 RLE (`e0 21 a5 5a`) แทน SiFli SF52x eZip (`43 08 20 00`)
  2. `compiler/encoder.py` เดิมเขียนทั้ง `0x02` และ `0x07`/`0x03` ซ้ำกัน ทำให้ `widget_count != count_0x02 + count_0x07`
- แก้ไข `compiler/ezip_codec.py` (`find_ezip_binary`) ให้ค้นหา `_internal/tools/ezip.exe` และ `tools/ezip.exe` ข้าง `sys.executable` อัตโนมัติ
- แก้ไข `scripts/build_exe.py` (`required_data_entries`) ให้ฝัง `tools/ezip.exe` หรือ `device_dumps/sifli_ezip/ezip.exe` ลงใน `_internal/tools/` อัตโนมัติเมื่อ Build `.exe`
- เพิ่มพารามิเตอร์ `include_bindings: bool = True` (และ CLI flag `--static-only`) ใน `compiler/encoder.py` และตั้งให้ GUI ใน `app/window.py` ส่งออกแบบ **Static Safe (`0x02`-only, `0x07=0`)** พร้อมแสดงบรรทัด `Image Codec` และ `Container Mode` ในหน้าต่างสรุปผลการ Compile
- เพิ่ม assertion ใน `tests/test_compiler_phase3.py` และผ่าน **46/46 tests** + `ruff check .`

### เพิ่มใหม่ — รองรับภาพหลายเฟรม (Multi-frame Image Layers) ใน Preview Engine (2026-12-19 15:52 Asia/Bangkok, UTC+7)
- เพิ่ม `_select_image_asset_ref` ใน `renderer/engine.py` ให้เลเยอร์ `IMAGE` ที่กำหนด `properties["frames"]` และ `binding` (เช่น `battery.percent` หรือ `steps.progress`) สลับเฟรมภาพอัตโนมัติตามค่าจำลองแบบเรียลไทม์ทั้งบน Canvas และโหมด Watch Preview (`F6`)
- เพิ่ม `test_multi_frame_image_switches_by_battery_level` ใน `tests/test_renderer.py` รวมเป็น **46 tests PASS** และ Rebuild `RedmiWatchFaceStudio.exe`

### เพิ่มใหม่ — โหมด Watch Preview (F6) ใน RedmiWatchFaceStudio (2026-12-19 15:42 Asia/Bangkok, UTC+7)
- สร้าง `designer/preview_dialog.py` (`WatchPreviewDialog`) แสดงหน้าปัดขนาดจริง `410 × 502` ในกรอบนาฬิกา Redmi Watch 5 Lite แบบสะอาดตา พร้อมสลับ **Active / AOD Mode**, เดินเวลาจริงทุก 1 วินาที (`Live Clock`), สไลเดอร์จำลองแบตเตอรี่/ชีพจร/ก้าว/แคลอรี่, แสดงค่า `AOD Lit Pixels %` และปุ่มส่งออก PNG
- เชื่อมเข้าเมนู **Preview → เปิดโหมด Preview นาฬิกา (410×502)… (`F6`)** และปุ่มบน Toolbar ใน `app/window.py`
- แก้ไขชื่อ Data Binding ใน `templates/activity_track_410x502.rwfs` (`heart_rate.bpm`, `steps.count`, `calories.kcal`, `battery.percent`) ให้แสดงค่าจำลองจริงในโหมด Preview
- เพิ่ม `test_watch_preview_dialog_renders_active_and_aod` ใน `tests/test_desktop_ui.py` (รวมเป็น **45 tests PASS**) และ Rebuild `RedmiWatchFaceStudio.exe`

### ปิดงาน Codec `43 08 20 00` (SiFli SF32LB523 eZip — 2026-12-19 15:25 Asia/Bangkok, UTC+7)
- ยืนยันว่า **Redmi Watch 5 Lite (`M2352W1`)** ใช้ชิป **SiFli SF32LB523** และสตรีม `43 08 20 00` ใน `CleanFace.face` คือ **SiFli SF52x eZip** ทางการ (`OpenSiFli/SiFli-SDK`, Apache-2.0) — ถอดรหัส Preview ของ `CleanFace.face` ออกมาเป็น PNG จริงได้ 100% และเข้ารหัสกลับได้หัว `43 08 20 00` + พาเลตตรงไบต์ต่อไบต์
- สร้างโมดูล `compiler/ezip_codec.py` (`encode_sifli_ezip_payload`, `encode_xiaomi_ezip_block`, `decode_xiaomi_ezip_block`, `find_ezip_binary`, `is_ezip_available`) และเชื่อมเข้ากับ `compiler/encoder.py` (`--codec auto|ezip|rle`) + `compiler/compression.py` (`decode_image_block` รองรับ `0x00000C28` อัตโนมัติ)
- เพิ่มเทมเพลต `templates/activity_track_410x502.rwfs` (15 เลเยอร์ + AOD 1.72%) และเพิ่มชุดทดสอบ `test_sifli_ezip_4308_round_trip_when_available` + `test_activity_track_template_loads_and_validates_cleanly` รวมเป็น **44 tests PASS**
- สร้างไฟล์ทดสอบ `device_dumps/ActivityTrack_Minimal_eZip.bin` (`29,192` B) และ `device_dumps/ActivityTrack_eZip.bin` (`32,392` B) พร้อม `watchface_id="167210065"` (คง `flash_ready=False` จนกว่าจะทดสอบเปิดติดบนเครื่องจริง)

### อัปเดต Compiler & Desktop App (`167210065` Slot ID + Size Guard — 2026-12-19 14:29 Asia/Bangkok, UTC+7)
- ตั้งค่า `DEFAULT_WATCHFACE_ID = "167210065"` (Slot ID ที่ยืนยันแล้วว่าผ่านบน `M2352W1` / `v5.2.154`) และ `RECOMMENDED_MAX_BIN_BYTES = 250 * 1024` ใน `compiler/encoder.py` พร้อม flag `--watchface-id` ใน CLI
- ปรับหน้าต่าง Compile ใน `app/window.py` (`RedmiWatchFaceStudio.exe`) ให้ยืนยัน/แก้ไข Watchface Slot ID (ค่าเริ่มต้น `167210065`), แจ้งเตือนหากขนาดไฟล์เกิน `250 KB`, และแสดงสถานะ `43 08 20 00` ตามจริง (`flash_ready=False`)
- เพิ่ม assertion ใน `tests/test_compiler_phase3.py` และ Build `RedmiWatchFaceStudio.exe` ใหม่ด้วย `scripts/build_exe.py`

### ผลพิสูจน์ `watchface_id` vs `watchface_name` บนเครื่องจริง (2026-12-19 14:24 Asia/Bangkok, UTC+7)
- **`CleanFace_SameId.bin`** (`watchface_id="167210065"`, `name="CleanFac1"`, `159 KB`): **PASSED** — ยืนยันว่าเปลี่ยนชื่อหน้าปัดได้อิสระเมื่อคง ID `167210065` เดิม
- **`CleanFaceKms.bin`** (`watchface_id="167210065"`, `name="CleanFaceKms"`, `724 KB`): **FAILED** (ค้างระหว่างอัปโหลด) — ควรคุมขนาด `.bin` ให้ใกล้เคียง ~`150–250 KB`
- เพิ่มพารามิเตอร์ `watchface_id: str | None = None` ใน `compiler/encoder.py` (`ea6b084`)

### ผลพิสูจน์บนฮาร์ดแวร์จริง (`watchface_id` / `watchface_name` — 2026-12-19 14:15 Asia/Bangkok, UTC+7)
- บน **Xiaomi Redmi Watch 5 Lite (`M2352W1`, `v5.2.154`)** ผ่าน Gadgetbridge:
  - `CleanFace.bin` ต้นฉบับ (`watchface_id="167210065"`, `watchface_name="CleanFace"`): **PASSED** (ติดตั้งและแสดงผลปกติ)
  - `CleanFaceTest.bin` (เปลี่ยนแค่ 2 ไบต์: `167210066` / `CleanFac1`): **FAILED** (ค้างระหว่างอัปโหลด)
  - `RWFS_Probe1.bin` (`990000001` / `RWFS_Probe1`): **FAILED** (ค้างระหว่างอัปโหลด)
- ยืนยันว่าทั้งสองไฟล์อ้างอิง (`CleanFace.face` และ `CleanFaceKms.face`) ใช้ `watchface_id="167210065"` เดียวกัน และจำเป็นต้องตรวจสอบเงื่อนไข ID/ชื่อไฟล์กับ Firmware `v5.2.154` ควบคู่กับการถอดรหัส `43 08 20 00`

### ผลทดสอบบนฮาร์ดแวร์จริง (Hardware Test Finding — 2026-12-19 12:07 Asia/Bangkok, UTC+7)
- **Xiaomi Redmi Watch 5 Lite (`M2352W1`, `v5.2.154`):** เชื่อมต่อผ่าน Gadgetbridge และส่ง `Bento Health 410x502.bin` (`80,092` ไบต์) สำเร็จ แต่ **นาฬิการีบูทและหน้าปัดไม่ปรากฏ** (คง `flash_ready=False`)
- ตรวจสอบ `compiler/container.py` พบสาเหตุโครงสร้างที่ต้องแก้ไขเทียบกับไฟล์ `.face` ที่เปิดติดจริง:
  1. `screen_count=2` แต่ `build_xiaomi_container` เขียนข้อมูลเพียง 1 screen
  2. `0x07` `value_descriptors` อ้างถึง `image_array_id` (`0x030000xx`) ที่ยังไม่มีตาราง `0x03` จริง
  3. `0xBC` (`digit_table`) และ `0xC4` (`image_elem_table`) ชี้ตารางซ้ำกัน
  4. รูปแบบหัวเฟรมภาพภายในต้องเทียบกับ `0x43 0x08 0x20 0x00` บน `CleanFace.face` ของรุ่นนี้โดยตรง

### เพิ่มใหม่ — Phase 5: Windows Executable Packaging (`PyInstaller`) & Integration Verification (2026-12-19 11:25 Asia/Bangkok, UTC+7)
- เพิ่ม optional dependency `packaging = ["pyinstaller>=6.6.0"]` ใน `pyproject.toml`
- สร้าง [scripts/build_exe.py](scripts/build_exe.py) และ [build_windows.bat](build_windows.bat) สำหรับสร้าง Windows Executable (`dist/RedmiWatchFaceStudio/RedmiWatchFaceStudio.exe` แบบ `--onedir --windowed` พร้อมฝัง `templates/` และ `device/device_profiles.json`)
- ทดสอบ Build จริงด้วย `PyInstaller 6.22.3` สำเร็จ (`RedmiWatchFaceStudio.exe` `5.06 MB`, โฟลเดอร์รวม `114.91 MB`; ไม่ commit `dist/`, `pyinstaller_build/`, `*.spec`)
- เพิ่ม [tests/test_packaging_config.py](tests/test_packaging_config.py) (2 tests) รวมเป็น **42 tests** และอัปเดต [docs/TEST_REPORT.md](docs/TEST_REPORT.md)

### เพิ่มใหม่ — Phase 4 (Part 2): Offline Xiaomi Protobuf Wire Codec & Protocol Framing (2026-12-19 11:22 Asia/Bangkok, UTC+7)
- สร้าง `installer/protobuf_wire.py` (Pure-Python Protobuf wire encoder/decoder สำหรับ `varint`, `length-delimited`, `fixed32` ไม่เพิ่ม dependency ภายนอก)
- สร้าง `installer/protocol.py` (UUID ที่ตรวจพบจริง `0000fdaa` / `0000fcc0`, `WatchFaceTransferState` explicit state machine, `encode_research_frame` / `decode_research_frame` พร้อม CRC32, `chunk_payload` และ `build_transfer_plan` แบบ Dry-run เท่านั้น)
- จัดทำเอกสารวิจัย [docs/PHASE4_BLE_PROTOCOL_RESEARCH.md](docs/PHASE4_BLE_PROTOCOL_RESEARCH.md) แยกชัดเจนระหว่าง **Observed**, **Offline Research**, และ **Not Verified**
- เพิ่มชุดทดสอบ `tests/test_installer_protocol.py` (5 tests) รวมเป็น **40 tests** (ยังคงล็อก `protocol_verified=False`, `pairing_supported=False`, `can_transfer=False`)

### บันทึกข้อมูลอุปกรณ์จริง & แก้ไข Bluetooth Classic 64-bit (2026-12-19 11:17 Asia/Bangkok, UTC+7)
- บันทึกข้อมูลยืนยันจาก **Xiaomi Redmi Watch 5 Lite** เครื่องจริงของเจ้าของโครงการลงใน [docs/DEVICE_PROFILE_TEMPLATE.md](docs/DEVICE_PROFILE_TEMPLATE.md): Model Number `M2352W1`, Firmware `v5.2.154` *(คง `firmware_version: null` ใน `device/device_profiles.json` เพื่อไม่ hardcode เวอร์ชันในโค้ด)*
- แก้ไข `scan_classic_bluetooth_devices` ใน `installer/bluetooth.py` (กำหนด `argtypes`/`restype` = `wintypes.HANDLE` สำหรับ `bthprops.cpl` บน Windows 64-bit) และเพิ่มการอ่าน GAP `device_name` (`0x2A00`)
- บันทึกผลการสแกน Read-only BLE จริง: พบ Service ของ Xiaomi HyperOS (`0000fcc0`, `0000fdaa`, `e73e0001`) แต่ไม่มี Standard Device Information Service (`0x180A`) / Battery Service (`0x180F`)

### แก้ไข — Fresh-Clone Fix & BLE Discovery Update (2026-12-19 10:52 Asia/Bangkok, UTC+7)
- แก้ไขปัญหา `ModuleNotFoundError: No module named 'installer.pairing'` เมื่อ Clone Repository ใหม่ (และบน GitHub Actions CI) โดยเพิ่ม `!installer/pairing.py` ใน `.gitignore` และนำ `installer/pairing.py` (`PairingReadiness`, `get_pairing_readiness`) กลับเข้าสู่ Git (ยังคงล็อก `pairing_supported=False`)
- เพิ่ม Service UUID prefix `"0000fdaa"` ใน `XIAOMI_CANDIDATE_SERVICE_PREFIXES` (`installer/bluetooth.py`) หลังตรวจพบจริงคู่กับ Xiaomi SIG ID `0x038F` บน BLE scan แบบ Read-only และเพิ่ม assertion ใน `tests/test_installer_ble.py`
- สร้างรายงานผลการทดสอบอย่างเป็นทางการ [docs/TEST_REPORT.md](docs/TEST_REPORT.md) และปรับตัวเลขเอกสารให้สอดคล้องกับผลทดสอบจริง

### การทดสอบ (Testing — 2026-12-19 10:52 Asia/Bangkok, UTC+7)
- รัน `.\.venv\Scripts\python.exe -m ruff check .` ผ่าน 0 errors (`All checks passed!`)
- รัน `$env:QT_QPA_PLATFORM="offscreen"; .\.venv\Scripts\python.exe -m pytest` ผ่าน **35/35 tests** (`2.64s`, 0 warnings)
- ทดสอบ Read-only BLE Adapter Capability บน Windows (`mode: ble`, พบ 1 Xiaomi candidate `0x038F` / `0000fdaa`, ยังไม่เชื่อมต่อ GATT จนกว่าผู้ใช้จะยืนยันตัวเรือน)

### เพิ่มใหม่ — ปิดงาน Phase 3 (Software/Codec Complete): Xiaomi 5A A5 34 12 RLE v1/v2 & Palette/BGRA (2026-12-18 15:28 Asia/Bangkok, UTC+7)
- พัฒนาตัวเข้ารหัส/ถอดรหัสภาพมาตรฐาน `5A A5 34 12` ใน `compiler/compression.py` (`encode_rle_v1`, `decode_rle_v1`, `encode_rle_v2`, `decode_rle_v2`, `encode_image_block`, `decode_image_block`, `encode_preview_block`) อ้างอิงสเปกเปิด MIT `utsabfdahal/band10-toolkit`
  - รองรับ 8-bit Indexed Palette (`sign = 0x10`, 256×4 BGRA) + RLE v2 (`E0 21 A5 5A`) เมื่อสี <= 256 สี
  - รองรับ 32-bit True-color BGRA (`sign = 0x00`) + RLE v1 เมื่อสี > 256 สี และถอดรหัส RGB565 (`0x03`) / RGB565A8 (`0x06`)
- อัปเกรด `compiler/encoder.py` และ `compiler/container.py` ให้เข้ารหัสภาพ Widget และ Preview `244×298` ด้วย RLE v1/v2 พร้อมทดสอบ Round-trip ระดับพิกเซลใน `tests/test_compiler_phase3.py` (รวมเป็น **35 tests**)

### การทดสอบ (Testing — 2026-12-18 15:28 Asia/Bangkok, UTC+7)
- รัน `ruff check .` ผ่าน 0 errors และ `pytest` ผ่าน 35/35 tests (0 warnings)

### ข้อจำกัดที่ทราบ (Known Limitations)
- คงสถานะ `flash_ready=False` จนกว่าจะได้ทดสอบเปิดและติดตั้งไฟล์ `.bin` บนเครื่อง **Redmi Watch 5 Lite** จริง

---

### เพิ่มใหม่ (2026-12-18 14:28 Asia/Bangkok, UTC+7)
- เพิ่มระบบค้นหา **Bluetooth Classic (BR/EDR)** ผ่าน `bthprops.cpl` (`scan_classic_bluetooth_devices` และ `scan_any_bluetooth_devices_sync` ใน `installer/bluetooth.py`) เพื่อให้เครื่องที่ใช้ตัวรับรุ่นเก่า (`Generic Bluetooth Radio` ที่ไม่รองรับ BLE Central Role) สแกนและแสดงรายการอุปกรณ์ Bluetooth ได้โดยไม่เกิด error
- อัปเดตหน้าต่าง **Install → เชื่อมต่อ / ตรวจสอบนาฬิกา BLE (Research Mode — Read-only)…** ใน `app/window.py` ให้แสดงทั้งผลสแกน BLE และ Classic Fallback อย่างชัดเจน
- เพิ่ม `test_classic_fallback_when_ble_unavailable` ใน `tests/test_installer_ble.py` รวมเป็น **33 tests**

### การทดสอบ (Testing — 2026-12-18 14:28 Asia/Bangkok, UTC+7)
- รัน `ruff check .` ผ่าน 0 errors และ `pytest` ผ่าน 33/33 tests

---

### แก้ไข (2026-12-18 14:16 Asia/Bangkok, UTC+7)
- แก้ไขปัญหา `Thread is configured for Windows GUI but callbacks are not working` เมื่อสแกน/เชื่อมต่อ BLE จากหน้าต่าง PySide6 โดยย้าย `scan_ble_devices_sync` และ `inspect_ble_device_gatt_sync` ใน `installer/bluetooth.py` ไปรันบน worker thread แยกจาก COM STA thread หลัก
- เพิ่ม `test_run_in_worker_thread_executes_off_main_thread` ใน `tests/test_installer_ble.py` รวมเป็น **32 tests**

### การทดสอบ (Testing — 2026-12-18 14:16 Asia/Bangkok, UTC+7)
- รัน `ruff check .` ผ่าน 0 errors และ `pytest` ผ่าน 32/32 tests

---

### เพิ่มใหม่ (2026-12-18 14:11 Asia/Bangkok, UTC+7)
- เพิ่มความสามารถ **เชื่อมต่อนาฬิกาผ่าน BLE แบบ Read-only GATT** (`inspect_ble_device_gatt`, `inspect_ble_device_gatt_sync`, `decode_standard_characteristic` ใน `installer/bluetooth.py`) พร้อมติดตั้ง `bleak` (`3.1.0`) ในสภาพแวดล้อมหลัก
- ปรับปรุงเมนู **Install → เชื่อมต่อ / ตรวจสอบนาฬิกา BLE (Research Mode — Read-only)…** ใน `app/window.py` ให้กดสแกน เลือกนาฬิกา และเชื่อมต่ออ่าน Model Number, Firmware Revision, Battery และรายการ GATT Services ได้จริง (โดยไม่ส่งคำสั่งเขียนหรือแฟลชไฟล์ใด ๆ)
- เพิ่มการทดสอบ `test_decode_standard_gatt_characteristics` ใน `tests/test_installer_ble.py` รวมเป็น **31 tests**

### การทดสอบ (Testing — 2026-12-18 14:11 Asia/Bangkok, UTC+7)
- รัน `ruff check .` ผ่าน 0 errors และ `pytest` ผ่าน 31/31 tests

---

### เพิ่มใหม่ — Phase 4 (Part 1): BLE Research Scanner & Guardrails (2026-12-18 14:06 Asia/Bangkok, UTC+7)
- พัฒนา `installer/bluetooth.py` (`classify_ble_device`, `scan_ble_devices`, `scan_ble_devices_sync`, `is_bleak_available`) สำหรับสแกนอุปกรณ์ BLE แบบ Read-only และคัดกรองอุปกรณ์ตระกูล Xiaomi/Redmi (SIG ID `0x038F`, Wearable UUIDs, ชื่อรุ่น)
- สร้าง `installer/pairing.py` (`get_pairing_readiness`) และ `installer/transfer.py` (`ensure_transfer_allowed`, `TransferBlockedError`) เพื่อล็อกการ Pairing/Transfer ไว้ใน Research Mode จนกว่าจะพิสูจน์โปรโตคอลที่ปลอดภัย
- เชื่อมเมนู **Install → ค้นหาอุปกรณ์ BLE (Research Mode — Read-only)…** เข้ากับ `app/window.py`
- เพิ่มชุดทดสอบ `tests/test_installer_ble.py` (2 tests) รวมเป็น **30 tests**

### การทดสอบ (Testing — 2026-12-18 14:06 Asia/Bangkok, UTC+7)
- รัน `ruff check .` ผ่าน 0 errors และ `pytest` ผ่าน 30/30 tests

---

### เพิ่มใหม่ (2026-12-18 14:00 Asia/Bangkok, UTC+7)
- อัปเกรด `compiler/container.py` (`XiaomiValueDescriptor`) และ `compiler/encoder.py` (`LAYER_BINDING_CODES`) ให้สร้างและอ่านตาราง Data-Bound Widget Descriptors (`0x07` Table) ตามรหัสจริงที่พบใน `CleanFace.face` (`0x14011108`, `0x10011218`, `0x10014108`, `0x10012108`, `0x10012308`, `0x20004108`)
- เพิ่มเทมเพลตหน้าปัดสไตล์ Bento Grid [templates/bento_health_410x502.rwfs](templates/bento_health_410x502.rwfs) (14 เลเยอร์ + AOD) พร้อมทดสอบ schema/validation

### การทดสอบ (Testing — 2026-12-18 14:00 Asia/Bangkok, UTC+7)
- ทดสอบ `parse_xiaomi_container` บน `CleanFace.face` อ่าน `value_descriptors` ได้ครบทั้ง 11 รายการ
- รัน `ruff check .` ผ่าน 0 errors และ `pytest` ผ่าน 28/28 tests

---

### เพิ่มใหม่ (2026-12-18 13:39 Asia/Bangkok, UTC+7)
- เพิ่มไฟล์ `run_studio.bat` ที่ root ของโครงการสำหรับเปิดโปรแกรมบน Windows ด้วยการดับเบิลคลิก หรือลากไฟล์ `.rwfs` มาวางบนไฟล์ `.bat` (รองรับอาร์กิวเมนต์ `--blank` และพาธไฟล์โปรเจกต์)

### การทดสอบ (Testing — 2026-12-18 13:39 Asia/Bangkok, UTC+7)
- ทดสอบ `cmd /c "run_studio.bat --help"` ผ่าน
- รัน `ruff check .` ผ่าน 0 errors และ `pytest` ผ่าน 27/27 tests

---

### เพิ่มใหม่ (2026-12-18 11:44 Asia/Bangkok, UTC+7)
- สร้างคู่มือการใช้งานฉบับสมบูรณ์ภาษาไทย [docs/USER_GUIDE.md](docs/USER_GUIDE.md)
- เพิ่มเทมเพลตหน้าปัดเข็มสไตล์สปอร์ต [templates/analog_sport_410x502.rwfs](templates/analog_sport_410x502.rwfs) พร้อมชุดทดสอบ schema/validation
- เพิ่มรายละเอียด Data-Bound Widget Descriptors (`0x07` Table) ที่ถอดรหัสได้จาก `CleanFace.face` ลงใน `docs/BINARY_FORMAT_SPEC.md`

### แก้ไข (Fixed)
- แก้ไข `DeprecationWarning` ของ Pillow 14 ใน `compiler/compression.py` (`Image.getdata()` -> `get_flattened_data()`)

### การทดสอบ (Testing — 2026-12-18 11:44 Asia/Bangkok, UTC+7)
- รัน `ruff check .` ผ่าน 0 errors
- รัน `pytest` ผ่าน 27/27 tests (0 warnings)

---

### เพิ่มใหม่ — Milestone Phase 3 (Part 1): Xiaomi Container Reverse Engineering & Experimental Compiler (2026-12-18 10:47 Asia/Bangkok, UTC+7)
- วิเคราะห์โครงสร้าง Binary จริงของ Xiaomi Redmi Watch 5 Lite จากไฟล์ตัวอย่างสาธารณะ `CleanFace.face` (159,108 ไบต์) และ `CleanFaceKms.face` (724,424 ไบต์) ใน `device_dumps/` (ไม่ถูก commit) และบันทึกสเปกลงใน `docs/BINARY_FORMAT_SPEC.md` และ `docs/BINARY_RESEARCH_CHECKLIST.md`
- สร้าง `compiler/container.py` (`parse_xiaomi_container`, `build_xiaomi_container`) รองรับโครงสร้าง `5A A5 34 12` (File Header 172B, Watchface ID/Name, Screen Header, Widget Table `0x0100`, พิกัด `(x, y)` และ Preview Header `0x00000C28` ขนาด `244×298`)
- สร้าง `compiler/compression.py` (Image Quantization, 32-bit Palette Packing, Experimental RLE และ Preview Block Builder)
- สร้าง `compiler/encoder.py` (`compile_project_bytes`, `compile_project_to_bin` และ CLI `python -m compiler.encoder`) แปลง `.rwfs` เป็น Container `5A A5 34 12` พร้อม Round-trip Verification อัตโนมัติ (`flash_ready=False`, `experimental=True`)
- อัปเกรด `compiler/parser.py` และ `compiler/verifier.py` ให้ Parse และตรวจความถูกต้องเชิงโครงสร้างของไฟล์ `5A A5 34 12` จริงได้
- เชื่อมเมนู **Compile → ส่งออก Container 5A A5 34 12 (.bin/.face) [Experimental]…** ใน `app/window.py` พร้อมคำเตือนสถานะ Experimental อย่างชัดเจน
- เพิ่มชุดทดสอบ `tests/test_compiler_phase3.py` (4 tests) รวมเป็น **26 tests**

### การทดสอบ (Testing — 2026-12-18 10:47 Asia/Bangkok, UTC+7)
- รัน `ruff check .` ผ่าน 0 errors
- รัน `pytest` (รวม Offscreen PySide6 UI และ Phase 3 Container Round-trip) ผ่าน 26/26 tests บน Python 3.11.9 (Windows)
- ทดสอบ Parse & Verify แบบ Read-only บน `device_dumps/CleanFace.face` และ `device_dumps/CleanFaceKms.face` ได้ `structural_valid=True`, `errors=[]`

### ข้อจำกัดที่ทราบ (Known Limitations)
- สตรีมบีบอัดพิกเซลภายใน `0x43 0x08 0x20 0x00` (`bd f7 00 8c ...` MSB-first) ยังไม่ถอดรหัสได้สมบูรณ์แบบ Byte-for-byte จึงยังตั้ง `flash_ready=False` (ห้ามแฟลชลงนาฬิกาจริงจนกว่าจะยืนยัน codec และทดสอบกับเครื่องจริง)

---

## Milestone Phase 2: Desktop Editor MVP
วันที่ปรับปรุง: 2026-12-18 09:28 (Asia/Bangkok, UTC+7)

### เพิ่มใหม่ — Milestone Phase 2: Desktop Editor MVP (2026-12-18 09:28 Asia/Bangkok, UTC+7)
- สร้างแอปพลิเคชัน Windows Desktop ด้วย `PySide6-Essentials` (`app/main.py`, `app/window.py`, `app/settings.py`, `app/theme/dark.py`) สไตล์ Professional Dark UI พร้อมใช้งานได้เต็มรูปแบบโดยไม่ต้องเชื่อมต่อ Bluetooth
- สร้าง Preview Engine แบบ Headless ด้วย Pillow (`renderer/engine.py`, `renderer/preview.py`, `renderer/fonts.py`, `renderer/images.py`) รองรับการเรนเดอร์ 410 × 502 ทั้ง Active Mode และ AOD Mode, คำนวณ `compute_lit_pixel_ratio`, ส่งออกภาพ PNG และรองรับการฝังรูปภาพ PNG/JPEG/BMP และฟอนต์ TTF/OTF เป็น Base64 Data URI ในไฟล์ `.rwfs`
- สร้างระบบองค์ประกอบหน้าปัดครบ 11 ประเภท (`components/registry.py`): Digital Clock, Analog Clock, Date, Battery, Steps, Calories, Heart Rate, Progress (Arc/Bar), Text, Shape และ Image
- สร้างโมเดลจัดการเอกสารและประวัติการแก้ไข `EditorDocument` (`designer/document.py`) รองรับ Undo/Redo สูงสุด 200 ขั้น, การจัดแนวและกระจายวัตถุ (`designer/tools.py`), ระบบตรวจสอบความถูกต้องและอัตราพิกเซลสว่างของ AOD (`designer/diagnostics.py`) และระบบบันทึกสำรองอัตโนมัติแบบไม่ทับไฟล์ผู้ใช้ (`designer/autosave.py`)
- สร้างชุด Widget ของ Visual Designer: `CanvasView` 410 × 502 (`designer/canvas.py` — Drag & Drop, Select, Move, Resize handle, Grid, Snap, Safe Area, Zoom), `LayersPanel` (`designer/layers.py`), `PropertiesPanel` (`designer/properties.py`), `ComponentPalette` & `SimulationPanel` (`designer/palette.py`), `AssetsPanel` & `DiagnosticsPanel` (`designer/panels.py`)
- เชื่อมเมนูตรวจสอบไฟล์ `.bin` แบบ Read-only เข้ากับ `compiler.parser` และแสดงสถานะตามจริงสำหรับ Native Compiler (Phase 3 — ยังไม่เปิดใช้งาน) และ Bluetooth Installer (Phase 4 — Research Mode)
- เพิ่มชุดทดสอบอัตโนมัติสำหรับ Phase 2 (`tests/test_renderer.py`, `tests/test_editor_document.py`, `tests/test_desktop_ui.py`) และอัปเดต GitHub Actions CI ให้รันทั้ง Headless และ Offscreen Qt UI (`QT_QPA_PLATFORM=offscreen`)

### เปลี่ยนแปลง (Changed)
- ปรับ dependency ส่วน UI ใน `pyproject.toml` และ `requirements.txt` เป็น `PySide6-Essentials>=6.7.0` เพื่อลดขนาดแพ็กเกจที่ไม่จำเป็น (เช่น QtWebEngine) และเพิ่ม entry point `rwfs-studio`

### การทดสอบ (Testing — 2026-12-18 09:28 Asia/Bangkok, UTC+7)
- รัน `ruff check .` ผ่าน 0 errors
- รัน `pytest` (รวม Offscreen PySide6 UI) ผ่าน 22/22 tests บน Python 3.11.9 (Windows)

### ข้อจำกัดที่ทราบ (Known Limitations)
- ยังไม่สามารถ Compile ไฟล์ `.bin` สำหรับ Redmi Watch 5 Lite จริงได้ จนกว่าจะได้ไฟล์ `.bin` อ้างอิงจริงมายืนยัน Byte Layout
- Data Bindings ทุกชนิดยังแสดงและจำลองในสถานะ `simulated` จนกว่าจะยืนยันกับ Firmware ของนาฬิกาจริง
- ยังไม่สามารถติดตั้งหน้าปัดผ่าน Bluetooth ได้จริง (ล็อกอยู่ใน Research Mode)
- ยังไม่มีไฟล์ `LICENSE` รอเจ้าของโครงการเลือกใบอนุญาตอย่างเป็นทางการ

---

## Milestone Phase 1 — Foundation & Binary Research Prototype
วันที่ปรับปรุง: 2026-12-18 08:08 (Asia/Bangkok, UTC+7)

### เพิ่มใหม่ (Added)
- วางโครงสร้างพื้นฐานของโครงการ (`pyproject.toml`, `requirements.txt`, `.gitignore`, `.env.example`, `.github/workflows/tests.yml`)
- สร้างโมดูล `device/` พร้อม `device/device_profiles.json` และ `device/redmi_watch_5_lite.py` สำหรับเก็บข้อมูลพื้นฐาน Redmi Watch 5 Lite (410 × 502, Device Type 3652) พร้อมสถานะการยืนยัน (`*_verified=false`, `firmware_version=null`)
- สร้างโมดูล `project/` สำหรับรูปแบบโปรเจกต์ `.rwfs` v1.0.0 (`schema.py`, `loader.py`, `saver.py`, `validator.py`) และเทมเพลตเริ่มต้น `templates/default_digital_410x502.rwfs`
- สร้างโมดูล `compiler/` ระยะที่ 1 (`parser.py`, `verifier.py`) สำหรับตรวจสอบไฟล์ `.bin` แบบ Read-only (ตรวจ Magic Bytes, Adler-32/CRC32/SHA-256, Embedded PNG, Resource Table Pointer Bounds/Overlap) และรองรับ CLI `python -m compiler.parser`
- สร้างโมดูล `installer/bluetooth.py` ในโหมด Research Mode ที่ล็อกไม่ให้ส่งคำสั่ง BLE ที่ยังไม่ผ่านการพิสูจน์
- สร้างชุดทดสอบอัตโนมัติ (`tests/test_device_profile.py`, `tests/test_project_schema.py`, `tests/test_binary_parser.py`)
- จัดทำเอกสารภาษาไทยครบชุด (`README.md`, `PROJECT_PLAN.md`, `docs/TECHNICAL_ARCHITECTURE.md`, `docs/DEVICE_PROFILE_TEMPLATE.md`, `docs/BINARY_RESEARCH_CHECKLIST.md`, `docs/BINARY_FORMAT_SPEC.md`, `docs/DEVELOPMENT_SETUP.md`, `docs/DEVELOPMENT_STATUS.md`, `docs/AI_HANDOFF.md`)

### งานวิจัย (Research)
- ตรวจสอบแหล่งข้อมูลสาธารณะสำหรับ Xiaomi Redmi Watch 5 Lite (HyperOS RTOS/NuttX, 410 × 502, Device Type 3652, Protobuf BLE)
- บันทึกผลการค้นหาว่าไม่พบ Repository สาธารณะ `small2cats/xiaomi-watchface-toolkit` บน GitHub ณ วันที่ 2026-12-18

### การทดสอบ (Testing)
- รัน `ruff check .` ผ่าน 0 errors
- รัน `pytest` ผ่าน 11/11 tests บน Python 3.11.9 (Windows)
