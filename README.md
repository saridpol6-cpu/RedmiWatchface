# REDMI WATCH FACE STUDIO

ปรับปรุงล่าสุด: 2026-12-18 08:08 (Asia/Bangkok, UTC+7)

โปรแกรม Windows Desktop แบบอิสระสำหรับออกแบบ แก้ไข จำลอง ตรวจสอบ สร้างไฟล์ Native Watch Face และวิจัยระบบติดตั้งหน้าปัดสำหรับ **Xiaomi Redmi Watch 5 Lite** โดยพัฒนาสถาปัตยกรรม Editor, Project Format (`.rwfs`), Preview Engine, Native Compiler และ Installer Research ภายในโครงการเอง ไม่พึ่งพา Mi Create หรือ EasyFace เป็น dependency หลัก

- **Repository หลัก:** https://github.com/saridpol6-cpu/RedmiWatchface
- **สถานะปัจจุบัน:** **Phase 1 — Device & Binary Research (กำลังดำเนินการ)** — วางโครงสร้างโครงการ, Device Profile, `.rwfs` Schema/Validator, Binary Parser Prototype และชุดทดสอบอัตโนมัติ (11/11 tests ผ่าน) เสร็จแล้ว รอข้อมูล Firmware จริงและไฟล์ `.bin` อ้างอิงจากอุปกรณ์จริง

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
- **Device Profile (`device/`):** โครงสร้างข้อมูล Xiaomi Redmi Watch 5 Lite พร้อมตัวบ่งชี้สถานะการยืนยัน (`*_verified`) ป้องกันการสมมติค่าฮาร์ดแวร์/Firmware
- **Project Format `.rwfs` (`project/`):** Schema v1.0.0 ด้วย Pydantic v2, Loader, Saver และ Validator (ตรวจขนาด Canvas, Duplicate ID, Layer Clipping, Safe Area, AOD Black Background และ Asset/Font References) พร้อมเทมเพลตเริ่มต้น `templates/default_digital_410x502.rwfs`
- **Binary Parser Prototype & Verifier (`compiler/`):** เครื่องมือตรวจสอบไฟล์ `.bin` แบบ Read-only (ตรวจจับ Magic Bytes, คำนวณ Adler-32/CRC32/SHA-256, ตรวจหา Embedded PNG และตรวจสอบโครงสร้าง Research Container + Resource Pointer Bounds/Overlap)
- **Installer Research Guardrails (`installer/`):** โมดูลควบคุมความปลอดภัย ล็อกอยู่ที่ `RESEARCH` mode เพื่อไม่ให้ส่งคำสั่ง BLE ที่ยังไม่ผ่านการพิสูจน์ไปยังนาฬิกาจริง
- **Automated Tests & CI (`tests/`, `.github/workflows/tests.yml`):** ชุดทดสอบ `pytest` (11 tests) และ `ruff` lint

### กำลังพัฒนา / วางแผนไว้ (Planned / Experimental / Not Implemented)
- **Desktop Visual Editor (Phase 2 — Not Implemented):** แอป PySide6, Canvas 410 × 502, Drag & Drop, Layer Manager, Property Inspector, AOD Designer และ Preview Engine
- **Native `.bin` Compiler สำหรับ Redmi Watch 5 Lite (Phase 3 — Not Implemented):** รอผลยืนยันโครงสร้าง Binary จริงจากไฟล์อ้างอิงของอุปกรณ์ก่อนพัฒนา Encoder
- **Bluetooth Installer (Phase 4 — Experimental / Research Only):** ยังไม่รองรับการส่งไฟล์ไปยังนาฬิกาจริงจนกว่าจะพิสูจน์โปรโตคอล Xiaomi Protobuf BLE ที่ได้รับอนุญาตและปลอดภัย
- **Windows Executable Build (Phase 5 — Not Implemented):** จะรองรับ PyInstaller build หลังจบ Phase 2–4

---

## วิธีติดตั้งและรันจาก Source Code บน Windows

ดูรายละเอียดครบถ้วนใน [docs/DEVELOPMENT_SETUP.md](docs/DEVELOPMENT_SETUP.md)

```powershell
git clone https://github.com/saridpol6-cpu/RedmiWatchface.git
cd RedmiWatchface
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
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
├── device/             # Device Profile ของ Redmi Watch 5 Lite
├── project/            # .rwfs Project Schema, Loader, Saver, Validator
├── compiler/           # Phase 1 Binary Parser Prototype และ Structural Verifier
├── installer/          # BLE Installer Research Mode & Safety Guardrails
├── templates/          # เทมเพลตโปรเจกต์ .rwfs เริ่มต้น (410x502)
├── tests/              # ชุดทดสอบอัตโนมัติ (pytest)
├── docs/               # เอกสารสถาปัตยกรรม วิจัย คู่มือ และ AI Handoff
└── .github/workflows/  # GitHub Actions CI (Windows + Python 3.11 + ruff + pytest)
```

---

## เอกสารสำคัญของโครงการ

- [PROJECT_PLAN.md](PROJECT_PLAN.md) — แผนพัฒนา 5 ระยะและ Milestones
- [docs/DEVELOPMENT_STATUS.md](docs/DEVELOPMENT_STATUS.md) — สถานะทางการของโครงการ
- [docs/AI_HANDOFF.md](docs/AI_HANDOFF.md) — บันทึกส่งต่องานระหว่างโมเดล AI และ Session
- [docs/TECHNICAL_ARCHITECTURE.md](docs/TECHNICAL_ARCHITECTURE.md) — สถาปัตยกรรมและการตัดสินใจทางเทคนิค
- [docs/DEVELOPMENT_SETUP.md](docs/DEVELOPMENT_SETUP.md) — คู่มือเตรียมเครื่อง Windows ตั้งแต่เริ่มต้น
- [docs/DEVICE_PROFILE_TEMPLATE.md](docs/DEVICE_PROFILE_TEMPLATE.md) — แบบฟอร์มเก็บข้อมูลจาก Redmi Watch 5 Lite จริง
- [docs/BINARY_FORMAT_SPEC.md](docs/BINARY_FORMAT_SPEC.md) — ข้อกำหนด Binary Format (Draft / Research)
- [docs/BINARY_RESEARCH_CHECKLIST.md](docs/BINARY_RESEARCH_CHECKLIST.md) — รายการตรวจสอบงานวิจัย Binary

---

## ข้อจำกัด ความเสี่ยง และใบอนุญาต

- **ยังไม่รองรับการ Compile หรือติดตั้งบน Redmi Watch 5 Lite จริง** จนกว่าจะผ่านการยืนยัน Binary Structure และทดสอบกับอุปกรณ์จริง
- **ห้ามใช้ไฟล์ Research Fixture (`RWFS` magic) แฟลชลงนาฬิกาจริง** ไฟล์ดังกล่าวใช้สำหรับทดสอบ Parser/Verifier เท่านั้น
- **ใบอนุญาต (`LICENSE`):** ยังไม่ได้ระบุไฟล์ `LICENSE` เพื่อให้เจ้าของโครงการเป็นผู้เลือกใบอนุญาตอย่างเป็นทางการเอง
- **การรายงานปัญหา:** สามารถเปิด GitHub Issue ได้ที่ https://github.com/saridpol6-cpu/RedmiWatchface/issues
