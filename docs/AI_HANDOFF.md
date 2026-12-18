# บันทึกส่งต่องานระหว่างโมเดล AI (AI HANDOFF)

- **วันที่และเวลาจริง:** 2026-12-18 14:28 (Asia/Bangkok, UTC+7)
- **โมเดลที่ใช้ใน Session นี้:** Gemini 4 Hydrogen (Medium) (ต่อยอดจาก Phase 2 ของ Gemini 4 Carbon)
- **Repository:** https://github.com/saridpol6-cpu/RedmiWatchface
- **Branch:** `main`
- **Base Commit ก่อนจบ Session นี้:** `b161a2ec04fb48945890d4db930bda538b4bad8d`
- **Phase / Milestone ปัจจุบัน:** **Phase 3 — Native Compiler (Container Verified / Pixel Bitstream Experimental)**

---

## 1. งานที่ทำเสร็จใน Session นี้

- ดาวน์โหลดไฟล์ตัวอย่างสาธารณะของ Redmi Watch 5 Lite (`DarioIriberri/CleanFace` v1.0.0: `CleanFace.face` และ `CleanFaceKms.face`) ลงใน `device_dumps/` (ไม่ถูก commit)
- ถอดโครงสร้าง Container `5A A5 34 12` (172-byte File Header, Watchface ID/Name, 84-byte Screen Header, Widget Table `0x0100`, พิกัด `(x, y)` และ 12-byte Preview Header `0x00000C28` ขนาด `244×298`) และอัปเดต `docs/BINARY_FORMAT_SPEC.md` + `docs/BINARY_RESEARCH_CHECKLIST.md`
- สร้าง `compiler/container.py`, `compiler/compression.py`, `compiler/encoder.py` และอัปเกรด `compiler/parser.py` + `compiler/verifier.py` ให้ Parse และ Verify ไฟล์ `5A A5 34 12` จริงได้
- เชื่อมเมนู Compile Experimental Container เข้ากับ `app/window.py`
- เพิ่มระบบ **Bluetooth Classic Fallback** (`scan_classic_bluetooth_devices` ผ่าน `bthprops.cpl` และ `scan_any_bluetooth_devices_sync`) ใน `installer/bluetooth.py` + `app/window.py` เพื่อให้ตัวรับ Bluetooth รุ่นเก่า (`Generic Bluetooth Radio` / ไม่มี `BLE Central Role`) สแกนอุปกรณ์ที่จับคู่/ใกล้เคียงได้โดยไม่ crash พร้อมแจ้งข้อจำกัดเรื่อง BLE GATT อย่างชัดเจน
- เพิ่ม `tests/test_compiler_phase3.py` และรัน `ruff check .` + `pytest` ผ่าน 27/27 tests (0 warnings)

## 2. ไฟล์ที่สร้าง/แก้ไข

- แก้ไข: `compiler/__init__.py`, `compiler/parser.py`, `compiler/verifier.py`, `app/window.py`, `README.md`, `CHANGELOG.md`, `PROJECT_PLAN.md`, `docs/BINARY_FORMAT_SPEC.md`, `docs/BINARY_RESEARCH_CHECKLIST.md`, `docs/DEVELOPMENT_STATUS.md`, `docs/AI_HANDOFF.md`
- สร้างใหม่: `compiler/container.py`, `compiler/compression.py`, `compiler/encoder.py`, `tests/test_compiler_phase3.py`
- ไฟล์ Local (ไม่ Commit): `device_dumps/CleanFace.face`, `device_dumps/CleanFaceKms.face`, `Starter Digital 410x502.rwfs`, `Starter Digital 410x502_active_410x502.png`

## 3. ผลการทดสอบล่าสุด

| คำสั่ง | ผลลัพธ์ | รายละเอียด |
| :--- | :--- | :--- |
| `.venv\Scripts\python.exe -m ruff check .` | **PASS** | `All checks passed!` |
| `$env:QT_QPA_PLATFORM="offscreen"; .venv\Scripts\python.exe -m pytest` | **PASS** | `33 passed in 2.25s` (0 warnings) |

## 4. ข้อตกลงทางเทคนิคที่ต้องรักษา

1. **ห้ามตั้ง `flash_ready=True`** จนกว่าจะถอดรหัสและยืนยันสตรีม `0x43 0x08` (`bd f7 00 8c ...`) และทดสอบบนนาฬิกาจริง
2. **ห้าม Commit ไฟล์ใน `device_dumps/`** หรือไฟล์โปรเจกต์/ภาพส่วนตัวของผู้ใช้ขึ้น GitHub
3. **รักษาชั้น Qt-free** ของ `compiler/`, `project/`, `device/`, `renderer/`, `components/` และ `designer/document.py`

## 5. งานถัดไปที่มีลำดับความสำคัญ

1. **ถอดรหัสสตรีมพิกเซล `0x43 0x08` (`bd f7 00 8c ...` ใน `CleanFace.face` — แนะนำ Carbon):**
   - สังเกตจาก `frame 0` (`36×73` blank, 164 bytes) ว่ามี 102-byte prefix (`bd f7 ... fd 35`) ตามด้วยรหัส MSB-first (`011111101111010` 15-bit ซ้ำ 11 ครั้ง) — ต้องถอดรหัสให้ได้พิกเซลต้นฉบับเพื่อทำ Byte-for-byte decoder/encoder
2. **ทดสอบบน Redmi Watch 5 Lite จริง** และอัปเดต `docs/DEVICE_PROFILE_TEMPLATE.md`
