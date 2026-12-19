# แผนการพัฒนาโครงการ (PROJECT PLAN) — REDMI WATCH FACE STUDIO

ปรับปรุงล่าสุด: 2026-12-19 11:25 (Asia/Bangkok, UTC+7)

## ภาพรวมโครงการ

**REDMI WATCH FACE STUDIO** เป็นโปรแกรม Windows Desktop แบบอิสระสำหรับออกแบบ แก้ไข จำลอง ตรวจสอบ สร้างไฟล์ Native Watch Face (`.bin`) และวิจัยการติดตั้งหน้าปัดลง **Xiaomi Redmi Watch 5 Lite** โดยไม่พึ่งพา Mi Create หรือ EasyFace เป็น dependency หลัก

- **Repository หลัก:** https://github.com/saridpol6-cpu/RedmiWatchface
- **อุปกรณ์เป้าหมาย:** Xiaomi Redmi Watch 5 Lite (ความละเอียดคาดหมาย 410 × 502 พิกเซล, Device Type จากชุมชน `3652` — ต้องยืนยันกับอุปกรณ์จริง)

---

## แผนการพัฒนา 5 ระยะ (Milestones)

### PHASE 1 — Device & Binary Research (Foundation เสร็จแล้ว / รอข้อมูลจากเครื่องจริง)
**เป้าหมาย:** วางรากฐานสถาปัตยกรรม, จัดทำ Device Profile, วิจัยโครงสร้างไฟล์ `.bin`, สร้าง Binary Parser Prototype และชุดทดสอบอัตโนมัติ

- [x] ตั้งค่าโครงสร้าง Repository, `.gitignore`, `.env.example`, `pyproject.toml`, CI workflow
- [x] จัดทำเอกสารหลักภาษาไทยครบชุด
- [x] สร้างโมดูล `device/` (Device Profile ของ Redmi Watch 5 Lite พร้อมสถานะการยืนยัน)
- [x] สร้างโมดูล `project/` (`.rwfs` Project Schema v1.0.0, Loader, Saver, Validator)
- [x] สร้างโมดูล `compiler/parser.py` และ `compiler/verifier.py` (Binary Parser Prototype สำหรับวิจัยโครงสร้าง header, Adler-32/CRC32, resource table และการตรวจจับ magic bytes)
- [x] สร้าง Automated Test Harness ด้วย `pytest` และ Synthetic Binary Fixtures
- [ ] เก็บข้อมูล Firmware จริง และตรวจสอบความละเอียด/Device Type จาก Redmi Watch 5 Lite จริง (ต้องใช้เครื่องจริงของผู้ใช้)
- [x] วิเคราะห์ไฟล์อ้างอิง `.bin` / `.face` จริงของ Redmi Watch 5 Lite (`CleanFace.face`, `CleanFaceKms.face` ใน `device_dumps/`) ยืนยันโครงสร้าง `5A A5 34 12` Container, Screen Header, Widget Table และ Preview Block (`244×298`)

### PHASE 2 — Desktop Editor MVP (เสร็จสมบูรณ์ — MVP Verified)
**เป้าหมาย:** สร้างโปรแกรม Windows Desktop ด้วย PySide6 ที่เปิดใช้งาน สร้าง แก้ไข จำลอง และบันทึกโปรเจกต์ `.rwfs` ได้จริง

- [x] โครงสร้างหลักของแอป (`app/main.py`, `app/window.py`, `app/settings.py`, `app/theme/dark.py` — Professional Dark UI)
- [x] Visual Canvas 410 × 502 (`designer/canvas.py`) พร้อม Grid, Snap, Safe Area, Zoom, Drag & Drop, Select/Move/Resize
- [x] เครื่องมือจัดแนวและกระจายวัตถุ (`designer/tools.py` — Align Left/Center/Right/Top/Middle/Bottom/Canvas Center และ Distribute H/V)
- [x] Layer Manager (`designer/layers.py`) และ Property Inspector (`designer/properties.py`)
- [x] Watch Face Components ครบ 11 ประเภท (`components/registry.py` — Digital Clock, Analog Clock, Date, Battery, Steps, Calories, Heart Rate, Progress, Text, Shape, Image)
- [x] การนำเข้า PNG และ TTF/OTF Font แบบฝัง Data URI ลงใน `.rwfs` เพื่อให้ย้ายเครื่องได้สมบูรณ์
- [x] AOD Designer (โหมดแก้ไขแยกอิสระจากหน้าปัดหลัก, Black OLED check และตรวจ AOD lit-pixel ratio `<= 15%`)
- [x] Preview Engine (`renderer/engine.py`, `renderer/preview.py` — เรนเดอร์ 410 × 502 จริงสำหรับ Active Mode และ AOD Mode พร้อมตัวจำลองเวลา/แบตเตอรี่/ก้าว/แคลอรี่/ชีพจร และส่งออก PNG)
- [x] Undo/Redo (`designer/document.py`), Autosave (`designer/autosave.py`) และชุดทดสอบอัตโนมัติรวม 22 tests ผ่านทั้งหมด

### PHASE 3 — Native Compiler (Software/Codec เสร็จสมบูรณ์ — รอทดสอบบนอุปกรณ์จริง)
**เป้าหมาย:** พัฒนา Native Watch Face Compiler ของโครงการเองที่สร้าง `.bin` ได้โดยไม่พึ่งเครื่องมือภายนอก

- [x] Container Parser & Builder (`compiler/container.py` — `5A A5 34 12` Layout + ตาราง `0x07`)
- [x] Image Encoding & RLE v1/v2 Compression Engine (`compiler/compression.py` — Palette `0x10` + RLE v2, BGRA `0x00` + RLE v1, RGB565/RGB565A8 decode ตามสเปกเปิด MIT)
- [x] Binary Validator & Pixel-Exact Round-trip Verification (`compile -> parse -> decode_image_block -> verify` ใน `tests/test_compiler_phase3.py`)
- [x] เชื่อมเมนู **Compile → ส่งออก Container 5A A5 34 12 (.bin/.face) [Experimental]** เข้ากับ Desktop Editor
- [ ] ทดสอบแฟลชและแสดงผลบน Redmi Watch 5 Lite จริง (ต้องใช้เครื่องจริงของเจ้าของโครงการ)

### PHASE 4 — Bluetooth Installer (กำลังดำเนินการ — Research Scanner & Guardrails เสร็จแล้ว)
**เป้าหมาย:** วิจัยและพัฒนาช่องทางติดตั้งอิสระผ่าน BLE (Xiaomi Protobuf) เฉพาะวิธีที่ได้รับอนุญาตและพิสูจน์แล้ว

- [x] BLE Read-only Scanner & Xiaomi/Redmi Device Classification (`installer/bluetooth.py` + เมนูใน Desktop Editor)
- [x] Pairing Readiness & Transfer Safety Guardrails (`installer/pairing.py`, `installer/transfer.py`)
- [ ] วิจัย Pairing / Authentication และ Transfer Protocol อย่างปลอดภัย (ไม่ข้ามระบบยืนยันตัวตน)
- [ ] ทดลอง Transfer และ Verify บนอุปกรณ์จริง (หากโปรโตคอลรองรับ)

### PHASE 5 — Integration & Release (รอดำเนินการ)
**เป้าหมาย:** ทดสอบครบวงจรบนอุปกรณ์จริง ปรับแต่งประสิทธิภาพ และสร้าง Windows Executable

- [ ] Integration Testing (Software/CI ผ่านแล้ว 42/42) และ Physical-device Testing (รอยืนยันบนเครื่องจริง)
- [x] Build Windows Executable ด้วย PyInstaller (`scripts/build_exe.py`, `build_windows.bat` -> `dist/RedmiWatchFaceStudio/RedmiWatchFaceStudio.exe`)
- [x] จัดทำ `docs/USER_GUIDE.md` และ `docs/TEST_REPORT.md` ภาษาไทย
- [ ] ตรวจสอบใบอนุญาต (`LICENSE`) ร่วมกับเจ้าของโครงการก่อนออก Release
