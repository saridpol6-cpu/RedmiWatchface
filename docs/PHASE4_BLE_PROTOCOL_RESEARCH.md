# รายงานวิจัยโปรโตคอล BLE Phase 4 (Xiaomi HyperOS / Protobuf Wearables)

ปรับปรุงล่าสุด: 2026-12-19 11:22 (Asia/Bangkok, UTC+7)

> **สถานะความปลอดภัย:** โมดูลทั้งหมดใน Phase 4 ยังคงล็อกอยู่ใน **Research Mode** (`protocol_verified=False`, `pairing_supported=False`, `can_transfer=False`) ห้ามข้ามการยืนยันตัวตน ห้าม hardcode กุญแจ/Token และยังไม่มีการส่งคำสั่งเขียนหรือแฟลชไฟล์ลงนาฬิกาจริง

---

## 1. ข้อมูลอุปกรณ์และ GATT ที่ตรวจพบจริง (Observed — Read-only)

- **รุ่นเป้าหมาย:** Xiaomi Redmi Watch 5 Lite (`M2352W1`, Firmware `v5.2.154` — เจ้าของเครื่องยืนยันจาก *Settings → About*)
- **ผลสแกน BLE Read-only บนเครื่องพัฒนา (2026-12-19, ไม่บันทึก MAC Address):**
  - Bluetooth SIG Company ID: `0x038F` (Xiaomi Inc.)
  - GAP Device Name (`0x2A00`): ตอบกลับ `';)'` บนตัว candidate ที่เชื่อมต่อได้ *(ยังต้องยืนยันซ้ำว่าเป็นตัวนาฬิกาหรืออุปกรณ์ HyperOS อื่นใกล้เคียง)*
  - **ไม่พบ** Standard Device Information Service (`0x180A`) และ Battery Service (`0x180F`)

### GATT Services & Characteristics ที่พบ

| Service UUID | Characteristic UUID | Properties | บทบาท (อ้างอิงเอกสารสาธารณะ) | สถานะ |
| :--- | :--- | :--- | :--- | :---: |
| `00001800-...` | `00002a00`, `2a01`, `2aa6`, `2b88` | `read` / `indicate` | Generic Access Profile (GAP) | **Observed** |
| `00001801-...` | `00002a05`, `2b3a`, `2b29`, `2b2a` | `read` / `write` / `indicate` | Generic Attribute Profile (GATT) | **Observed** |
| `0000fdaa-...` | `00000007-09da-4bed-9652-f507366fcfc5` | `notify`, `write`, `write-without-response` | Xiaomi Protobuf Wearable Service (primary RX/TX candidate) | **Observed / Unverified on watch** |
| `0000fdaa-...` | `00000009-09da-4bed-9652-f507366fcfc5` | `notify`, `write`, `write-without-response` | Xiaomi Protobuf Wearable Service (secondary channel) | **Observed / Unverified on watch** |
| `0000fcc0-...` | `00000001-09da-4bed-9652-f507366fcfc5` | `write`, `write-without-response` | Xiaomi Custom File/Transfer Service (MiDrop/Interconnect/Data) | **Observed / Unverified on watch** |
| `0000fcc0-...` | `00000002-09da-4bed-9652-f507366fcfc5` | `notify` | Xiaomi Custom File/Transfer Notify | **Observed / Unverified on watch** |
| `e73e0001-ef1b-4e74-8291-2e4f3164f3b5` | `e73e0002-ef1b-4e74-8291-2e4f3164f3b5` | `read` | Vendor-specific unknown | **Observed** |

---

## 2. สรุปสถาปัตยกรรม Xiaomi Protobuf BLE (จากแหล่งข้อมูลสาธารณะ)

1. **การยืนยันตัวตน (Pairing / Authentication):**
   - นาฬิการุ่นใหม่ในตระกูล Xiaomi Protobuf (เช่น Watch/Band ที่ผูกกับ Mi Fitness `com.xiaomi.wearable`) ใช้ **Binding Key / Auth Token เฉพาะคู่เครื่อง** ร่วมกับ Nonce และ Session Key ที่ตกลงกันระหว่าง Handshake
   - โครงการนี้ **ไม่รองรับการข้ามระบบ Auth** และ **ไม่เก็บหรือ hardcode กุญแจส่วนตัว** ใน Repository
2. **Transport Framing & Protobuf Payloads:**
   - คำสั่งควบคุมและเมทาดาต้าการส่งหน้าปัดถูกเข้ารหัสเป็น **Protocol Buffers** ภายใน Packet Frame ที่มี Sequence / Flags / ACK และการแบ่ง Chunk ตาม MTU
   - สำหรับการใช้งาน Offline Research ในเครื่อง โครงการได้สร้าง:
     - `installer/protobuf_wire.py` — Pure-Python Protobuf wire encoder/decoder (`varint`, `length-delimited`, `fixed32`)
     - `installer/protocol.py` — Research frame envelope (`encode_research_frame` / `decode_research_frame` พร้อม CRC32), `WatchFaceTransferState` state machine, `chunk_payload` และ `build_transfer_plan` (Dry-run เท่านั้น)

---

## 3. สิ่งที่ยังไม่ยืนยัน (`NOT VERIFIED`)

- Wire format ของ Packet Header จริงบน `M2352W1` (`v5.2.154`) ระหว่าง Mi Fitness กับนาฬิกา
- Schema `.proto` จริงสำหรับ Watch Face Upload (`init`, `chunk`, `commit`, `checksum`, `error codes`)
- ขั้นตอนการเข้ารหัส Session หลัง Authentication (ต้องใช้เครื่องและสิทธิ์ของผู้ใช้เองเท่านั้น)
- ความเข้ากันได้ของไฟล์ `.bin` จาก Phase 3 Compiler บนฮาร์ดแวร์ `M2352W1` (`v5.2.154`)
