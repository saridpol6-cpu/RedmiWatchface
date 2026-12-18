# คู่มือการใช้งาน (USER GUIDE) — REDMI WATCH FACE STUDIO

ปรับปรุงล่าสุด: 2026-12-18 11:48 (Asia/Bangkok, UTC+7)

คู่มือฉบับนี้อธิบายการใช้งาน **REDMI WATCH FACE STUDIO** บน Windows สำหรับออกแบบ แก้ไข จำลอง และตรวจสอบโปรเจกต์หน้าปัดสำหรับ **Xiaomi Redmi Watch 5 Lite** (410 × 502 พิกเซล)

---

## 1. การเปิดใช้งานโปรแกรม

เปิด PowerShell ในโฟลเดอร์โครงการ แล้วเลือกเปิดตามรูปแบบที่ต้องการ:

```powershell
# เปิดด้วยเทมเพลตเริ่มต้น (Starter Digital 410x502)
.\.venv\Scripts\python.exe -m app.main

# เปิดหน้าปัดแบบเข็ม (Analog Sport 410x502)
.\.venv\Scripts\python.exe -m app.main templates\analog_sport_410x502.rwfs

# เปิดหน้าปัดว่างขนาด 410x502
.\.venv\Scripts\python.exe -m app.main --blank
```

---

## 2. ส่วนประกอบของหน้าจอหลัก

1. **แถบซ้าย (Components · Align · Simulation):**
   - **Components:** ลากองค์ประกอบไปวางบน Canvas หรือดับเบิลคลิกเพื่อเพิ่มกลางหน้าจอ
   - **Align / Distribute:** จัดแนวชิดขอบ/กึ่งกลาง หรือกระจายระยะห่างแนวนอน/แนวตั้ง (เมื่อเลือกตั้งแต่ 3 ชิ้นขึ้นไป)
   - **Simulation:** ทดลองปรับเวลา แบตเตอรี่ จำนวนก้าว แคลอรี่ และอัตราการเต้นหัวใจ เพื่อดูผลลัพธ์แบบเรียลไทม์
2. **พื้นที่กลาง (Canvas 410 × 502):**
   - สลับออกแบบระหว่าง **หน้าปัดหลัก (Active)** และ **AOD (Always-On)** ได้ทันที
   - เปิด/ปิด **Grid**, **Snap** และกรอบ **Safe Area** (`16px`)
   - ใช้ `Ctrl + Scroll` เพื่อซูมเข้า-ออก หรือใช้ปุ่มลูกศรเลื่อนตำแหน่ง (`1px`, กด `Shift + ลูกศร` เลื่อน `10px`)
3. **แถบขวา (Properties & Layers):**
   - **Properties:** แก้ไขพิกัด ขนาด สี ความโปร่งใส การหมุน ฟอนต์ รูปภาพ และรูปแบบ Data Binding (หากไม่เลือกเลเยอร์ จะแสดงการตั้งค่าโปรเจกต์และ AOD)
   - **Layers:** เลื่อนลำดับชั้นขึ้น-ลง (`▲` / `▼`), ติ๊กซ่อน/แสดง, ทำสำเนา (`Ctrl + D`) หรือลบ (`Del`)
4. **แถบล่าง (Assets & Diagnostics):**
   - **Assets:** นำเข้ารูปภาพ PNG/JPEG/BMP ฝังลงในโปรเจกต์ `.rwfs`
   - **Diagnostics:** ตรวจคำเตือนอัตโนมัติ เช่น เลเยอร์หลุดขอบ Safe Area และอัตราพิกเซลสว่างของ AOD (`<= 15%`) ดับเบิลคลิกเพื่อกระโดดไปยังเลเยอร์ที่มีปัญหา

---

## 3. การจัดการไฟล์โปรเจกต์ `.rwfs` และภาพตัวอย่าง

- **บันทึกโปรเจกต์:** `File → บันทึก (Ctrl + S)` / `บันทึกเป็น… (Ctrl + Shift + S)`
- **นำเข้าฟอนต์:** `File → นำเข้าฟอนต์ TTF/OTF…` (ฝังเข้าโปรเจกต์เป็น Base64 Data URI)
- **ส่งออกภาพตัวอย่าง PNG:** `Preview → ส่งออก PNG ความละเอียด 410×502…`
- **Autosave:** บันทึกสำรองอัตโนมัติทุก 60 วินาทีไว้ที่ `%LOCALAPPDATA%\RedmiWatchFaceStudio\autosave` โดยไม่เขียนทับไฟล์งานต้นฉบับ

---

## 4. การตรวจสอบและส่งออกไฟล์ Binary (Phase 1 & Phase 3 Experimental)

- **ตรวจสอบไฟล์ `.bin` / `.face` แบบ Read-only:** ใช้เมนู **Compile → ตรวจสอบไฟล์ .bin / .face แบบ Read-only…** หรือคำสั่ง:
  ```powershell
  .\.venv\Scripts\python.exe -m compiler.parser path\to\watchface.face
  ```
- **ส่งออก Container `5A A5 34 12` (Experimental):** ใช้เมนู **Compile → ส่งออก Container 5A A5 34 12 (.bin/.face) [Experimental]…**
  > **คำเตือน:** ปัจจุบันโครงสร้าง Container ผ่านการทวนสอบแล้ว แต่สตรีมบีบอัดพิกเซล (`0x43 0x08`) ยังอยู่ในสถานะ Experimental และยังไม่ได้ทดสอบแฟลชลง Redmi Watch 5 Lite จริง จึง **ห้ามนำไฟล์ Experimental ไปแฟลชลงนาฬิกาจริง**

---

## 5. คีย์ลัดที่สำคัญ

| คีย์ลัด | คำสั่ง |
| :--- | :--- |
| `Ctrl + N` / `Ctrl + O` / `Ctrl + S` | สร้างใหม่จากเทมเพลต / เปิด / บันทึก |
| `Ctrl + Z` / `Ctrl + Y` | เลิกทำ (Undo) / ทำซ้ำ (Redo) |
| `Ctrl + D` / `Del` | ทำสำเนาเลเยอร์ / ลบเลเยอร์ที่เลือก |
| `ลูกศร` / `Shift + ลูกศร` | ขยับเลเยอร์ `1px` / `10px` |
| `Ctrl + +` / `Ctrl + -` / `Ctrl + 0` | ซูมเข้า / ซูมออก / ซูม `100%` |
| `F5` | ตรวจสอบ Diagnostics ใหม่ |
