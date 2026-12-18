# ข้อกำหนดโครงสร้างไฟล์ Binary (BINARY FORMAT SPECIFICATION — DRAFT / RESEARCH)

ปรับปรุงล่าสุด: 2026-12-18 08:05 (Asia/Bangkok, UTC+7)

> **คำเตือนสำคัญ:** เอกสารฉบับนี้ยังอยู่ในสถานะ **Draft / Research** ยัง **ไม่ได้รับการยืนยันจากไฟล์ `.bin` ของ Redmi Watch 5 Lite จริง** ห้ามใช้สเปกนี้เพื่อแฟลชไฟล์ลงนาฬิกาจริงจนกว่าจะผ่านการตรวจสอบใน `docs/BINARY_RESEARCH_CHECKLIST.md` ครบถ้วน

---

## 1. สถานะการวิจัยปัจจุบัน

- จากการค้นหาข้อมูลสาธารณะ (2026-12-18):
  - ไม่พบ Repository สาธารณะ `small2cats/xiaomi-watchface-toolkit` บน GitHub
  - ข้อมูลสาธารณะระบุว่า **Xiaomi Redmi Watch 5 Lite** ใช้ **Xiaomi HyperOS (RTOS/NuttX)** หน้าจอ AMOLED **410 × 502** พิกเซล และมี Device Type ที่ชุมชนรายงานคือ `3652`
  - ไฟล์หน้าปัดตระกูล Xiaomi RTOS/HyperOS หลายรุ่นใช้ Container แบบ `.bin` ที่มี Magic Header (เช่น `5A A5 34 12` ในบางตระกูล OTA/Watchface Header), ส่วน Metadata/Layout, ตาราง Resource Pointer, ข้อมูลภาพ/ฟอนต์ที่บีบอัด และค่าตรวจสอบความถูกต้อง (Adler-32 หรือ CRC32)

## 2. โครงสร้างที่รองรับใน Binary Parser Prototype (Phase 1)

เพื่อให้ระบบทดสอบและเครื่องมือวิเคราะห์เริ่มทำงานได้จริงโดยไม่สมมติสเปกที่ยังไม่ยืนยัน `compiler/parser.py` แบ่งการตรวจวิเคราะห์ออกเป็น 2 ระดับ:

### ระดับ A: Raw Inspection (ใช้กับไฟล์ `.bin` ใดก็ได้)
- อ่านขนาดไฟล์ทั้งหมด (bytes)
- อ่าน 16 ไบต์แรก (Hex Preview) และตรวจจับ Signature ที่รู้จัก:
  - `5A A5 34 12` (`xiaomi_rtos_candidate` — รอยืนยันกับ Redmi Watch 5 Lite)
  - `52 57 46 53` (`RWFS` — Synthetic Research Fixture Container ของโครงการนี้สำหรับทดสอบ Parser เท่านั้น ไม่ใช่ไฟล์สำหรับแฟลชนาฬิกาจริง)
  - อื่น ๆ (`unknown` — แสดงผลเป็น Unrecognized เพื่อให้วิจัยต่อ)
- คำนวณ `Adler-32`, `CRC32` และ `SHA-256` ของไฟล์ทั้งหมด
- ตรวจหา Embedded Magic ภายในไฟล์ (เช่น PNG signature `\x89PNG\r\n\x1a\n`, JSON object เบื้องต้น, หรือข้อความ ASCII ที่อ่านได้) เพื่อช่วย Reverse Engineering

### ระดับ B: Research Fixture Container (`RWFS` Magic — สำหรับ Automated Test Harness เท่านั้น)
โครงสร้างแบบ Little-Endian ที่ใช้ทดสอบกลไก Parser, Resource Pointer Validation และ Adler-32 Checksum ใน Phase 1:

| Offset | Size (Bytes) | Type | Field | คำอธิบาย |
| :---: | :---: | :--- | :--- | :--- |
| `0x00` | 4 | `bytes` | `magic` | `b"RWFS"` (`52 57 46 53`) — ระบุว่าเป็น Research Fixture |
| `0x04` | 2 | `uint16` | `format_version` | เวอร์ชันโครงสร้างวิจัย (ปัจจุบัน `1`) |
| `0x06` | 2 | `uint16` | `device_type` | รหัสอุปกรณ์เป้าหมาย (เช่น `3652`) |
| `0x08` | 2 | `uint16` | `screen_width` | ความกว้างหน้าจอ (เช่น `410`) |
| `0x0A` | 2 | `uint16` | `screen_height` | ความสูงหน้าจอ (เช่น `502`) |
| `0x0C` | 4 | `uint32` | `resource_count` | จำนวนรายการใน Resource Table |
| `0x10` | 4 | `uint32` | `payload_adler32` | ค่า Adler-32 ของข้อมูลหลัง Header (`offset 0x18` เป็นต้นไป) |
| `0x14` | 4 | `uint32` | `flags` | บิตสถานะ (เช่น bit 0 = มี AOD resource) |

ตามด้วย **Resource Table** จำนวน `resource_count` รายการ (รายการละ 16 ไบต์):

| Offset | Size (Bytes) | Type | Field | คำอธิบาย |
| :---: | :---: | :--- | :--- | :--- |
| `+0x00` | 4 | `uint32` | `resource_id` | หมายเลข Resource |
| `+0x04` | 2 | `uint16` | `resource_type` | `1`=Metadata, `2`=Image, `3`=Font, `4`=AOD |
| `+0x06` | 2 | `uint16` | `compression` | `0`=None, `1`=zlib (วิจัย) |
| `+0x08` | 4 | `uint32` | `offset` | ตำแหน่งเริ่มต้นของ Payload จากต้นไฟล์ |
| `+0x0C` | 4 | `uint32` | `length` | ขนาดของ Payload (bytes) |

---

## 3. สิ่งที่ต้องอัปเดตเมื่อได้รับไฟล์ `.bin` จริงของ Redmi Watch 5 Lite

1. เพิ่ม Section "Native Redmi Watch 5 Lite Container Layout (Verified)" พร้อมตาราง Offset จริง
2. เพิ่ม Parser profile สำหรับ Native Format โดยไม่ทำลาย Research Fixture Tests เดิม
3. ระบุขีดจำกัดขนาด Flash, Alignment และ Compression ที่ยืนยันแล้ว
