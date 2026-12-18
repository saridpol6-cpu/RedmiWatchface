# คู่มือการเตรียมเครื่องสำหรับพัฒนา (DEVELOPMENT SETUP)

ปรับปรุงล่าสุด: 2026-12-18 08:06 (Asia/Bangkok, UTC+7)

คู่มือนี้อธิบายการเตรียมเครื่อง Windows 10/11 ตั้งแต่เริ่มต้นจนสามารถ Clone, ติดตั้ง Dependencies และรันชุดทดสอบของ **REDMI WATCH FACE STUDIO** ได้ทันที

---

## 1. ความต้องการของระบบ

- **ระบบปฏิบัติการ:** Windows 10 (64-bit) หรือ Windows 11 (64-bit)
- **Python:** เวอร์ชัน 3.11 ขึ้นไป (ทดสอบจริงบน Python 3.11.9)
- **Git:** Git for Windows เวอร์ชันล่าสุด (ทดสอบจริงบน Git 2.56.1)
- **Git LFS / Submodules:** ปัจจุบันโครงการยังไม่ได้ใช้งาน Git LFS หรือ Git Submodules

---

## 2. การ Clone Repository และอัปเดตโค้ดล่าสุด

### กรณีเริ่มต้นบนเครื่องใหม่
```powershell
git clone https://github.com/saridpol6-cpu/RedmiWatchface.git
cd RedmiWatchface
git status
```

### กรณีมี Repository อยู่แล้ว (ก่อนเริ่มงานทุกครั้ง)
```powershell
cd RedmiWatchface
git status
git fetch origin
git pull --ff-only
```

---

## 3. การสร้าง Python Virtual Environment และติดตั้ง Dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

> **หมายเหตุสำหรับ Phase 2 (Desktop UI):** เมื่อเริ่มใช้งานส่วน PySide6 GUI สามารถติดตั้งเพิ่มเติมด้วย `pip install -e ".[ui,dev]"` หรือ `pip install -r requirements.txt`

---

## 4. การตั้งค่า Environment Variables

คัดลอกไฟล์ `.env.example` เป็น `.env` (เฉพาะเครื่องของคุณ ห้าม commit `.env` ขึ้น GitHub):

```powershell
Copy-Item .env.example .env
```

ค่าที่รองรับเบื้องต้น:
- `RWFS_LOG_LEVEL=INFO`
- `RWFS_INSTALLER_MODE=research`
- `RWFS_SAMPLE_DIR=device_dumps` (โฟลเดอร์เก็บไฟล์ `.bin` ส่วนตัวสำหรับวิเคราะห์แบบ read-only ซึ่งถูก ignore ใน `.gitignore`)

---

## 5. การรันชุดทดสอบและตรวจสอบโค้ด (Tests & Lint)

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pytest
```

---

## 6. การใช้งานเครื่องมือ Binary Inspection CLI (Phase 1 Prototype)

สามารถตรวจสอบไฟล์ `.bin` แบบ Read-only ได้โดยไม่แก้ไขไฟล์ต้นฉบับ:

```powershell
.\.venv\Scripts\python.exe -m compiler.parser path\to\sample.bin
```

---

## 7. การรัน Desktop Application และ Build Windows Executable

- **Desktop Editor (Phase 2):** ยังอยู่ระหว่างแผนพัฒนา (ดูสถานะล่าสุดใน `docs/DEVELOPMENT_STATUS.md`)
- **Windows Executable (Phase 5):** จะรองรับการ Build ด้วย PyInstaller เมื่อ Desktop Editor และ Core Modules พร้อมใช้งาน
- **การทดสอบกับ Redmi Watch 5 Lite:** ปัจจุบันอยู่ในโหมด Research เท่านั้น ห้ามส่งไฟล์ที่ยังไม่ผ่านการยืนยันไปยังนาฬิกาจริง

---

## 8. ปัญหาที่พบบ่อย (Troubleshooting)

1. **PowerShell ไม่อนุญาตให้รัน `Activate.ps1`:**
   - รันคำสั่ง `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` หรือเรียกใช้งานตรงผ่าน `.\.venv\Scripts\python.exe`
2. **คำสั่ง `py` ไม่พบในระบบ:**
   - ใช้คำสั่ง `python` แทน และตรวจสอบว่า Python 3.11+ อยู่ใน `PATH` แล้ว
3. **Git Push ไม่สำเร็จ:**
   - ตรวจสอบสิทธิ์เข้าถึง Repository `saridpol6-cpu/RedmiWatchface` และตรวจสอบว่าทำ `git fetch origin` และ `git pull --ff-only` แล้วก่อน Push
