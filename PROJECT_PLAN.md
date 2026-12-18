# แผนการพัฒนาโครงการ (PROJECT PLAN) — REDMI WATCH FACE STUDIO

ปรับปรุงล่าสุด: 2026-12-18 08:05 (Asia/Bangkok, UTC+7)

## ภาพรวมโครงการ

**REDMI WATCH FACE STUDIO** เป็นโปรแกรม Windows Desktop แบบอิสระสำหรับออกแบบ แก้ไข จำลอง ตรวจสอบ สร้างไฟล์ Native Watch Face (`.bin`) และวิจัยการติดตั้งหน้าปัดลง **Xiaomi Redmi Watch 5 Lite** โดยไม่พึ่งพา Mi Create หรือ EasyFace เป็น dependency หลัก

- **Repository หลัก:** https://github.com/saridpol6-cpu/RedmiWatchface
- **อุปกรณ์เป้าหมาย:** Xiaomi Redmi Watch 5 Lite (ความละเอียดคาดหมาย 410 × 502 พิกเซล, Device Type จากชุมชน `3652` — ต้องยืนยันกับอุปกรณ์จริง)

---

## แผนการพัฒนา 5 ระยะ (Milestones)

### PHASE 1 — Device & Binary Research (กำลังดำเนินการ)
**เป้าหมาย:** วางรากฐานสถาปัตยกรรม, จัดทำ Device Profile, วิจัยโครงสร้างไฟล์ `.bin`, สร้าง Binary Parser Prototype และชุดทดสอบอัตโนมัติ

- [x] ตั้งค่าโครงสร้าง Repository, `.gitignore`, `.env.example`, `pyproject.toml`, CI workflow
- [x] จัดทำเอกสารหลักภาษาไทย (`PROJECT_PLAN.md`, `TECHNICAL_ARCHITECTURE.md`, `DEVICE_PROFILE_TEMPLATE.md`, `BINARY_RESEARCH_CHECKLIST.md`, `BINARY_FORMAT_SPEC.md`, `DEVELOPMENT_SETUP.md`, `DEVELOPMENT_STATUS.md`, `AI_HANDOFF.md`)
- [x] สร้างโมดูล `device/` (Device Profile ของ Redmi Watch 5 Lite พร้อมสถานะการยืนยัน)
- [x] สร้างโมดูล `project/` (`.rwfs` Project Schema v1, Loader, Saver, Validator)
- [x] สร้างโมดูล `compiler/parser.py` และ `compiler/verifier.py` (Binary Parser Prototype สำหรับวิจัยโครงสร้าง header, Adler-32/CRC32, resource table และการตรวจจับ magic bytes)
- [x] สร้าง Automated Test Harness ด้วย `pytest` และ Synthetic Binary Fixtures
- [ ] เก็บข้อมูล Firmware จริง และตรวจสอบความละเอียด/Device Type จาก Redmi Watch 5 Lite จริง (ต้องใช้เครื่องจริงของผู้ใช้)
- [ ] วิเคราะห์ไฟล์อ้างอิง `.bin` ที่มีสิทธิ์ใช้งานจริง เพื่อยืนยัน Byte Offset, Resource Table และ Compression ของ Redmi Watch 5 Lite

### PHASE 2 — Desktop Editor MVP (รอดำเนินการ)
**เป้าหมาย:** สร้างโปรแกรม Windows Desktop ด้วย PySide6 ที่เปิดใช้งาน สร้าง แก้ไข จำลอง และบันทึกโปรเจกต์ `.rwfs` ได้จริง

- [ ] โครงสร้างหลักของแอป (`app/main.py`, `app/window.py`, Professional Dark UI)
- [ ] Visual Canvas 410 × 502 พร้อม Grid, Zoom, Drag & Drop, Select/Move/Resize
- [ ] Layer Manager และ Property Inspector
- [ ] Watch Face Components พื้นฐาน (Digital Clock, Analog Clock, Date, Battery, Steps, Image, Text, Shapes)
- [ ] AOD Designer (Black OLED background, safe-area & burn-in check)
- [ ] Preview Engine (Active mode และ AOD mode พร้อมตัวจำลองเวลา/แบตเตอรี่/ก้าว)
- [ ] Undo/Redo และ Autosave

### PHASE 3 — Native Compiler (รอดำเนินการ — ขึ้นกับผลการยืนยัน Phase 1)
**เป้าหมาย:** พัฒนา Native Watch Face Compiler ของโครงการเองที่สร้าง `.bin` ได้โดยไม่พึ่งเครื่องมือภายนอก

- [ ] Container Builder ตามสเปกที่ยืนยันแล้วจากอุปกรณ์จริง
- [ ] Image Encoder และ Font Atlas Encoder
- [ ] Compression Engine
- [ ] Resource Pointer Management และ Metadata Generator
- [ ] Binary Validator, Flash-size Check และ Round-trip Verification (`compile -> parse -> verify`)

### PHASE 4 — Bluetooth Installer (รอดำเนินการ — Research Mode)
**เป้าหมาย:** วิจัยและพัฒนาช่องทางติดตั้งอิสระผ่าน BLE (Xiaomi Protobuf) เฉพาะวิธีที่ได้รับอนุญาตและพิสูจน์แล้ว

- [ ] BLE Scanner และ Device Identification ด้วย `bleak`
- [ ] วิจัย Pairing / Authentication และ Transfer Protocol อย่างปลอดภัย (ไม่ข้ามระบบยืนยันตัวตน)
- [ ] ทดลอง Transfer และ Verify บนอุปกรณ์จริง (หากโปรโตคอลรองรับ)

### PHASE 5 — Integration & Release (รอดำเนินการ)
**เป้าหมาย:** ทดสอบครบวงจรบนอุปกรณ์จริง ปรับแต่งประสิทธิภาพ และสร้าง Windows Executable

- [ ] Integration Testing และ Physical-device Testing
- [ ] Build Windows Executable ด้วย PyInstaller
- [ ] จัดทำ `docs/USER_GUIDE.md` และ `docs/TEST_REPORT.md` ภาษาไทย
- [ ] ตรวจสอบใบอนุญาต (`LICENSE`) ร่วมกับเจ้าของโครงการก่อนออก Release
