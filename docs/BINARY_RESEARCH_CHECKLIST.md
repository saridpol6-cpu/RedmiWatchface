# รายการตรวจสอบงานวิจัยโครงสร้าง Binary (BINARY RESEARCH CHECKLIST)

ปรับปรุงล่าสุด: 2026-12-19 15:25 (Asia/Bangkok, UTC+7)

เอกสารนี้ใช้ติดตามสถานะการวิเคราะห์โครงสร้างไฟล์ `.bin` / `.face` ของ **Xiaomi Redmi Watch 5 Lite** อย่างเป็นระบบ

---

## 1. การตรวจสอบแหล่งข้อมูลสาธารณะและใบอนุญาต

- [x] ค้นหาเอกสารสาธารณะของ `small2cats/xiaomi-watchface-toolkit` (ไม่พบ Repository สาธารณะดังกล่าว ณ วันที่ 2026-12-18)
- [x] รวบรวมไฟล์อ้างอิงจริงของ Redmi Watch 5 Lite ไว้ใน `device_dumps/` ภายในเครื่อง (ไม่ Commit ขึ้น GitHub):
  - `device_dumps/CleanFace.face` (159,108 ไบต์)
  - `device_dumps/CleanFaceKms.face` (724,424 ไบต์)

## 2. การวิเคราะห์โครงสร้าง Container และ Header

- [x] ยืนยัน Magic Bytes ของไฟล์ Redmi Watch 5 Lite: `5A A5 34 12` (`0x1234A55A` LE)
- [x] ระบุขนาด File Header (`172` ไบต์) และ Byte Order (Little-Endian สำหรับ Container, Big-Endian สำหรับหัวเฟรมภาพ)
- [x] ระบุตำแหน่ง Watchface ID (`0x0028`, 64B), Watchface Name (`0x0068`, 64B) และ `preview_offset` (`0x0020`)
- [ ] ยืนยัน Checksum ของ Container (หากมีในส่วนท้ายหรือโปรโตคอลส่งไฟล์)

## 3. การวิเคราะห์ Resource Table และ Screen Descriptors

- [x] ระบุโครงสร้าง Screen Header (`0x00AC`), Widget Layout Table (`0x0100`, รายการละ 16 ไบต์) และพิกัด `(x, y)` บนจอ 410 × 502
- [x] ระบุโครงสร้าง Image Array Header (`0x28`, `width`, `height`, `frame_count`, `frame_sizes`)
- [x] ระบุโครงสร้าง Preview Block (`0x00000C28`, `244 × 298`, `data_size`)
- [ ] ยืนยันโครงสร้าง AOD Screen (`screen_count = 2`) จากไฟล์ตัวอย่างที่มี AOD

## 4. การวิเคราะห์ Image Encoding และ Compression

- [x] ระบุหัวเฟรมภาพ `43 08 20 00` + ตารางสี Palette (32-bit ต่อสี)
- [x] ยืนยันการจัดเรียงไบต์ทั้งไฟล์ `CleanFace.face` (47 regions) และ `CleanFaceKms.face` (56 regions): `0 gaps, 0 overlaps, 4-byte aligned`
- [x] ยืนยันตำแหน่งตาราง `0x03` Image Array (`0xC8 = count_0x03`, `0xCC = offset_0x03`) และกฎ `widget_count == count_0x02 + count_0x07`
- [x] ทดสอบเปิด **`CleanFace.bin`** (`device_dumps/CleanFace.face`) บน **Redmi Watch 5 Lite (`M2352W1`, `v5.2.154`)** ผ่าน Gadgetbridge: **เปิดติดแสดงผลจริง**
- [x] ทดสอบส่ง `Bento Health 410x502.bin` (Compiler รุ่นเก่า): **FAILED (รีบูท)** และ `RWFS_Probe1.bin` (`id/name` ใหม่): **FAILED (ค้างระหว่างอัปโหลด)**
- [x] ยืนยัน `426/426` เฟรม (`CleanFace` 80/80 + `CleanFaceKms` 346/346) ใช้ `102B` prefix `bd f7 00 8c ... fd 35` เดียวกันทั้งหมด และแยก Rosetta Stone เฟรม `pal=1` (`36×73`, `54×132`) พร้อมบล็อก `136-bit` repeat ได้แล้ว
- [x] ยืนยันและปิดงาน Codec `43 08 20 00` (`SiFli SF32LB523 eZip`, `compiler/ezip_codec.py`): ถอด `CleanFace.face` preview ออกเป็น PNG จริงได้ 100% และเข้ารหัสกลับด้วย `-chip sf52x` ผ่าน pixel-exact round-trip (`test_sifli_ezip_4308_round_trip_when_available`)
- [ ] ทดสอบเปิด **`ActivityTrack_Minimal_eZip.bin`** (`29 KB`) และ **`ActivityTrack_eZip.bin`** (`32 KB`) บน Redmi Watch 5 Lite จริงก่อนปลดล็อก `flash_ready=True`
- [ ] ทดสอบกับไฟล์อ้างอิงที่รู้พิกเซลต้นฉบับ (เช่น ภาพสีเดียว 4×4) เพื่อยืนยัน Encoder 100%

## 5. การทวนสอบ (Verification)

- [x] อัปเดต `compiler/parser.py` และ `compiler/verifier.py` ให้ Parse และตรวจความถูกต้องเชิงโครงสร้างของ `5A A5 34 12` ได้จริงบน `CleanFace.face` และ `CleanFaceKms.face`
- [x] พัฒนาโครงสร้าง Phase 3 (`compiler/compression.py`, `compiler/container.py`, `compiler/encoder.py`) พร้อม Round-trip Tests
- [ ] ทดสอบแฟลชไฟล์ `.bin` จาก Phase 3 Compiler ลงบน Redmi Watch 5 Lite จริง (ต้องผ่านการยืนยัน codec ภาพก่อน)
