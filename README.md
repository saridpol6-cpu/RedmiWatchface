# REDMI WATCH FACE STUDIO

ปรับปรุงล่าสุด: 2026-12-19 15:52 (Asia/Bangkok, UTC+7)

โปรแกรม Windows Desktop แบบอิสระสำหรับออกแบบ แก้ไข จำลอง ตรวจสอบ สร้างไฟล์ Native Watch Face และวิจัยระบบติดตั้งหน้าปัดสำหรับ **Xiaomi Redmi Watch 5 Lite** โดยพัฒนาสถาปัตยกรรม Editor, Project Format (`.rwfs`), Preview Engine, Native Compiler และ Installer Research ภายในโครงการเอง ไม่พึ่งพา Mi Create หรือ EasyFace เป็น dependency หลัก

- **Repository หลัก:** https://github.com/saridpol6-cpu/RedmiWatchface
- **สถานะปัจจุบัน:** **Phase 1–5 (Software/UI/SiFli eZip `43 08 20 00`/Multi-frame Preview/Packaging Complete — `46/46 tests PASS`, `RedmiWatchFaceStudio.exe` Ready)** — ยืนยันฮาร์ดแวร์ `M2352W1` / `v5.2.154`: `CleanFace.bin` และ `CleanFace_SameId.bin` (`167210065`) **PASSED**; คง `flash_ready=False` จนกว่าจะทดสอบเปิดไฟล์จาก eZip Compiler บนเครื่องจริง

---

## อุปกรณ์เป้าหมาย

- **รุ่น:** Xiaomi Redmi Watch 5 Lite
- **ความละเอียดหน้าจอที่คาดหมาย:** 410 × 502 พิกเซล (1.96-inch AMOLED — *ต้องยืนยันกับอุปกรณ์จริง*)
- **Device Type ID จากชุมชน:** `3652` (*ต้องยืนยันกับอุปกรณ์จริง*)
- **ระบบปฏิบัติการ:** Xiaomi HyperOS (RTOS/NuttX)
- **Firmware Version:** ไม่ Hardcode ในโค้ด ต้องอ่านและกรอกจากอุปกรณ์จริงใน [docs/DEVICE_PROFILE_TEMPLATE.md](docs/DEVICE_PROFILE_TEMPLATE.md)

---

## สถานะความสามารถของโครงการ

### ทำงานได้จริงแล้ว (Implemented & Tested)
- **Desktop Visual Editor (`app/`, `designer/`):**
  - แอปพลิเคชัน Windows Desktop ด้วย **PySide6-Essentials** สไตล์ Professional Dark UI ทำงานได้สมบูรณ์แม้ไม่เชื่อมต่อ Bluetooth
  - **Interactive Canvas 410 × 502:** Drag & Drop องค์ประกอบจาก Palette, คลิกเลือก (เดี่ยว/หลายชิ้น), ลากย้าย, ปรับขนาดด้วย Corner Handle, หมุนองศา, เลื่อนด้วยปุ่มลูกศร (1px / Shift+ลูกศร 10px), ซูมเข้า-ออก (Ctrl+Wheel / เมนู), แสดง Grid, Snap to Grid และกรอบ Safe Area
  - **Align & Distribute Tools:** จัดแนวชิดซ้าย/กลาง/ขวา/บน/กึ่งกลาง/ล่าง/กลางจอ และกระจายระยะห่างแนวนอน/แนวตั้ง
  - **Layer Manager & Property Inspector:** จัดลำดับชั้น (ขึ้น/ลง), ซ่อน/แสดง, ล็อกเลเยอร์, ทำสำเนา, ลบ และแก้ไขคุณสมบัติทุกฟิลด์แบบเรียลไทม์
  - **Undo / Redo & Non-Destructive Autosave:** ย้อนกลับ/ทำซ้ำได้สูงสุด 200 ขั้น และบันทึกสำรองอัตโนมัติแยกไฟล์โดยไม่ทับไฟล์ผู้ใช้
- **Watch Face Components ครบ 11 ประเภท (`components/`):**
  - Digital Clock, Analog Clock (พร้อมเข็มชั่วโมง/นาที/วินาที), Date, Battery, Steps, Calories, Heart Rate, Progress (Arc / Bar), Text, Shape (Rectangle / Rounded / Ellipse / Line) และ Image (Data Binding แสดงสถานะ `simulated` อย่างชัดเจน)
- **AOD Designer & Diagnostics (`designer/diagnostics.py`):**
  - โหมดแก้ไข **AOD (Always-On Display)** แยกเลเยอร์จากหน้าปัดหลัก พร้อมตรวจพื้นหลังดำ (`#000000`) และคำนวณอัตราส่วนพิกเซลสว่าง (`AOD lit-pixel ratio <= 15%`) เพื่อลดความเสี่ยง Burn-in
- **Preview Engine & Asset Management (`renderer/`):**
  - เรนเดอร์ที่ความละเอียดอุปกรณ์จริง 410 × 502 ด้วย Pillow (WYSIWYG ตรงกับ Canvas), จำลองเวลาจริงหรือกำหนดเวลา/แบตเตอรี่/ก้าว/แคลอรี่/ชีพจรเอง และส่งออกภาพตัวอย่าง PNG
  - นำเข้ารูปภาพ PNG/JPEG/BMP และฟอนต์ TTF/OTF แบบฝัง Base64 Data URI ลงในโปรเจกต์ `.rwfs`
- **Project Format `.rwfs` (`project/`) & Device Profile (`device/`):**
  - Schema v1.0.0 (Pydantic v2), New (Starter Template / Blank), Open, Save, Save As, Validator และเทมเพลต `templates/default_digital_410x502.rwfs`, `templates/analog_sport_410x502.rwfs`, `templates/bento_health_410x502.rwfs`
- **Binary Parser & Phase 3 Experimental Container Compiler (`compiler/`):**
  - **Parser & Verifier (`parser.py`, `container.py`, `verifier.py`):** รองรับการอ่านและตรวจสอบโครงสร้างจริงของ Xiaomi RTOS Container (`5A A5 34 12` — File Header 172B, Screen Header, Widget Table `0x0100`, พิกัด `(x, y)` และ Preview Header `244×298`) ยืนยันแล้วบน `CleanFace.face` และ `CleanFaceKms.face`
  - **Native Compiler (`encoder.py`, `compression.py`):** แปลงโปรเจกต์ `.rwfs` เป็นโครงสร้าง `5A A5 34 12` พร้อมเข้ารหัสภาพมาตรฐาน **RLE v2 (8-bit Palette 256×4 BGRA)** และ **RLE v1 (32-bit BGRA)** (อ้างอิงสเปกเปิด MIT `band10-toolkit`), Preview `244×298` และตรวจสอบ Round-trip (`compile -> inspect -> decode_image_block -> verify`) ครบ 100% (`flash_ready=False` จนกว่าจะทดสอบบนนาฬิกาจริง)
- **Installer Research Guardrails & Dual-Mode Bluetooth (`installer/`):**
  - ติดตั้ง `bleak` และพัฒนาโมดูล `bluetooth.py`, `pairing.py`, `transfer.py` รองรับทั้ง **BLE 4.0+ (Read-only GATT)** และ **สลับเป็น Bluetooth Classic (`bthprops.cpl`) อัตโนมัติ** บนเครื่องที่ใช้ตัวรับรุ่นเก่า (`Generic Bluetooth Radio` / ไม่มี `BLE Central Role`) พร้อมล็อกไม่ให้ส่งคำสั่ง Pairing/Transfer ที่ยังไม่ผ่านการพิสูจน์
- **Automated Tests & CI (`tests/`, `.github/workflows/tests.yml`):**
  - ชุดทดสอบ `pytest` **35 tests** (ครอบคลุม Phase 1 Binary Parser, Phase 2 Desktop UI/Renderer/EditorDocument/Templates, Phase 3 RLE v1/v2 + `5A A5 34 12` Round-trip และ Phase 4 BLE/Classic Fallback/Guardrails) และ `ruff` lint

### กำลังพัฒนา / วางแผนไว้ (Planned / Experimental / Not Implemented)
- **Physical-Device Flashing Verification (Phase 3/4):** ทดสอบไฟล์ `.bin` จาก Phase 3 Compiler บน Redmi Watch 5 Lite จริง และวิจัยโปรโตคอล Xiaomi Protobuf BLE ที่ปลอดภัยใน Phase 4
- **Bluetooth Installer (Phase 4 — Experimental / Research Mode Only):** ล็อกอยู่ใน Research Mode ยังไม่รองรับการส่งไฟล์ไปยังนาฬิกาจริงจนกว่าจะพิสูจน์โปรโตคอล Xiaomi Protobuf BLE ที่ได้รับอนุญาตและปลอดภัย
- **Windows Executable Build `.exe` (Phase 5 — Planned):** จะรองรับการแพ็กด้วย PyInstaller ในระยะที่ 5

---

## วิธีติดตั้งและรันจาก Source Code บน Windows

ดูรายละเอียดครบถ้วนใน [docs/DEVELOPMENT_SETUP.md](docs/DEVELOPMENT_SETUP.md)

```powershell
git clone https://github.com/saridpol6-cpu/RedmiWatchface.git
cd RedmiWatchface
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[ble,ui,dev]"
```

### การเปิดโปรแกรม Desktop Editor
ดับเบิลคลิกไฟล์ `run_studio.bat` ที่โฟลเดอร์หลัก (หรือลากไฟล์ `.rwfs` ไปวางบน `run_studio.bat`) หรือรันผ่าน PowerShell:
```powershell
.\run_studio.bat
# หรือเรียกผ่าน Python โดยตรง
.\.venv\Scripts\python.exe -m app.main
```

### การรันชุดทดสอบและ Lint
```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pytest
```

### การตรวจสอบไฟล์ `.bin` แบบ Read-only (CLI Prototype)
```powershell
.\.venv\Scripts\python.exe -m compiler.parser path\to\sample.bin
```

---

## โครงสร้างโครงการ

```text
RedmiWatchface/
├── README.md
├── CHANGELOG.md
├── PROJECT_PLAN.md
├── pyproject.toml
├── requirements.txt
├── .gitignore
├── .env.example
├── app/                # Entry point, MainWindow, Settings และ Dark Theme (PySide6)
├── designer/           # EditorDocument, 410x502 Canvas, Layers, Properties, Tools, Autosave, Diagnostics
├── components/         # Component Catalog & Factories (11 ประเภท)
├── renderer/           # Headless Pillow Preview Engine, Fonts, Images และ Sensor Simulation
├── device/             # Device Profile ของ Redmi Watch 5 Lite
├── project/            # .rwfs Project Schema, Loader, Saver, Validator
├── compiler/           # Phase 1 Binary Parser Prototype และ Structural Verifier
├── installer/          # BLE Installer Research Mode & Safety Guardrails
├── templates/          # เทมเพลตโปรเจกต์ .rwfs เริ่มต้น (410x502)
├── tests/              # ชุดทดสอบอัตโนมัติ (pytest — 46 tests)
├── docs/               # เอกสารสถาปัตยกรรม วิจัย คู่มือ และ AI Handoff
└── .github/workflows/  # GitHub Actions CI (Windows + Python 3.11 + ruff + pytest)
```

---

## เอกสารสำคัญของโครงการ

- [PROJECT_PLAN.md](PROJECT_PLAN.md) — แผนพัฒนา 5 ระยะและ Milestones
- [docs/USER_GUIDE.md](docs/USER_GUIDE.md) — คู่มือการใช้งานโปรแกรมภาษาไทย
- [docs/DEVELOPMENT_STATUS.md](docs/DEVELOPMENT_STATUS.md) — สถานะทางการของโครงการ
- [docs/AI_HANDOFF.md](docs/AI_HANDOFF.md) — บันทึกส่งต่องานระหว่างโมเดล AI และ Session
- [docs/TECHNICAL_ARCHITECTURE.md](docs/TECHNICAL_ARCHITECTURE.md) — สถาปัตยกรรมและการตัดสินใจทางเทคนิค
- [docs/DEVELOPMENT_SETUP.md](docs/DEVELOPMENT_SETUP.md) — คู่มือเตรียมเครื่อง Windows ตั้งแต่เริ่มต้น
- [docs/DEVICE_PROFILE_TEMPLATE.md](docs/DEVICE_PROFILE_TEMPLATE.md) — แบบฟอร์มเก็บข้อมูลจาก Redmi Watch 5 Lite จริง
- [docs/BINARY_FORMAT_SPEC.md](docs/BINARY_FORMAT_SPEC.md) — ข้อกำหนด Binary Format (Draft / Research)
- [docs/BINARY_RESEARCH_CHECKLIST.md](docs/BINARY_RESEARCH_CHECKLIST.md) — รายการตรวจสอบงานวิจัย Binary

---

## ข้อจำกัด ความเสี่ยง และใบอนุญาต

- **ยังไม่รองรับการ Compile เป็น `.bin` หรือติดตั้งลง Redmi Watch 5 Lite จริง** จนกว่าจะผ่านการยืนยัน Binary Structure และทดสอบกับอุปกรณ์จริง
- **Data Bindings ทุกชนิดยังอยู่ในโหมด `simulated`** เพื่อใช้จำลองบน Desktop Editor จนกว่าจะตรวจสอบรายการที่ Firmware รองรับจริง
- **ห้ามใช้ไฟล์ Research Fixture (`RWFS` magic) แฟลชลงนาฬิกาจริง** ไฟล์ดังกล่าวใช้สำหรับทดสอบ Parser/Verifier เท่านั้น
- **ใบอนุญาต (`LICENSE`):** ยังไม่ได้ระบุไฟล์ `LICENSE` เพื่อให้เจ้าของโครงการเป็นผู้เลือกใบอนุญาตอย่างเป็นทางการเอง
- **การรายงานปัญหา:** สามารถเปิด GitHub Issue ได้ที่ https://github.com/saridpol6-cpu/RedmiWatchface/issues
