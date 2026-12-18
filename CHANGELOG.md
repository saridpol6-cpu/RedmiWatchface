# ประวัติการเปลี่ยนแปลง (CHANGELOG) — REDMI WATCH FACE STUDIO

บันทึกเฉพาะการเปลี่ยนแปลงที่เกิดขึ้นจริงในโครงการนี้

---

## ยังไม่ออกเวอร์ชัน (Unreleased)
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

### ข้อจำกัดที่ทราบ (Known Limitations)
- ยังไม่มี Desktop Editor UI (วางแผนใน Phase 2)
- ยังไม่สามารถ Compile ไฟล์ `.bin` สำหรับ Redmi Watch 5 Lite จริงได้ จนกว่าจะได้ไฟล์ `.bin` อ้างอิงจริงมายืนยัน Byte Layout
- ยังไม่สามารถติดตั้งหน้าปัดผ่าน Bluetooth ได้จริง (อยู่ใน Research Mode)
- ยังไม่มีไฟล์ `LICENSE` รอเจ้าของโครงการเลือกใบอนุญาตอย่างเป็นทางการ
