# รายงานผลการทดสอบ (TEST REPORT) — REDMI WATCH FACE STUDIO

ปรับปรุงล่าสุด: 2026-12-19 14:24 (Asia/Bangkok, UTC+7)

- **Repository:** https://github.com/saridpol6-cpu/RedmiWatchface
- **Branch:** `main`
- **Base Commit ที่ Clone มา:** `6fede6ecfa538e1dc362dc94b2a94758fc39aa79`
- **สภาพแวดล้อมการทดสอบ:** Windows (64-bit), Python `3.11.9`, `PySide6-Essentials 6.12.1`, `Pillow 13.0.0`, `pydantic 2.14.4`, `construct 2.10.70`, `bleak 3.1.0`, `pyinstaller 6.22.3`, `pytest 9.2.0`, `ruff 0.17.8`

---

## 1. สรุปผลการตรวจสอบอัตโนมัติ (Automated Gates)

| Gate | คำสั่ง | สถานะ | ผลลัพธ์ |
| :--- | :--- | :---: | :--- |
| Lint (Ruff) | `.\.venv\Scripts\python.exe -m ruff check .` | **PASSED** | `All checks passed!` |
| Unit + Offscreen Qt UI | `$env:QT_QPA_PLATFORM="offscreen"; .\.venv\Scripts\python.exe -m pytest` | **PASSED** | `42 passed in 1.66s` (0 warnings) |
| Windows Executable Build (PyInstaller) | `.\.venv\Scripts\python.exe scripts\build_exe.py` | **PASSED** | `RedmiWatchFaceStudio.exe` (`5.06 MB`), โฟลเดอร์รวม `114.91 MB`, ฝัง `templates/` และ `device/device_profiles.json` ครบ |

---

## 2. รายละเอียดชุดทดสอบ (35/35 PASSED)

| ไฟล์ทดสอบ | ขอบเขต | จำนวน | สถานะ |
| :--- | :--- | :---: | :---: |
| `tests/test_binary_parser.py` | Research container round-trip, Adler-32 corruption, resolution/size checks, magic bytes `5A A5 34 12`, short/unknown binaries | 5 | **PASSED** |
| `tests/test_compiler_phase3.py` | RLE v2 Palette `0x10`, RLE v1 BGRA `0x00`, raw RLE streams, `5A A5 34 12` container round-trip, starter template compile, truncated preview verification | 6 | **PASSED** |
| `tests/test_desktop_ui.py` | `MainWindow` lifecycle, edit, undo, save (Offscreen Qt) | 1 | **PASSED** |
| `tests/test_device_profile.py` | Redmi Watch 5 Lite baseline profile, loader, research-mode lock | 3 | **PASSED** |
| `tests/test_editor_document.py` | Undo/Redo, persistence, z-order/asset guard, align/distribute, non-destructive autosave, AOD bright-canvas diagnostics | 5 | **PASSED** |
| `tests/test_installer_ble.py` | Xiaomi BLE classifier (`0x038F`, `0000FEE0`, `0000FDAA`, name match), pairing/transfer guardrails, GATT decoding, worker thread execution, Classic fallback | 5 | **PASSED** |
| `tests/test_project_schema.py` | Starter/Analog/Bento templates, `.rwfs` save/load round-trip, validator errors/warnings | 5 | **PASSED** |
| `tests/test_renderer.py` | Datetime tokens, color parsing, 11 component types @ 410×502, Data URI round-trip, simulated sensor text | 5 | **PASSED** |

---

## 3. การตรวจสอบ BLE แบบ Read-only บนเครื่องพัฒนา

- คำสั่ง: `scan_any_bluetooth_devices_sync(timeout_sec=4.0)` (ไม่บันทึก MAC Address หรือข้อมูลส่วนบุคคล)
- ผลลัพธ์: **PASSED (Adapter Capability Only)** — พบ BLE Central Adapter ใช้งานได้ (`mode: ble`), สแกนพบอุปกรณ์ 6 รายการ โดยมี 1 รายการที่เข้าเกณฑ์ Xiaomi (`match_reason: Xiaomi SIG ID (0x038F)`, Service UUID `0000fdaa-0000-1000-8000-00805f9b34fb`, RSSI `-65`, ชื่อ `(Unknown)`)
- **ข้อควรระวัง:** ยังไม่ได้เชื่อมต่อ GATT กับอุปกรณ์ดังกล่าวจนกว่าเจ้าของเครื่องจะยืนยันว่าเป็น **Redmi Watch 5 Lite** จริง

---

## 4. รายการที่ยังไม่รัน / รอฮาร์ดแวร์จริง (`NOT RUN`)

| รายการ | สถานะ | เหตุผล |
| :--- | :---: | :--- |
| อ่าน Model/Firmware จริงผ่าน BLE GATT และกรอก `docs/DEVICE_PROFILE_TEMPLATE.md` | **NOT RUN** | ต้องยืนยันตัวเรือน Redmi Watch 5 Lite ของเจ้าของโครงการก่อนเชื่อมต่อ |
| ทดสอบแสดงผล/ติดตั้งไฟล์ `.bin` จาก Phase 3 Compiler บนฮาร์ดแวร์จริง | **PARTIAL / FAILED** | บน **Redmi Watch 5 Lite (`M2352W1`, `v5.2.154`)** ผ่าน Gadgetbridge: `CleanFace.bin` (`167210065`/`CleanFace`, 159KB) **PASSED**, `CleanFace_SameId.bin` (`167210065`/`CleanFac1`, 159KB) **PASSED** (เปลี่ยนชื่อได้อิสระเมื่อคง ID เดิม); `CleanFaceTest.bin` (`167210066`/`CleanFac1`, 159KB) **FAILED (ค้าง)**, `CleanFaceKms.bin` (`167210065`/`CleanFaceKms`, 724KB) **FAILED (ค้าง)**, `Bento Health 410x502.bin` (Compiler เก่า) **FAILED (รีบูท)** — คง `flash_ready=False` จนกว่าจะถอดรหัสและทดสอบ `43 08 20 00` |
| ถอดรหัสสตรีมพิกเซล `0x43 0x08` (`bd f7 00 8c ...`) แบบ Byte-for-byte กับไฟล์ตัวอย่างในเครื่อง | **NOT RUN** | โฟลเดอร์ `device_dumps/` ไม่ถูก Commit ขึ้น GitHub จึงไม่มีไฟล์อ้างอิงบนเครื่องนี้ |
| Xiaomi Protobuf BLE Pairing / Transfer Protocol | **NOT RUN** | ล็อกอยู่ใน Research Mode เพื่อความปลอดภัย |
| Windows Executable Packaging (`PyInstaller`) | **PASSED** | Build สำเร็จด้วย `scripts/build_exe.py` (`114.91 MB` onedir bundle) |

---

## 5. ข้อบกพร่องที่พบและแก้ไขแล้วในรอบนี้

1. **`installer/pairing.py` หายไปจาก GitHub (`ModuleNotFoundError` เมื่อ Fresh Clone):**
   - สาเหตุ: กฎ `*pairing*` ใน `.gitignore` ทำให้ Git ไม่ติดตามไฟล์ `installer/pairing.py` ทั้งที่ `installer/__init__.py`, `app/window.py` และ `tests/test_installer_ble.py` import ใช้งาน
   - แก้ไข: เพิ่ม `!installer/pairing.py` ใน `.gitignore` และสร้างโมดูล `installer/pairing.py` (`PairingReadiness`, `get_pairing_readiness`) คืนสู่ Repository พร้อมล็อก `pairing_supported=False`
2. **Service UUID Prefix `0000fdaa`:**
   - เพิ่ม `"0000fdaa"` ใน `XIAOMI_CANDIDATE_SERVICE_PREFIXES` (`installer/bluetooth.py`) ตามที่ตรวจพบจริงคู่กับ Xiaomi SIG ID `0x038F` พร้อมเพิ่ม assertion ใน `tests/test_installer_ble.py`
