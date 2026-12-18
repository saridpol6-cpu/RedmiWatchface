# ข้อกำหนดโครงสร้างไฟล์ Binary (BINARY FORMAT SPECIFICATION)

ปรับปรุงล่าสุด: 2026-12-18 10:45 (Asia/Bangkok, UTC+7)

> **สถานะปัจจุบัน:** โครงสร้าง Container (`5A A5 34 12` Header, Screen Header, Widget Table, Element Tables, Image Array Header และ Preview Block) **ได้รับการยืนยันจากไฟล์อ้างอิงจริงของ Redmi Watch 5 Lite (`CleanFace.face` และ `CleanFaceKms.face`) แล้ว**
>
> **ส่วนที่ยังไม่ยืนยัน:** อัลกอริทึมบีบอัดพิกเซลภายในบล็อก `0x43 0x08 0x20 0x00` (พบรูปแบบ Palette + Stream ที่มี Header 102 ไบต์ขึ้นต้นด้วย `bd f7 00 8c` และรหัส MSB-first ซึ่งยังไม่ตรงกับ `zlib` มาตรฐาน) และยัง **ไม่ได้ทดสอบแฟลชลงนาฬิกาจริง**

---

## 1. โครงสร้าง Xiaomi RTOS Container (`5A A5 34 12`) — จากการวิเคราะห์ `CleanFace.face` / `CleanFaceKms.face`

ทุกฟิลด์ตัวเลขใน Container ใช้ **Little-Endian** ยกเว้นส่วนหัวภายใน Image Frame (`0x43 0x08`) ที่ใช้ **Big-Endian**

### 1.1 File Header (`0x0000` – `0x00AC`, 172 ไบต์)

| Offset | Size | Type | Field | ค่าที่พบจริง (`CleanFace` / `CleanFaceKms`) |
| :---: | :---: | :--- | :--- | :--- |
| `0x0000` | 4 | `bytes` | `magic` | `5A A5 34 12` (`0x1234A55A` LE) |
| `0x0004` | 4 | `uint32` | `format_version` | `0x00010000` |
| `0x0008` | 8 | `bytes` | `reserved_0` | `0` |
| `0x0010` | 4 | `uint32` | `block_align_hint` | `0x00000800` (2048) |
| `0x0014` | 4 | `uint32` | `header_flags` | `0x00010000` |
| `0x0018` | 4 | `uint32` | `reserved_1` | `0` |
| `0x001C` | 4 | `uint32` | `screen_count` | `1` |
| `0x0020` | 4 | `uint32` | `preview_offset` | `0x00021B94` (CleanFace) / `0x000AB600` (CleanFaceKms) |
| `0x0024` | 4 | `uint32` | `reserved_2` | `0` |
| `0x0028` | 64 | `char[64]` | `watchface_id` | ASCII null-terminated (เช่น `"167210065"`) |
| `0x0068` | 64 | `char[64]` | `watchface_name` | ASCII null-terminated (เช่น `"CleanFace"`, `"CleanFaceKms"`) |
| `0x00A8` | 4 | `uint32` | `reserved_3` | `0` |

### 1.2 Screen Header (`0x00AC` – `0x0100`, 84 ไบต์)

| Offset | Size | Type | Field | คำอธิบาย |
| :---: | :---: | :--- | :--- | :--- |
| `0x00AC` | 4 | `uint32` | `screen_size` | ขนาดรวมถึงก่อน Preview (`0x21B94` / `0xAB600`) |
| `0x00B0` | 4 | `uint32` | `widget_count` | จำนวน Widget ทั้งหมด (`17` / `21`) |
| `0x00B4` | 4 | `uint32` | `widget_table_offset` | `0x0100` |
| `0x00B8` | 4 | `uint32` | `reserved` | `0` |
| `0x00BC` | 8 | `(uint32, uint32)` | `digit_table` | `(offset, count)` ของรายการประเภท `0x02` (`(0x210, 6)` / `(0x250, 8)`) |
| `0x00C4` | 8 | `(uint32, uint32)` | `image_elem_table` | `(offset, count)` |
| `0x00E4` | 8 | `(uint32, uint32)` | `value_table` | `(offset, count)` ของรายการประเภท `0x07` (`(0x2D0, 11)` / `(0x340, 13)`) |

### 1.3 Widget Layout Table (เริ่มต้นที่ `0x0100`, รายการละ 16 ไบต์)

แต่ละรายการประกอบด้วย `(index: uint32, reserved: uint32, descriptor_offset: uint32, entry_size: uint32 = 16)` โดยชี้ไปยัง **Widget Descriptor (16 ไบต์)**:
- `+0x00` (`uint32`): `element_id` (เช่น `0x02000000`, `0x07000000`)
- `+0x04` (`uint16, uint16`): `(x, y)` บนหน้าจอ 410 × 502 (เช่น `(109, 159)`, `(251, 159)`)
- `+0x08..+0x0F`: `0`

### 1.3.1 Data-Bound Widget Descriptors (`0x07` Table, จาก `CleanFace.face`)
แต่ละรายการในตาราง `0x07` ชี้ไปยัง Descriptor ขนาด 20–104 ไบต์ ซึ่งระบุรหัส Data Source และ Image Array ID (`0x030000xx`):
- `0x14011108` / `0x14011110` / `0x14011118`: เวลา (ชั่วโมง / นาที / วินาที)
- `0x10014108` และ `0x20004108`: แบตเตอรี่ (ตัวเลข และแถบระดับ 22 ขั้น `0..100`)
- `0x20001220`: วันในสัปดาห์ (7 เฟรม `0..6`)
- `0x10011218` / `0x11011210`: วันที่ / เดือน
- `0x10012108` / `0x10012308`: ข้อมูลสุขภาพ/กิจกรรม (เช่น Steps / Calories)

### 1.4 Image Array & Preview Block

- **Image Array Header (12 ไบต์):** `(format_byte=0x28, frame_count, header_len=12, 0, width_u16, height_u16, payload_size_u32)` ตามด้วย `frame_count × uint32` ขนาดของแต่ละเฟรม
- **Preview Block (อยู่ที่ `preview_offset`):**
  - 12 ไบต์: `(magic_flags=0x00000C28, width_u16=244, height_u16=298, data_size_u32)`
  - ตรวจสอบจากไฟล์จริง: `preview_offset + 12 + data_size == file_size` ตรงกันทั้งสองไฟล์ (`138132 + 12 + 20964 = 159108` และ `701952 + 12 + 22460 = 724424`)
- **ภายในแต่ละเฟรม / Preview Payload:**
  - `pixel_count` (`uint32` LE = `width * height`), `0` (`uint32`), `uint16(0)`, `chunk_len` (`uint16` BE)
  - ตามด้วยหัวเฟรม `43 08 20 00` + `width` (`uint16` BE) + `height` (`uint16` BE)
  - `palette_count` (`uint16` BE), `uint16(0)`, ตารางสี `palette_count × 4` ไบต์
  - `(height_u16 BE, 1_u16 BE, stream_offset_u32 BE)` และสตรีมพิกเซลบีบอัด *(ยังไม่ยืนยันอัลกอริทึมถอดรหัสสตรีม `bd f7 00 8c`)*

---

## 2. Research Fixture Container (`RWFS` Magic — สำหรับ Test Harness เท่านั้น)

ยังคงรูปแบบ `RWFS` (24-byte header + 16-byte resource entries + payload Adler-32) ไว้สำหรับทดสอบ Generic Parser/Verifier ใน Phase 1 และไม่ใช้แฟลชลงนาฬิกาจริง
