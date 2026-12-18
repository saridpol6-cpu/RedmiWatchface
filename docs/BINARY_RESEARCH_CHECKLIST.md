# รายการตรวจสอบงานวิจัยโครงสร้าง Binary (BINARY RESEARCH CHECKLIST)

ปรับปรุงล่าสุด: 2026-12-18 08:05 (Asia/Bangkok, UTC+7)

เอกสารนี้ใช้ติดตามสถานะการวิเคราะห์โครงสร้างไฟล์ `.bin` ของ **Xiaomi Redmi Watch 5 Lite** อย่างเป็นระบบ โดยห้ามสรุปว่าข้อใดผ่านจนกว่าจะมีหลักฐานจากไฟล์อ้างอิงที่ถูกต้องและการทดสอบจริง

---

## 1. การตรวจสอบแหล่งข้อมูลสาธารณะและใบอนุญาต

- [x] ค้นหาเอกสารสาธารณะของ `small2cats/xiaomi-watchface-toolkit`
  - **ผลการตรวจสอบ (2026-12-18):** ไม่พบ Repository สาธารณะ `github.com/small2cats/xiaomi-watchface-toolkit` จากการค้นหา (อาจถูกลบ เปลี่ยนชื่อ หรือเป็น private) — บันทึกไว้เพื่อไม่ให้โมเดลถัดไปสมมติว่ามีไฟล์ `FORMAT_SPEC.md` จากแหล่งดังกล่าว
- [x] สำรวจข้อมูลสาธารณะเกี่ยวกับสถาปัตยกรรม Xiaomi HyperOS/RTOS Watch Face (410 × 502, Device Type 3652, Protobuf BLE) โดยไม่คัดลอกโค้ด GPL-3.0
- [ ] รวบรวมไฟล์ `.bin` อ้างอิงของ Redmi Watch 5 Lite ที่ผู้ใช้มีสิทธิ์ใช้งานอย่างถูกต้อง (เก็บไว้ในโฟลเดอร์ `device_dumps/` ในเครื่องเท่านั้น ห้าม Commit ไฟล์ที่ไม่มีสิทธิ์เผยแพร่)

## 2. การวิเคราะห์โครงสร้าง Container และ Header

- [ ] ยืนยัน Magic Bytes ของไฟล์ `.bin` สำหรับ Redmi Watch 5 Lite (เช่น `5A A5 34 12` หรือ Magic อื่น)
- [ ] ระบุขนาด Header และ Byte Order (Little-Endian / Big-Endian)
- [ ] ระบุตำแหน่ง Version, Device Type (`3652`?), Flags, Payload Size
- [ ] ระบุตำแหน่งและอัลกอริทึม Checksum (Adler-32 / CRC32 / อื่น ๆ) และช่วงข้อมูลที่คำนวณ Checksum

## 3. การวิเคราะห์ Resource Table และ Screen Descriptors

- [ ] โครงสร้างตาราง Resource Pointers / Offsets / Lengths
- [ ] โครงสร้าง Layout Descriptor (JSON manifest ภายใน หรือ Binary widget descriptors)
- [ ] การอ้างอิง Preview Thumbnail และขนาดที่ Firmware ต้องการ
- [ ] การแยก Resource ของ Active Mode และ AOD Mode

## 4. การวิเคราะห์ Image Encoding และ Compression

- [ ] รูปแบบพิกเซลของภาพ (RGB565, ARGB8565, ARGB8888, Indexed Palette ฯลฯ)
- [ ] อัลกอริทึมบีบอัด (Uncompressed, RLE, LZ4, zlib หรือ proprietary)
- [ ] ข้อจำกัด Alignment (เช่น 4-byte / 16-byte / 32-byte alignment)
- [ ] ข้อจำกัดขนาด Flash และ RAM สูงสุดของหน้าปัด

## 5. การทวนสอบ (Verification)

- [x] สร้าง Binary Parser Prototype (`compiler/parser.py`) และ Verifier (`compiler/verifier.py`)
- [x] สร้าง Synthetic Binary Fixtures และรัน `pytest` ผ่าน 100%
- [ ] ทดสอบ Parse ไฟล์ `.bin` จริงของ Redmi Watch 5 Lite แบบ Read-only โดยไม่แก้ไฟล์ต้นฉบับ
- [ ] ทดสอบ Byte-for-byte Round-trip (`parse -> re-encode -> compare`) กับไฟล์อ้างอิงจริง (Phase 3)
