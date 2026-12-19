# สถานะการพัฒนาอย่างเป็นทางการ (DEVELOPMENT STATUS)

ปรับปรุงล่าสุด: 2026-12-19 16:33 (Asia/Bangkok, UTC+7)

- **Repository:** https://github.com/saridpol6-cpu/RedmiWatchface
- **Branch:** `main`
- **Base Commit ก่อนจบ Milestone นี้:** `6fede6ecfa538e1dc362dc94b2a94758fc39aa79` (Phase 3 Software/Codec Complete)
- **Phase ปัจจุบัน:** **PHASE 3 — Native Compiler (Software/Codec Complete: `5A A5 34 12` + RLE v1/v2 + Palette/BGRA ผ่าน Round-trip 35/35 tests)** และกำลังวิจัย Phase 4 Bluetooth Installer (Dual-Mode BLE/Classic) — รอทดสอบบน Redmi Watch 5 Lite จริง

---

## 1. งานที่เสร็จแล้ว (Completed)

### Phase 1 & Phase 2
1. โครงสร้างโครงการ, Device Profile, `.rwfs` Schema v1.0.0, Read-only Binary Parser, Installer Research Mode Guardrails
2. Desktop Editor MVP (`PySide6-Essentials` Dark UI, 410×502 Canvas, 11 Components, Pillow Preview Engine, Undo/Redo, Align/Distribute, Autosave, Diagnostics)

### Phase 3 — Binary Reverse Engineering & Container Compiler
3. วิเคราะห์ไฟล์อ้างอิงจริงของ Redmi Watch 5 Lite (`device_dumps/CleanFace.face` และ `device_dumps/CleanFaceKms.face` — ไม่ Commit ขึ้น GitHub) ยืนยันโครงสร้าง `5A A5 34 12` Container, Screen Header, Widget Table `0x0100`, พิกัด `(x, y)` และ Preview Block (`244×298`)
4. อัปเกรด `compiler/parser.py` และ `compiler/verifier.py` ให้ Parse และตรวจโครงสร้าง `5A A5 34 12` ได้จริง (`structural_valid=True` บนไฟล์อ้างอิงทั้งสองไฟล์)
5. พัฒนา `compiler/container.py`, `compiler/compression.py` และ `compiler/encoder.py` (แปลง `.rwfs` เป็น `5A A5 34 12` พร้อม Round-trip Verification อัตโนมัติ, `flash_ready=False`, `experimental=True`)
6. เชื่อมเมนู **Compile → ส่งออก Container 5A A5 34 12 (.bin/.face) [Experimental]…** ใน `app/window.py`
7. เพิ่มชุดทดสอบ `tests/test_compiler_phase3.py` รวมเป็น **26 tests** ผ่านทั้งหมด

### Phase 4 — Bluetooth Installer Research
8. พัฒนา `installer/bluetooth.py` (Read-only BLE Scanner + Xiaomi/Redmi Classifier), `installer/pairing.py` (`get_pairing_readiness`), `installer/transfer.py` (`ensure_transfer_allowed` Guardrail) พร้อมเมนู **Install → ค้นหาอุปกรณ์ BLE (Research Mode — Read-only)…** ใน Desktop Editor
9. เพิ่มชุดทดสอบ `tests/test_installer_ble.py` รวมเป็น **30 tests** ผ่านทั้งหมด

### Fresh-Clone Integrity & Verification (2026-12-19)
10. แก้ไข `.gitignore` (`!installer/pairing.py`) และคืนไฟล์ `installer/pairing.py` เข้าสู่ Repository เพื่อไม่ให้ Fresh Clone / CI ล้มเหลวด้วย `ModuleNotFoundError`
11. เพิ่ม `"0000fdaa"` ใน `XIAOMI_CANDIDATE_SERVICE_PREFIXES` (`installer/bluetooth.py`) พร้อมอัปเดต `tests/test_installer_ble.py`
12. จัดทำรายงานผลการทดสอบ [docs/TEST_REPORT.md](TEST_REPORT.md) และยืนยัน BLE adapter บนเครื่องพัฒนา (`mode: ble`) แบบ Read-only
13. แก้ไข `bthprops.cpl` 64-bit `HANDLE` ใน `installer/bluetooth.py`, เพิ่ม GAP `device_name` (`0x2A00`), และบันทึกข้อมูลเครื่องจริง `M2352W1` / `v5.2.154` ใน [docs/DEVICE_PROFILE_TEMPLATE.md](DEVICE_PROFILE_TEMPLATE.md) (คง `firmware_version: null` ในโค้ด)
14. **Phase 4 (Part 2):** สร้าง `installer/protobuf_wire.py`, `installer/protocol.py`, [docs/PHASE4_BLE_PROTOCOL_RESEARCH.md](PHASE4_BLE_PROTOCOL_RESEARCH.md) และ `tests/test_installer_protocol.py` (รวมเป็น **40 tests**) โดยยังคงล็อก `protocol_verified=False`, `pairing_supported=False`, `can_transfer=False`
15. **Phase 5 (Packaging & Reports):** เพิ่ม `packaging = ["pyinstaller>=6.6.0"]` ใน `pyproject.toml`, สร้าง `scripts/build_exe.py` และ `build_windows.bat`, ทดสอบ Build `RedmiWatchFaceStudio.exe` สำเร็จ (`5.06 MB` exe / `114.91 MB` bundle), เพิ่ม `tests/test_packaging_config.py` (รวมเป็น **42 tests**)
16. **Compiler & UI Slot ID Update (2026-12-19):** ตั้งค่า `DEFAULT_WATCHFACE_ID = "167210065"` และ `RECOMMENDED_MAX_BIN_BYTES = 250 * 1024` ใน `compiler/encoder.py`, ปรับ dialog Compile ใน `app/window.py` และ Rebuild `RedmiWatchFaceStudio.exe`
17. **SiFli SF52x eZip (`43 08 20 00`) Codec Complete (2026-12-19):** ยืนยัน `M2352W1` = ชิป SiFli SF32LB523, ถอดรหัส `CleanFace.face` เป็น PNG จริงได้ 100%, สร้าง `compiler/ezip_codec.py`, เพิ่มเทมเพลต `templates/activity_track_410x502.rwfs`, และผ่านชุดทดสอบ **44/44 tests** (`flash_ready=False` รอทดสอบเปิด `ActivityTrack_Minimal_eZip.bin` / `ActivityTrack_eZip.bin` บนเครื่องจริง)
18. **Watch Preview Mode (F6) (2026-12-19):** สร้าง `designer/preview_dialog.py` (`WatchPreviewDialog` พร้อมกรอบนาฬิกา, Active/AOD, Live Clock 1s, สไลเดอร์จำลองเซนเซอร์ และปุ่มส่งออก PNG), เชื่อมใน `app/window.py`, เพิ่ม `test_watch_preview_dialog_renders_active_and_aod` (**45/45 tests PASS**) และ Rebuild `RedmiWatchFaceStudio.exe`
19. **Multi-frame Bound Image Layers (2026-12-19):** เพิ่ม `_select_image_asset_ref` ใน `renderer/engine.py` ให้สลับเฟรมภาพตาม `battery.percent` / `steps.progress` อัตโนมัติ (เช่น ไอคอนแบต 22 เฟรมเปลี่ยนสีตามระดับแบต), เพิ่ม test ใน `tests/test_renderer.py` (**46/46 tests PASS**) และ Rebuild `RedmiWatchFaceStudio.exe`
20. **Bundled `ezip.exe` + Static Safe (`0x02`-only) GUI Export (2026-12-19):** แก้ไข `compiler/ezip_codec.py`, `scripts/build_exe.py`, `compiler/encoder.py` (`include_bindings=False` / `--static-only`) และ `app/window.py` — **ทดสอบบน `M2352W1` (`v5.2.154`) จริงแล้วอัปโหลดและแสดงผลสำเร็จเป็นครั้งแรก!**
21. **Live Data Mode (`0x07` + `0x03` Multi-frame Arrays) (2026-12-19):** อัปเกรด `compiler/container.py` (`placements` + `value_descriptors_raw` ให้ `widget_count == count_0x02 + count_0x07`) และ `compiler/encoder.py` ให้สร้างอาร์เรย์ `0x03` (11-frame digits, 7-frame weekday, multi-frame battery) + `0x07` live descriptors ครบทุกเซนเซอร์, เปิดใช้ใน GUI `app/window.py`, ผ่าน **46/46 tests** และ Rebuild `RedmiWatchFaceStudio.exe` (รอทดสอบการอัปเดตค่าจริงบนนาฬิกา)

---

## 2. คำสั่งทดสอบและผลการทดสอบล่าสุด

- `.\.venv\Scripts\python.exe -m ruff check .` -> **PASS** (`All checks passed!`)
- `$env:QT_QPA_PLATFORM="offscreen"; .\.venv\Scripts\python.exe -m pytest` -> **PASS** (`46 passed`, 0 warnings)
- `.\.venv\Scripts\python.exe scripts\build_exe.py` -> **PASS** (`dist/RedmiWatchFaceStudio/RedmiWatchFaceStudio.exe`, `5.06 MB` / `114.91 MB` bundle)

---

## 3. ปัญหาและข้อจำกัดที่ยังค้าง (Blockers & Open Items)

1. **Hardware Test Findings (`M2352W1` / `v5.2.154` — 2026-12-19):** `CleanFace.bin` (`167210065`/`CleanFace`, 159KB) และ `CleanFace_SameId.bin` (`167210065`/`CleanFac1`, 159KB) **PASSED** (เปลี่ยนชื่อได้อิสระเมื่อคง ID `167210065`); `CleanFaceTest.bin` (`167210066`), `RWFS_Probe1.bin` (`990000001`), และ `CleanFaceKms.bin` (724KB) **FAILED (ค้างระหว่างอัปโหลด)**; `Bento Health 410x502.bin` รุ่นเก่า **FAILED (รีบูท)** — คง `flash_ready=False`
2. **Pixel Bitstream Codec (`0x43 0x08 0x20 0x00`):** สตรีมบีบอัดที่ขึ้นต้นด้วย `bd f7 00 8c` (102-byte fixed prefix + MSB-first variable-bit codes) ยังถอดรหัสไม่ครบ 100% จึงยังตั้ง `flash_ready=False`
2. **รอข้อมูลตัวเรือนจริง & การทดสอบบน Redmi Watch 5 Lite:** กรอก Model Number / Firmware Version ใน `docs/DEVICE_PROFILE_TEMPLATE.md`
3. **Bluetooth Transfer Protocol (Phase 4):** ล็อกอยู่ใน Research Mode
4. **ใบอนุญาต (`LICENSE`):** รอเจ้าของโครงการเลือกใบอนุญาต

---

## 4. ขั้นตอนถัดไป (Next Actions)

1. **ปิด Phase 3 Pixel Codec:** ถอดรหัสสตรีม `bd f7 00 8c` ใน `0x43 0x08` ให้ได้ Byte-for-byte กับ `CleanFace.face` และทดสอบเปิด/แสดงผลบน Redmi Watch 5 Lite จริง
2. **Phase 4 — Bluetooth Installer Research:** ศึกษา Xiaomi Protobuf BLE ที่ปลอดภัยและได้รับอนุญาต
3. **Phase 5 — Integration & Release:** จัดทำ `docs/USER_GUIDE.md`, `docs/TEST_REPORT.md` และ Windows executable build ด้วย PyInstaller
