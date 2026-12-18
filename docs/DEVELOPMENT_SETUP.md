# คู่มือการเตรียมเครื่องสำหรับพัฒนา (DEVELOPMENT SETUP)

ปรับปรุงล่าสุด: 2026-12-18 13:39 (Asia/Bangkok, UTC+7)

คู่มือนี้อธิบายการเตรียมเครื่อง Windows 10/11 ตั้งแต่เริ่มต้นจนสามารถ Clone, ติดตั้ง Dependencies, เปิดใช้งานโปรแกรม **REDMI WATCH FACE STUDIO** และรันชุดทดสอบได้ทันที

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
pip install -e ".[ui,dev]"
```

> **หมายเหตุ:** โครงการใช้ `PySide6-Essentials` (QtCore/QtGui/QtWidgets) เพื่อให้ติดตั้งรวดเร็วโดยไม่ต้องดาวน์โหลด QtWebEngine ขนาดใหญ่ หากต้องการรันเฉพาะโมดูล Headless (ไม่ใช้ GUI) สามารถติดตั้งด้วย `pip install -e ".[dev]"` ได้เช่นกัน

---

## 4. การตั้งค่า Environment Variables

คัดลอกไฟล์ `.env.example` เป็น `.env` (เฉพาะเครื่องของคุณ ห้าม commit `.env` ขึ้น GitHub):

```powershell
Copy-Item .env.example .env
```

ค่าที่รองรับ:
- `RWFS_LOG_LEVEL=INFO`
- `RWFS_INSTALLER_MODE=research`
- `RWFS_AUTOSAVE_SEC=60` (ระยะเวลา Autosave เป็นวินาที ค่าเริ่มต้น 60 วินาที ไปยัง `%LOCALAPPDATA%\RedmiWatchFaceStudio\autosave`)
- `RWFS_SAMPLE_DIR=device_dumps` (โฟลเดอร์เก็บไฟล์ `.bin` ส่วนตัวสำหรับวิเคราะห์แบบ read-only ซึ่งถูก ignore ใน `.gitignore`)

---

## 5. การรันโปรแกรม Desktop Editor (Phase 2 MVP)

ดับเบิลคลิก `run_studio.bat` หรือรันผ่าน PowerShell:

```powershell
.\run_studio.bat
# หรือเรียกผ่าน Python โดยตรง
.\.venv\Scripts\python.exe -m app.main
```

ตัวเลือกเพิ่มเติม:
```powershell
# เปิดหน้าปัดว่างขนาด 410x502 แทนเทมเพลตเริ่มต้น
.\.venv\Scripts\python.exe -m app.main --blank

# เปิดไฟล์โปรเจกต์ .rwfs ที่มีอยู่
.\.venv\Scripts\python.exe -m app.main templates\default_digital_410x502.rwfs
```

---

## 6. การรันชุดทดสอบและตรวจสอบโค้ด (Tests & Lint)

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pytest
```

สำหรับการทดสอบ UI แบบไร้หน้าจอ (เหมือนบน GitHub Actions CI):
```powershell
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m pytest
```

---

## 7. การใช้งานเครื่องมือ Binary Inspection CLI (Phase 1 Prototype)

สามารถตรวจสอบไฟล์ `.bin` แบบ Read-only ได้ทั้งจากเมนู **Compile → ตรวจสอบไฟล์ .bin แบบ Read-only…** ในโปรแกรม หรือผ่าน CLI:

```powershell
.\.venv\Scripts\python.exe -m compiler.parser path\to\sample.bin
```

---

## 8. การ Build Windows Executable และการเชื่อมต่ออุปกรณ์จริง

- **Windows Executable (Phase 5):** จะรองรับการ Build ด้วย PyInstaller เมื่อการเชื่อมต่อทุกโมดูลเสร็จสมบูรณ์
- **การทดสอบกับ Redmi Watch 5 Lite:** ปัจจุบันอยู่ในโหมด Research เท่านั้น โปรแกรม Desktop Editor ทำงานได้เต็มรูปแบบโดยไม่ต้องเชื่อมต่อ Bluetooth และห้ามส่งไฟล์ที่ยังไม่ผ่านการยืนยันไปยังนาฬิกาจริง

---

## 9. ปัญหาที่พบบ่อย (Troubleshooting)

1. **PowerShell ไม่อนุญาตให้รัน `Activate.ps1`:**
   - รันคำสั่ง `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` หรือเรียกใช้งานตรงผ่าน `.\.venv\Scripts\python.exe`
2. **ดาวน์โหลด `PySide6-Essentials` ขาดช่วงบนเครือข่ายช้า:**
   - รัน `.\.venv\Scripts\python.exe -m pip install --no-cache-dir -e ".[ui,dev]"`
3. **Git Push ไม่สำเร็จ:**
   - ตรวจสอบสิทธิ์เข้าถึง Repository `saridpol6-cpu/RedmiWatchface` และทำ `git fetch origin` และ `git pull --ff-only` ก่อน Push
