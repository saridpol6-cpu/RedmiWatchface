# บันทึกส่งต่องานระหว่างโมเดล AI (AI HANDOFF)

- **วันที่และเวลาจริง:** 2026-12-18 09:28 (Asia/Bangkok, UTC+7)
- **โมเดลที่ใช้ใน Session นี้:** เริ่มต้น Phase 2 ด้วย Claude Opus 5.5 (Medium) และรับช่วงพัฒนาต่อจนจบ Milestone ด้วย Gemini 4 Carbon (Medium)
- **Repository:** https://github.com/saridpol6-cpu/RedmiWatchface
- **Branch:** `main`
- **Base Commit ก่อนจบ Session นี้:** `4eab08fec7706ed84a2e353b5c2e65e2328fb5d2` (`feat: initialize Phase 1 foundation, rwfs schema, binary parser prototype, and Thai docs`)
- **Phase / Milestone ปัจจุบัน:** **Phase 2 — Desktop Editor MVP (เสร็จสมบูรณ์ / Verified)**

---

## 1. งานที่ทำเสร็จใน Session นี้

- ตรวจสอบสถานะ Repository จาก commit `4eab08f` และรับช่วงงานข้ามโมเดลโดยรักษาโค้ดทั้งหมดของทั้ง Phase 1 และส่วนต้นของ Phase 2 อย่างครบถ้วน
- ติดตั้ง `PySide6-Essentials` (6.12.1) และอัปเดต `pyproject.toml`, `requirements.txt`, `.github/workflows/tests.yml`
- พัฒนา **Headless Pillow Preview Engine** (`renderer/`):
  - `renderer/preview.py` — `SimulatedData` และตัวจัดรูปแบบเวลา/วันที่แบบไม่ผูกกับ locale ระบบ
  - `renderer/fonts.py` — ระบบโหลดฟอนต์ระบบสำรอง + นำเข้า TTF/OTF เป็น Base64 Data URI
  - `renderer/images.py` — ระบบตรวจสอบและแปลงรูปภาพ PNG/JPEG/BMP เป็น Base64 Data URI แบบ Read-only
  - `renderer/engine.py` — เรนเดอร์หน้าปัด 410 × 502 ทั้ง Active และ AOD และคำนวณ `compute_lit_pixel_ratio`
- พัฒนา **Watch Face Components** ครบ 11 ประเภท (`components/registry.py`)
- พัฒนา **Designer Core & PySide6 Widgets** (`designer/`):
  - Qt-free core: `document.py` (`EditorDocument` พร้อม Undo/Redo 200 ขั้น), `tools.py` (Align & Distribute), `diagnostics.py` (Schema + AOD burn-in ratio check), `autosave.py` (`AutosaveManager`)
  - PySide6 UI: `qt_utils.py`, `canvas.py` (`CanvasView` + `LayerItem`), `layers.py` (`LayersPanel`), `properties.py` (`PropertiesPanel`), `palette.py` (`ComponentPalette` + `SimulationPanel`), `panels.py` (`AssetsPanel` + `DiagnosticsPanel`)
- พัฒนา **Desktop Application Shell** (`app/`):
  - `app/__init__.py`, `app/settings.py`, `app/theme/dark.py`, `app/window.py` (`MainWindow`), `app/main.py`
- เขียนชุดทดสอบใหม่ 3 ไฟล์ (`tests/test_renderer.py`, `tests/test_editor_document.py`, `tests/test_desktop_ui.py`) รวมกับของเดิมเป็น **22 tests** รันผ่านทั้งหมด และ `ruff check .` ผ่าน 0 errors

## 2. ไฟล์และโมดูลที่สร้าง/แก้ไขใน Phase 2

- แก้ไข: `pyproject.toml`, `requirements.txt`, `.github/workflows/tests.yml`, `README.md`, `CHANGELOG.md`, `PROJECT_PLAN.md`, `docs/TECHNICAL_ARCHITECTURE.md`, `docs/DEVELOPMENT_SETUP.md`, `docs/DEVELOPMENT_STATUS.md`, `docs/AI_HANDOFF.md`
- สร้างใหม่:
  - `app/__init__.py`, `app/main.py`, `app/window.py`, `app/settings.py`, `app/theme/__init__.py`, `app/theme/dark.py`
  - `components/__init__.py`, `components/registry.py`
  - `renderer/__init__.py`, `renderer/engine.py`, `renderer/preview.py`, `renderer/fonts.py`, `renderer/images.py`
  - `designer/__init__.py`, `designer/document.py`, `designer/tools.py`, `designer/diagnostics.py`, `designer/autosave.py`, `designer/qt_utils.py`, `designer/canvas.py`, `designer/layers.py`, `designer/properties.py`, `designer/palette.py`, `designer/panels.py`
  - `tests/test_renderer.py`, `tests/test_editor_document.py`, `tests/test_desktop_ui.py`

## 3. ผลการทดสอบล่าสุด

| คำสั่ง | ผลลัพธ์ | รายละเอียด |
| :--- | :--- | :--- |
| `.venv\Scripts\python.exe -m ruff check .` | **PASS** | `All checks passed!` (0 errors) |
| `$env:QT_QPA_PLATFORM="offscreen"; .venv\Scripts\python.exe -m pytest` | **PASS** | `22 passed in 1.12s` |

## 4. ข้อตกลงทางเทคนิคที่ต้องรักษา (Invariants)

1. **แยกชั้น Qt-free ออกจาก PySide6 เสมอ:** `designer/__init__.py`, `designer/document.py`, `designer/tools.py`, `designer/diagnostics.py`, `designer/autosave.py`, `components/` และ `renderer/` ต้อง **ไม่ import PySide6** เพื่อให้รันในสภาพแวดล้อมที่ไม่ได้ลง `.[ui]` ได้
2. **ห้าม Hardcode Firmware Version หรืออ้างว่า Compile/Install ทำงานได้จริง:** จนกว่าจะผ่านการพิสูจน์กับไฟล์ `.bin` จริงและนาฬิกา Redmi Watch 5 Lite จริง
3. **รักษา `.rwfs` Schema v1.0.0 (`project/schema.py`):** ไฟล์เทมเพลตและโปรเจกต์ที่บันทึกจาก Phase 2 ต้องเปิดได้ต่อเนื่องเสมอ
4. **Autosave ห้ามเขียนทับไฟล์ `.rwfs` ต้นฉบับของผู้ใช้** และห้ามล้าง `document.dirty`
5. **ไม่ Commit ไฟล์ใน `device_dumps/`, `.env`, keys หรือข้อมูลส่วนตัว และไม่สร้าง `LICENSE` แทนเจ้าของโครงการ**

## 5. ปัญหาที่ยังไม่แก้และหลักฐานประกอบ

- **Native Binary Specification สำหรับ Redmi Watch 5 Lite ยังไม่ยืนยัน:** ต้องรอไฟล์ `.bin` ตัวอย่างที่มีสิทธิ์ใช้งานจากผู้ใช้เพื่อวิเคราะห์ Byte Offset, Image Encoding และ Compression จริง (`docs/BINARY_RESEARCH_CHECKLIST.md`)
- **BLE Transfer Protocol ยังไม่ยืนยัน:** `installer/bluetooth.py` ล็อกอยู่ใน Research Mode

## 6. งานถัดไปที่มีลำดับความสำคัญ

1. **ลำดับ 1 (เมื่อผู้ใช้มีไฟล์ `.bin` อ้างอิงของ Redmi Watch 5 Lite — แนะนำ Carbon):**
   - วิเคราะห์ไฟล์ `.bin` จริงใน `device_dumps/` ด้วย `python -m compiler.parser` และการวิเคราะห์โครงสร้างไบต์เชิงลึก
   - บันทึกสเปกที่ยืนยันแล้วใน `docs/BINARY_FORMAT_SPEC.md` และเริ่มพัฒนา **Phase 3 — Native Compiler** (`compiler/container.py`, `compiler/encoder.py`, `compiler/compression.py`) พร้อม Round-trip Tests
2. **ลำดับ 2 (ทำได้ทันทีโดยไม่ต้องรอนาฬิกา — เหมาะกับ Hydrogen):**
   - เพิ่มเทมเพลตหน้าปัดตัวอย่างเพิ่มเติมใน `templates/` (เช่น Analog + Progress Watch Face 410 × 502)
   - จัดทำคู่มือผู้ใช้เบื้องต้น `docs/USER_GUIDE.md` ภาษาไทยสำหรับการใช้งาน Desktop Editor
   - เพิ่มฟีเจอร์อำนวยความสะดวกใน Editor เช่น คัดลอกเลเยอร์จาก Active ไปยัง AOD

## 7. งานที่ต้องให้ผู้ใช้ดำเนินการหรือทดสอบบนเครื่องจริง

- ทดลองเปิดใช้งาน Desktop Editor บน Windows ด้วยคำสั่ง `.\.venv\Scripts\python.exe -m app.main`
- กรอกข้อมูลจริงจากนาฬิกา **Redmi Watch 5 Lite** (Model Number, Firmware Version, Region) ใน `docs/DEVICE_PROFILE_TEMPLATE.md`
- จัดหาไฟล์ `.bin` อ้างอิงที่มีสิทธิ์ใช้งานวางไว้ใน `device_dumps/` บนเครื่องเพื่อเริ่มงานวิจัย Native Compiler (Phase 3)
- ระบุใบอนุญาตที่ต้องการสำหรับไฟล์ `LICENSE`
