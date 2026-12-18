# บันทึกส่งต่องานระหว่างโมเดล AI (AI HANDOFF)

- **วันที่และเวลาจริง:** 2026-12-18 08:08 (Asia/Bangkok, UTC+7)
- **โมเดลที่ใช้ใน Session นี้:** Gemini 4 Neon (Medium)
- **Repository:** https://github.com/saridpol6-cpu/RedmiWatchface
- **Branch:** `main`
- **Commit ล่าสุดที่ตรวจสอบก่อนเริ่ม Session:** `5fb66d8` (`Initial commit` — มีเพียง `README.md` 16 ไบต์)
- **Phase / Milestone ปัจจุบัน:** **Phase 1 — Device & Binary Research (Foundation & Prototype Complete)**

---

## 1. งานที่ทำเสร็จใน Session นี้

- ตรวจสอบและโคลน Repository เป้าหมาย `saridpol6-cpu/RedmiWatchface`
- ค้นคว้าข้อมูลสาธารณะของ Xiaomi Redmi Watch 5 Lite (ยืนยันว่าไม่พบ Repository สาธารณะ `small2cats/xiaomi-watchface-toolkit` และบันทึกข้อเท็จจริงไว้)
- สร้างโครงสร้างโครงการ Python 3.11+, `pyproject.toml`, `requirements.txt`, `.gitignore`, `.env.example` และ GitHub Actions CI (`.github/workflows/tests.yml`)
- พัฒนาโมดูล `device/` (Device Profile Redmi Watch 5 Lite), `project/` (`.rwfs` Schema v1.0.0, Loader, Saver, Validator), `compiler/` (Phase 1 Read-only Binary Parser Prototype & Structural Verifier), `installer/` (Research Mode Guardrails) และเทมเพลต `templates/default_digital_410x502.rwfs`
- เขียนชุดทดสอบอัตโนมัติ 11 tests และรันผ่านทั้งหมด
- จัดทำเอกสารภาษาไทยครบตามข้อกำหนด MASTER PROMPT V1.3

## 2. ไฟล์และโมดูลที่สร้าง/แก้ไข

- Root: `README.md`, `CHANGELOG.md`, `PROJECT_PLAN.md`, `pyproject.toml`, `requirements.txt`, `.gitignore`, `.env.example`
- CI: `.github/workflows/tests.yml`
- Device: `device/__init__.py`, `device/redmi_watch_5_lite.py`, `device/device_profiles.json`
- Project: `project/__init__.py`, `project/schema.py`, `project/loader.py`, `project/saver.py`, `project/validator.py`
- Compiler (Phase 1 Prototype): `compiler/__init__.py`, `compiler/parser.py`, `compiler/verifier.py`
- Installer (Research Stub): `installer/__init__.py`, `installer/bluetooth.py`
- Templates: `templates/default_digital_410x502.rwfs`
- Tests: `tests/test_device_profile.py`, `tests/test_project_schema.py`, `tests/test_binary_parser.py`
- Docs: `docs/TECHNICAL_ARCHITECTURE.md`, `docs/DEVICE_PROFILE_TEMPLATE.md`, `docs/BINARY_RESEARCH_CHECKLIST.md`, `docs/BINARY_FORMAT_SPEC.md`, `docs/DEVELOPMENT_SETUP.md`, `docs/DEVELOPMENT_STATUS.md`, `docs/AI_HANDOFF.md`

## 3. ผลการทดสอบล่าสุด

| คำสั่ง | ผลลัพธ์ | รายละเอียด |
| :--- | :--- | :--- |
| `.venv\Scripts\python.exe -m ruff check .` | **PASS** | `All checks passed!` (0 errors) |
| `.venv\Scripts\python.exe -m pytest` | **PASS** | `11 passed in 0.25s` |

## 4. ข้อตกลงทางเทคนิคที่ต้องรักษา (Invariants)

1. **ห้าม Hardcode Firmware Version หรือ Claims ที่ยังไม่ยืนยัน:** ค่าใน `device/device_profiles.json` ที่ยังไม่ได้พิสูจน์บนเครื่องจริงต้องคง `*_verified: false` และ `firmware_version: null`
2. **ห้ามทำเครื่องหมาย `flash_ready=True` ให้ไฟล์ Research Fixture:** `RWFS` magic ใน `compiler/parser.py` ใช้สำหรับ Test Harness เท่านั้น ไม่ใช่ไฟล์สำหรับแฟลชลงนาฬิกาจริง
3. **รักษา `.rwfs` Schema v1.0.0 (`project/schema.py`):** หากต้องขยายฟิลด์ให้เพิ่มแบบ Backward-compatible หรืออัปเดต `schema_version` พร้อมบันทึก ADR ใน `docs/TECHNICAL_ARCHITECTURE.md`
4. **ไม่สร้าง `LICENSE` โดยพลการ:** รอเจ้าของโครงการเลือกใบอนุญาตเอง
5. **ไม่ Commit ไฟล์ใน `device_dumps/`, `.env`, keys หรือข้อมูลส่วนตัว**

## 5. ปัญหาที่ยังไม่แก้และหลักฐานประกอบ

- ยังไม่มีไฟล์ `.bin` จริงของ Redmi Watch 5 Lite สำหรับยืนยัน Native Container Offset/Compression (รายละเอียดใน `docs/BINARY_RESEARCH_CHECKLIST.md`)
- ไม่พบ `github.com/small2cats/xiaomi-watchface-toolkit` ในการค้นหาสาธารณะเมื่อ 2026-12-18

## 6. งานถัดไปที่มีลำดับความสำคัญ (สำหรับ Session/โมเดลถัดไป)

1. **ลำดับ 1 (เหมาะกับ Hydrogen / งาน UI ที่มีขอบเขตชัดเจน):** เริ่ม **Phase 2 — Desktop Editor MVP** ด้วย PySide6:
   - ติดตั้ง `PySide6` (`pip install -e ".[ui,dev]"`)
   - สร้าง `app/main.py`, `app/window.py` (Professional Dark UI), `designer/canvas.py` (410 × 502 Canvas + Grid/Zoom + Drag/Select/Move), `designer/layers.py`, `designer/properties.py`
   - สร้าง `renderer/preview.py` สำหรับจำลองเวลา/แบตเตอรี่/ก้าว (Active Mode + AOD Mode) โดยเชื่อมกับ `project/` (`load_project`, `save_project`, `validate_project`)
   - เขียน Unit Tests สำหรับ `renderer/` และ `designer/` state logic ที่รันได้ใน headless CI
2. **ลำดับ 2 (เหมาะกับ Carbon / งานวิเคราะห์เชิงลึก เมื่อผู้ใช้มีไฟล์ `.bin` จริง):**
   - วิเคราะห์ไฟล์ `.bin` ของ Redmi Watch 5 Lite ใน `device_dumps/`
   - อัปเดต `docs/BINARY_FORMAT_SPEC.md` และเพิ่ม Native Parser/Verifier ใน `compiler/`

## 7. งานที่ต้องให้ผู้ใช้ทดสอบบน Redmi Watch 5 Lite จริง

- กรอกข้อมูลจริงจากนาฬิกา (Model Number, Firmware Version, Region) ลงใน `docs/DEVICE_PROFILE_TEMPLATE.md`
- จัดหาไฟล์ `.bin` อ้างอิงที่มีสิทธิ์ใช้งาน (วางใน `device_dumps/` บนเครื่อง local) เพื่อใช้วิเคราะห์โครงสร้าง Binary ใน Phase 1/3
- เลือกใบอนุญาตที่ต้องการเพื่อสร้างไฟล์ `LICENSE`
