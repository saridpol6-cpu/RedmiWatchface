# สถาปัตยกรรมทางเทคนิค (TECHNICAL ARCHITECTURE)

ปรับปรุงล่าสุด: 2026-12-18 09:28 (Asia/Bangkok, UTC+7)

## 1. หลักการออกแบบ

1. **ความเป็นอิสระ (Independence):** พัฒนา Editor, Project Schema (`.rwfs`), Preview Renderer, Native Compiler และ Installer Research ภายในโครงการเอง ไม่เรียกใช้ Mi Create หรือ EasyFace เป็น dependency หลัก
2. **การแยกชั้นการทำงาน (Modular Separation):** แยก UI (`app/`, `designer/canvas.py`, `designer/layers.py`, `designer/properties.py`), โมเดลสถานะไร้ Qt (`designer/document.py`, `designer/tools.py`, `designer/diagnostics.py`, `designer/autosave.py`), โมเดลข้อมูล (`project/`, `device/`), การเรนเดอร์ (`renderer/`, `components/`), ระบบ Binary (`compiler/`) และระบบสื่อสารอุปกรณ์ (`installer/`) ออกจากกันชัดเจน เพื่อให้ทดสอบด้วย `pytest` ได้ทั้งแบบ Headless และ Offscreen Qt
3. **ความซื่อสัตย์ของสถานะ (Honest Verification):** แยกฟิลด์ที่ยืนยันจากอุปกรณ์จริงแล้ว ออกจากค่าที่คาดหมาย (Expected) หรือยังไม่ยืนยัน (Unverified) และห้าม Hardcode firmware version หรือ credentials

---

## 2. โครงสร้างโมดูลของระบบ

```text
RedmiWatchface/
├── app/            # Entry point (main.py), MainWindow (window.py), Settings, Dark Theme
├── designer/       # EditorDocument (Undo/Redo), 410x502 CanvasView, Layers, Properties, Align/Distribute, Autosave, Diagnostics
├── components/     # Watch Face Component Catalog & Factories (11 layer types)
├── renderer/       # Headless Pillow Preview Engine, Font & Image Data-URI handling, Sensor Simulation
├── project/        # .rwfs Project Schema (Pydantic v2), Loader, Saver, Validator
├── compiler/       # Binary Parser Prototype, Verifier (Phase 1) และ Native Encoder (Phase 3)
├── installer/      # BLE Research Mode & Safety Guardrails (Phase 4)
├── device/         # Device Profiles (redmi_watch_5_lite.py, device_profiles.json)
├── templates/      # เทมเพลตโปรเจกต์ .rwfs เริ่มต้น (410x502)
├── tests/          # ชุดทดสอบอัตโนมัติ (pytest — 22 tests รวม Offscreen Qt UI)
└── docs/           # เอกสารสถาปัตยกรรม วิจัย คู่มือ และ AI Handoff
```

---

## 3. การตัดสินใจทางเทคนิคหลัก (Architecture Decisions)

### ADR-001: รูปแบบไฟล์โปรเจกต์ `.rwfs` และการฝังทรัพยากร (Self-Contained Assets)
- ใช้ JSON ที่ตรวจสอบโครงสร้างด้วย **Pydantic v2** (`project/schema.py`, `schema_version = "1.0.0"`)
- แยกโครงสร้าง `canvas` (410 × 502), `device_profile_id`, `layers` (หน้าปัดหลัก), `aod` (Always-On Display แยกอิสระ), `images`, `fonts` และ `metadata`
- เมื่อนำเข้ารูปภาพ PNG/JPEG/BMP หรือฟอนต์ TTF/OTF ผ่าน Desktop Editor ระบบจะตรวจสอบความถูกต้องของไฟล์แบบ Read-only แล้วแปลงเป็น Base64 Data URI เก็บใน `images` / `fonts` ของ `.rwfs` เพื่อให้โปรเจกต์ย้ายข้ามคอมพิวเตอร์ได้โดยไม่เกิดปัญหาไฟล์ภาพหาย (และยังรองรับ relative/absolute path ตามปกติ)
- Data Binding ทุกตัวเริ่มต้นเป็น `simulated` จนกว่าจะยืนยันกับ Firmware จริงบนอุปกรณ์

### ADR-002: Headless Pillow Preview Engine + Qt `QGraphicsView` Overlay (WYSIWYG)
- `renderer/engine.py` เรนเดอร์หน้าปัดที่ความละเอียดจริง 410 × 502 ด้วย **Pillow** โดยไม่ผูกกับ Qt ทำให้รันใน CI/CLI และคำนวณอัตราส่วนพิกเซลสว่างของ AOD (`compute_lit_pixel_ratio`) ได้อย่างแม่นยำ
- `designer/canvas.py` (`CanvasView`) แสดงภาพผลลัพธ์จาก `render_project` เป็นพื้นหลังของ `QGraphicsScene` และวาง `LayerItem` แบบโปร่งใสทับด้านบนเพื่อจัดการการเลือก ลากย้าย ปรับขนาด หมุน Grid และ Safe-area overlay ทำให้ภาพขณะแก้ไขตรงกับผลลัพธ์ Preview 100%
- ใช้ `PySide6-Essentials` แทน `PySide6` ชุดเต็ม เพื่อลดขนาด dependency ที่ไม่จำเป็น (เช่น QtWebEngine กว่า 130 MB) และช่วยให้ติดตั้งบนเครื่องใหม่/CI ได้รวดเร็ว

### ADR-003: Snapshot-Based `EditorDocument` & Non-Destructive Autosave
- การแก้ไขทุกชนิดผ่าน `designer/document.py` (`EditorDocument`) ซึ่งตรวจสอบด้วย Pydantic ก่อนบันทึก Snapshot ลง Undo Stack (สูงสุด 200 ขั้น)
- `designer/autosave.py` บันทึกไฟล์สำรองแยกไปยัง `%LOCALAPPDATA%\RedmiWatchFaceStudio\autosave\<name>.autosave.rwfs` โดยไม่เขียนทับไฟล์ต้นฉบับของผู้ใช้และไม่ล้างสถานะ `dirty`

### ADR-004: Binary Parser Prototype & ความปลอดภัยของ Device Installer
- `compiler/parser.py` ตรวจสอบไฟล์ `.bin` แบบ Read-only (Magic Bytes, Adler-32, CRC32, SHA-256, Embedded PNG และ Research Container) และสามารถเรียกดูผลจากเมนู **Compile → ตรวจสอบไฟล์ .bin แบบ Read-only** ในโปรแกรมได้ทันที
- เมนูส่งออก Native `.bin` และ Bluetooth Installer แสดงสถานะตามจริงว่ายังไม่เปิดใช้งาน / อยู่ใน Research Mode จนกว่าจะผ่านการยืนยันกับไฟล์และอุปกรณ์ Redmi Watch 5 Lite จริง

### ADR-005: การจัดการใบอนุญาต (License Compliance)
- ห้ามคัดลอกโค้ดจากโครงการ GPL-3.0 เข้ามาใน Repository นี้โดยไม่จัดการข้อกำหนดใบอนุญาตอย่างถูกต้อง
- ไฟล์ `LICENSE` ยังไม่ถูกสร้างโดยอัตโนมัติ เพื่อให้เจ้าของโครงการเป็นผู้เลือกใบอนุญาตเองตามข้อกำหนด
