# The bootloader hex

`feather_nrf52840_express_bootloader-0.9.2_s140_6.1.1.hex`
from [Adafruit_nRF52_Bootloader 0.9.2](https://github.com/adafruit/Adafruit_nRF52_Bootloader/releases/tag/0.9.2)
(19 July 2024), sha256 `11ba9cde8701d8f2bd5bb26ea11d1d304a0260a0e1474bd1ebec97dd04cf4640`.

**Why this one.** `software/firmware/bc_eye/boards/bc_eye.json` pins the application to SoftDevice
**S140 6.1.1** (`sd_fwid 0x00B6`, linker script `nrf52840_s140_v6.ld`). A bootloader
carrying a different SoftDevice would leave the application linked against a protocol
stack that is not there. 0.9.2 is the newest release that still ships `s140_6.1.1`.

**Why the Feather variant.** That same file declares USB IDs `0x239A/0x8029` and
`0x239A/0x0029` — Adafruit's application and bootloader PIDs for the Feather nRF52840
Express. The board definition was derived from it, so this is the variant it already
expects. The LED and button pins baked into the bootloader do not match BC-EYE, which
costs the bootloader's own status LED and nothing else: USB MSC and DFU do not use them.

**Verified layout** (checked against the hex, not assumed):

| region | address | size | what |
|---|---|---|---|
| MBR | `00000000`–`00000AFF` | 2.8 kB | master boot record, page 0 |
| SoftDevice | `00001000`–`00025DE7` | 151 kB | S140 6.1.1, pages 1–37 |
| bootloader | `000F4000`–`000FBEBF` | 32 kB | pages 244–251 |
| MBR params | `000FD800`–`000FD857` | 88 B | page 253 |
| UICR | `10001014`–`1000101B` | 8 B | `BOOTLOADERADDR = 000F4000`, `NRFFW[1] = 000FE000` |

186,376 bytes across 48 pages, no bad checksums, and **no page is revisited** — which is
the one assumption `src/main.cpp`'s streamer makes. It also carries one type-03 record
(an x86 start-address record, meaningless on ARM); the streamer ignores it, as it should.
