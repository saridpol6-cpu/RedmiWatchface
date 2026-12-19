# บันทึกส่งต่องานระหว่างโมเดล AI (AI HANDOFF)

- **วันที่และเวลาจริง:** 2026-12-19 16:33 (Asia/Bangkok, UTC+7)
- **โมเดลที่ใช้ใน Session นี้:** Gemini Helium (Medium)
- **Repository:** https://github.com/saridpol6-cpu/RedmiWatchface
- **Branch:** `main`
- **Base Commit ก่อนจบ Session นี้:** `6fede6ecfa538e1dc362dc94b2a94758fc39aa79`
- **Phase / Milestone ปัจจุบัน:** **Phase 3 (Software/Codec Complete, `flash_ready=False`) + Phase 4 (Offline Protobuf/BLE Research) + Phase 5 (PyInstaller `.exe` Build Verified, `42/42 tests PASS`)**

---

## 1. งานที่ทำเสร็จใน Session นี้

- Clone Repository `saridpol6-cpu/RedmiWatchface` ลงที่ `e:\AntigravityEA\RedmiWatchface` ที่ Commit `6fede6e` และสร้าง Python 3.11.9 `.venv` พร้อมติดตั้ง `pip install -e ".[ble,ui,dev]"`
- **พบและแก้ไขบั๊ก Fresh Clone สำคัญ:** กฎ `*pairing*` ใน `.gitignore` ทำให้ Git ไม่ได้ Commit `installer/pairing.py` ขึ้น GitHub จึงเพิ่ม `!installer/pairing.py` ใน `.gitignore` และสร้าง `installer/pairing.py` (`PairingReadiness`, `get_pairing_readiness`) กลับเข้าสู่ Repository (คงล็อก `pairing_supported=False`, `requires_device_auth=True`)
- ทดสอบสแกน BLE แบบ Read-only บนเครื่องพัฒนา (`mode: ble`, พบ 1 Xiaomi candidate ที่ใช้ SIG ID `0x038F` และ Service UUID `0000fdaa-0000-1000-8000-00805f9b34fb`, RSSI `-65`, ไม่บันทึก MAC Address และยังไม่เชื่อมต่อ GATT โดยไม่ได้รับการยืนยันจากผู้ใช้)
- เพิ่ม `"0000fdaa"` ลงใน `XIAOMI_CANDIDATE_SERVICE_PREFIXES` (`installer/bluetooth.py`) และเพิ่ม assertion ใน `tests/test_installer_ble.py`
- จัดทำรายงานผลการทดสอบ [docs/TEST_REPORT.md](TEST_REPORT.md) และปรับตัวเลข/ข้อมูลในเอกสารหลัก (`README.md`, `CHANGELOG.md`, `docs/DEVELOPMENT_STATUS.md`, `docs/AI_HANDOFF.md`) ให้ตรงความจริง
- แก้ไข `bthprops.cpl` 64-bit `HANDLE` truncation ใน `installer/bluetooth.py` และเพิ่มการอ่าน GAP `device_name` (`0x2A00`) (commit `36048da`)
- บันทึกข้อมูลยืนยันจาก **Redmi Watch 5 Lite** จริงของเจ้าของโครงการใน [docs/DEVICE_PROFILE_TEMPLATE.md](DEVICE_PROFILE_TEMPLATE.md): Model Number `M2352W1`, Firmware `v5.2.154` (คง `firmware_version: null` ใน `device/device_profiles.json` ตามนโยบายไม่ hardcode)
- **Phase 4 (Part 2):** สร้าง `installer/protobuf_wire.py`, `installer/protocol.py`, `tests/test_installer_protocol.py` และ [docs/PHASE4_BLE_PROTOCOL_RESEARCH.md](PHASE4_BLE_PROTOCOL_RESEARCH.md) (pure-Python Protobuf wire codec, CRC32 research framing, `WatchFaceTransferState`, dry-run `build_transfer_plan` — ล็อก `protocol_verified=False`, `can_transfer=False`)
- **Phase 5 (Packaging):** เพิ่ม `packaging = ["pyinstaller>=6.6.0"]` ใน `pyproject.toml`, สร้าง `scripts/build_exe.py`, `build_windows.bat` และ `tests/test_packaging_config.py`; Build จริงได้ `dist/RedmiWatchFaceStudio/RedmiWatchFaceStudio.exe` (`5.06 MB` / `114.91 MB` bundle, ฝัง `templates/` และ `device/device_profiles.json` ครบ)
- **Compiler & UI Slot ID Update:** ตั้ง `DEFAULT_WATCHFACE_ID = "167210065"` + `RECOMMENDED_MAX_BIN_BYTES = 250 * 1024` ใน `compiler/encoder.py`, เพิ่ม `--watchface-id` CLI, ปรับ Compile dialog ใน `app/window.py` ให้เลือก/ยืนยัน Slot ID และเตือนขนาดไฟล์เกิน 250 KB, แล้ว Rebuild `RedmiWatchFaceStudio.exe`
- **SiFli SF52x eZip (`43 08 20 00`) Codec Complete:** ยืนยัน `Redmi Watch 5 Lite` = SiFli SF32LB523, ถอด `CleanFace.face` เป็น PNG จริงได้ 100% ด้วย `OpenSiFli` `ezip.exe` (Apache-2.0), สร้าง `compiler/ezip_codec.py`, เชื่อมเข้ากับ `compiler/encoder.py` (`--codec auto|ezip|rle`) + `compiler/compression.py`, เพิ่ม `templates/activity_track_410x502.rwfs` และผ่าน **44/44 pytest** (สร้าง `device_dumps/ActivityTrack_Minimal_eZip.bin` 29KB + `ActivityTrack_eZip.bin` 32KB รอทดสอบบนเครื่องจริง)
- **Watch Preview Mode (`F6`):** เพิ่ม `designer/preview_dialog.py` (`WatchPreviewDialog` กรอบนาฬิกา 410×502, สลับ Active/AOD, Live Clock 1s, สไลเดอร์เซนเซอร์, ส่งออก PNG) เชื่อมเมนู/Toolbar ใน `app/window.py`, เพิ่ม test ใน `tests/test_desktop_ui.py` (**45/45 PASS**) และ Rebuild `RedmiWatchFaceStudio.exe`
- **Multi-frame Bound Image Layers:** เพิ่ม `_select_image_asset_ref` ใน `renderer/engine.py` รองรับ `properties["frames"]` สลับภาพตาม `battery.percent` / `steps.progress` อัตโนมัติ, เพิ่ม test ใน `tests/test_renderer.py` (**46/46 PASS**) และ Rebuild `RedmiWatchFaceStudio.exe`
- **Bundled `ezip.exe` & Static Safe (`0x02`-only) Export:** ทดสอบบน **Redmi Watch 5 Lite (`M2352W1`, `v5.2.154`)** จริงแล้ว **อัปโหลดและแสดงผลหน้าปัดได้สำเร็จเป็นครั้งแรก!**
- **Live Data Mode (`0x07` + `0x03` Multi-frame Arrays):** อัปเกรด `compiler/container.py` (`placements` + `value_descriptors_raw`, `widget_count == count_0x02 + count_0x07`) และ `compiler/encoder.py` ให้สร้าง 11-frame digit arrays, 7-frame weekday arrays, multi-frame battery icon arrays และ live `0x07` descriptors ครบทุกเซนเซอร์ (HH/MM/SS, Day/Month/Weekday, Battery, Steps, Calories, Heart Rate), เปิดใช้ใน GUI `app/window.py`, ผ่าน **46/46 PASS** และ Rebuild `RedmiWatchFaceStudio.exe` (รอทดสอบการอัปเดตค่าจริงบนนาฬิกา)

## 2. ไฟล์ที่สร้าง/แก้ไข

- สร้างใหม่: `installer/pairing.py`, `docs/TEST_REPORT.md`
- แก้ไข: `.gitignore`, `installer/bluetooth.py`, `tests/test_installer_ble.py`, `README.md`, `CHANGELOG.md`, `docs/DEVELOPMENT_STATUS.md`, `docs/AI_HANDOFF.md`

## 3. ผลการทดสอบล่าสุด

| คำสั่ง | ผลลัพธ์ | รายละเอียด |
| :--- | :--- | :--- |
| `.\.venv\Scripts\python.exe -m ruff check .` | **PASS** | `All checks passed!` |
| `$env:QT_QPA_PLATFORM="offscreen"; .\.venv\Scripts\python.exe -m pytest` | **PASS** | `46 passed` (0 warnings) |
| `.\.venv\Scripts\python.exe scripts\build_exe.py` | **PASS** | `RedmiWatchFaceStudio.exe` (`5.06 MB` / `114.91 MB`) |

## 4. ข้อตกลงทางเทคนิคที่ต้องรักษา

1. **ห้ามตั้ง `flash_ready=True`** จนกว่าจะทดสอบเปิดและติดตั้ง `.bin` บน **Redmi Watch 5 Lite** จริง
2. **ห้าม Hardcode** firmware version, credentials, pairing/auth keys และ **ห้าม Commit** `device_dumps/`, `.env`, MAC Address หรือข้อมูลส่วนบุคคล
3. **รักษาชั้น Qt-free** ของ `compiler/`, `project/`, `device/`, `renderer/`, `components/` และ `designer/document.py`

## 5. งานถัดไปที่มีลำดับความสำคัญ

1. **ยืนยันอุปกรณ์จริง (Physical-device verification):**
   - **อัปเดต 2026-12-19 14:24:** พิสูจน์บน **Redmi Watch 5 Lite (`M2352W1`, `v5.2.154`)** ผ่าน Gadgetbridge: `CleanFace.bin` (`167210065`/`CleanFace`, 159KB) และ `CleanFace_SameId.bin` (`167210065`/`CleanFac1`, 159KB) **PASSED** (ยืนยันว่าเปลี่ยนชื่อได้อิสระเมื่อคง ID `167210065`); แต่ `CleanFaceTest.bin` (`167210066`), `RWFS_Probe1.bin` (`990000001`), และ `CleanFaceKms.bin` (724KB) **FAILED (ค้างระหว่างอัปโหลด)** — คง `flash_ready=False` จนกว่าจะทำ `43 08 20 00` codec ครบ
2. **Phase 3 / Phase 4 Hardware Testing:**
   - นำไฟล์ `.face` อ้างอิง (ถ้ามีใน `device_dumps/`) มาตรวจสตรีม `0x43 0x08` ต่อ และทดสอบไฟล์ `.bin` จาก Compiler บนเครื่องจริง
   - วิจัย Xiaomi Protobuf BLE ที่ปลอดภัยและได้รับอนุญาต
3. **Phase 5 — Packaging:**
   - แพ็ก Windows executable ด้วย `PyInstaller` เมื่อพร้อม release
