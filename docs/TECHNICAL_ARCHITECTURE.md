# สถาปัตยกรรมทางเทคนิค (TECHNICAL ARCHITECTURE)

ปรับปรุงล่าสุด: 2026-12-18 08:05 (Asia/Bangkok, UTC+7)

## 1. หลักการออกแบบ

1. **ความเป็นอิสระ (Independence):** พัฒนา Editor, Project Schema (`.rwfs`), Preview Renderer, Native Compiler และ Installer Research ภายในโครงการเอง ไม่เรียกใช้ Mi Create หรือ EasyFace เป็น dependency หลัก
2. **การแยกชั้นการทำงาน (Modular Separation):** แยก UI (`app/`, `designer/`), โมเดลข้อมูล (`project/`, `device/`), การเรนเดอร์ (`renderer/`, `components/`), ระบบ Binary (`compiler/`) และระบบสื่อสารอุปกรณ์ (`installer/`) ออกจากกันชัดเจน เพื่อให้ทดสอบด้วย `pytest` ได้โดยไม่ต้องเปิดหน้าต่าง GUI หรือต่อ Bluetooth
3. **ความซื่อสัตย์ของสถานะ (Honest Verification):** แยกฟิลด์ที่ยืนยันจากอุปกรณ์จริงแล้ว ออกจากค่าที่คาดหมาย (Expected) หรือยังไม่ยืนยัน (Unverified) และห้าม Hardcode firmware version หรือ credentials

---

## 2. โครงสร้างโมดูลของระบบ

```text
RedmiWatchface/
├── app/            # Entry point, Main Window, Settings, Dark Theme (Phase 2)
├── designer/       # Visual Canvas 410x502, Layers, Properties, Tools (Phase 2)
├── components/     # Watch Face Components: Clock, Date, Battery, Steps, Shapes
├── renderer/       # Preview Engine, Font & Image rendering (Phase 2)
├── project/        # .rwfs Project Schema (Pydantic v2), Loader, Saver, Validator
├── compiler/       # Binary Parser Prototype, Verifier, และ Native Encoder (Phase 1 & 3)
├── installer/      # BLE Research Mode & Device Transfer (Phase 4)
├── device/         # Device Profiles (redmi_watch_5_lite.py, device_profiles.json)
├── assets/         # ทรัพยากรที่มีสิทธิ์เผยแพร่
├── templates/      # เทมเพลตโปรเจกต์ .rwfs เริ่มต้น
├── tests/          # ชุดทดสอบอัตโนมัติ (pytest) และ Synthetic Fixtures
└── docs/           # เอกสารสถาปัตยกรรม วิจัย คู่มือ และ AI Handoff
```

---

## 3. การตัดสินใจทางเทคนิคหลัก (Architecture Decisions)

### ADR-001: รูปแบบไฟล์โปรเจกต์ `.rwfs`
- ใช้ JSON ที่ตรวจสอบโครงสร้างด้วย **Pydantic v2** (`project/schema.py`) เพื่อให้อ่านง่าย ทำ diff บน Git ได้ และรองรับการขยาย Schema version (`schema_version = "1.0.0"`)
- แยกโครงสร้าง `canvas` (410 × 502), `device_profile_id`, `layers` (หน้าปัดหลัก), `aod` (Always-On Display แยกอิสระ), `assets` และ `metadata`
- Data Binding ทุกตัวต้องระบุสถานะการรองรับของ firmware (`verified` / `simulated` / `experimental`)

### ADR-002: Binary Parser Prototype ด้วย Python + `construct` / `struct`
- ใน Phase 1 สร้าง `compiler/parser.py` สำหรับวิเคราะห์ไฟล์ `.bin` แบบ **Research-First**:
  - ตรวจสอบขนาดไฟล์, Magic Bytes ที่พบในตระกูล Xiaomi RTOS/HyperOS (เช่น `5A A5 34 12` และ signature อื่นที่ต้องบันทึกเพิ่มเมื่อได้ไฟล์จริง)
  - คำนวณ Checksum (`Adler-32`, `CRC32`, `SHA-256`) เพื่อใช้ตรวจสอบความถูกต้องและเปรียบเทียบกับไฟล์อ้างอิง
  - รองรับการอ่านโครงสร้าง Experimental RWFS/Research Container Header และ Resource Table เพื่อทดสอบ Round-trip Test Harness
  - รายงานผลเป็นโครงสร้างข้อมูล `BinaryInspectionReport` ที่ระบุชัดเจนว่าส่วนใดยืนยันแล้วและส่วนใดยังเป็นสมมติฐาน (Unverified)

### ADR-003: ความปลอดภัยของ Device Installer
- โมดูล `installer/` เริ่มต้นในโหมด **Research Mode เท่านั้น** (`RWFS_INSTALLER_MODE=research`)
- ห้ามเก็บหรือ commit Pairing Keys, Crypt Keys หรือ Bluetooth MAC ของผู้ใช้ลงใน Repository
- โปรแกรม Desktop Editor ต้องเปิดและทำงานได้สมบูรณ์แม้ไม่มีอุปกรณ์ Bluetooth

### ADR-004: การจัดการใบอนุญาต (License Compliance)
- ห้ามคัดลอกโค้ดจากโครงการ GPL-3.0 เข้ามาใน Repository นี้โดยไม่จัดการข้อกำหนดใบอนุญาตอย่างถูกต้อง
- ไฟล์ `LICENSE` ยังไม่ถูกสร้างโดยอัตโนมัติ เพื่อให้เจ้าของโครงการเป็นผู้เลือกใบอนุญาตเองตามข้อกำหนด
