// Console for the SWD flasher. One letter per job, and an Intel HEX streamer that
// programs the nRF52840's flash a page at a time with read-back on every page.
//
// Wiring and the flashing order: docs/handoff.md. Pins: src/pins.h.

#include <Arduino.h>
#include "swd.h"
#include "nrf52.h"
#include "pins.h"

static const uint32_t PAGE = 4096;
static const uint32_t FLASH_TOP = 0x00100000;        // 1 MB on the nRF52840
static const uint32_t UICR_BASE = 0x10001000;

static uint32_t pageBuf[PAGE / 4];
static uint32_t pageAddr = 0xFFFFFFFF;               // address of the page in pageBuf
static bool     pageDirty = false;
static uint8_t  written[FLASH_TOP / PAGE / 8];       // one bit per flash page
static uint32_t nWords = 0, nPages = 0, nErrors = 0;
static bool     programming = false;

static void banner() {
  Serial.println();
  Serial.println(F("BC-EYE SWD flasher"));
  const char *model = ESP.getChipModel();
  Serial.printf("host %s rev %d\n", model, ESP.getChipRevision());
  // A WROVER or any -R2/-R8 part wires its PSRAM to GPIO 16 and 17, so those pins are
  // not ours to use on that silicon. Cheap to check, confusing to debug. src/pins.h.
  if ((strstr(model, "R2") || strstr(model, "R8")) &&
      (PIN_SWDIO == 16 || PIN_SWCLK == 16 || PIN_NRST == 16 ||
       PIN_SWDIO == 17 || PIN_SWCLK == 17 || PIN_NRST == 17))
    Serial.println(F("WARNING: this part has embedded PSRAM on GPIO 16/17. Move those pins."));
  Serial.printf("SWDIO=GPIO%d (J18.3)  SWCLK=GPIO%d (J18.4)  nRESET=GPIO%d (J18.5)\n",
                PIN_SWDIO, PIN_SWCLK, PIN_NRST);
  Serial.println(F("J18 pin 2 to ESP GND. BC-EYE powers itself from J1 - do not wire J18 pin 1."));
  Serial.println(F("  i  identify      u  unlock (CTRL-AP ERASEALL, wipes the chip)"));
  Serial.println(F("  e  erase all     p  program: then stream an Intel HEX file"));
  Serial.println(F("  r  reset         d <hex addr>  dump 8 words"));
  Serial.println(F("  w  wire check (do this first if identify says no reply)"));
  Serial.println(F("  h  halt the core and dump pc/lr/sp      g  resume"));
  Serial.println(F("  m <addr> <val>  write one word"));
  Serial.println();
}

static bool connect() {
  uint32_t id;
  bool ok = swdConnect(&id);
  if (!ok) {
    Serial.println(F("no reply - retrying with nRESET held low"));
    pinMode(PIN_NRST, OUTPUT);
    digitalWrite(PIN_NRST, LOW);
    delay(20);
    ok = swdConnect(&id);
    pinMode(PIN_NRST, INPUT);        // release it; the debug port stays powered
    delay(10);
  }
  if (!ok) {
    Serial.println(F("still nothing. SWDIO and SWCLK swapped is the usual cause, then"));
    Serial.println(F("J18 pin 2 not grounded to the ESP, then BC-EYE not powered from J1."));
    return false;
  }
  Serial.printf("IDCODE %08X", id);
  if (id == 0x2BA01477) Serial.println(F("  (Cortex-M4 debug port, as expected)"));
  else Serial.println(F("  (unexpected - nRF52 should read 2BA01477)"));
  return true;
}

static void identify() {
  if (!connect()) return;
  NrfInfo n;
  if (!nrfIdentify(&n)) {
    if (!n.unlocked) {
      Serial.println(F("APPROTECT is ON: the debug port is locked and flash is unreadable."));
      Serial.println(F("'u' clears it, which erases the chip. That is the only way back."));
    } else Serial.println(F("FICR read failed."));
    return;
  }
  Serial.printf("part nRF%05X variant %c%c%c%c package %04X\n", n.part,
                (char)(n.variant >> 24), (char)(n.variant >> 16),
                (char)(n.variant >> 8), (char)n.variant, n.package & 0xFFFF);
  Serial.printf("flash %u kB in %u pages of %u B, RAM %u kB, APPROTECT open\n",
                n.flashKb, n.pages, n.pageSize, n.ramKb);
  uint32_t w[4];
  if (swdMemReadBlock(0x0, w, 4))
    Serial.printf("flash[0..3] %08X %08X %08X %08X%s\n", w[0], w[1], w[2], w[3],
                  (w[0] == 0xFFFFFFFF && w[1] == 0xFFFFFFFF) ? "  (blank)" : "");
}

static bool pageSeen(uint32_t a) { uint32_t i = a / PAGE; return written[i >> 3] & (1 << (i & 7)); }
static void markPage(uint32_t a) { uint32_t i = a / PAGE; written[i >> 3] |= (1 << (i & 7)); }

static bool flushPage() {
  if (!pageDirty) return true;
  bool uicr = pageAddr >= UICR_BASE;
  bool ok;
  if (uicr) {
    ok = nrfWriteUicr(pageAddr, pageBuf, PAGE / 4);
  } else {
    if (pageSeen(pageAddr)) {
      Serial.printf("\nERROR: page %06X written twice. This streamer needs the hex in\n", pageAddr);
      Serial.println(F("address order within a page. Re-run with a sorted hex."));
      nErrors++; pageDirty = false; return false;
    }
    ok = nrfErasePage(pageAddr) && nrfWritePage(pageAddr, pageBuf, PAGE / 4);
    if (ok) {
      static uint32_t back[PAGE / 4];
      if (swdMemReadBlock(pageAddr, back, PAGE / 4)) {
        for (uint32_t i = 0; i < PAGE / 4; i++)
          if (back[i] != pageBuf[i]) {
            Serial.printf("\nVERIFY FAIL at %06X: wrote %08X read %08X\n",
                          pageAddr + i * 4, pageBuf[i], back[i]);
            ok = false; break;
          }
      } else ok = false;
    }
    markPage(pageAddr);
  }
  if (!ok) { Serial.printf("\nwrite failed at %06X\n", pageAddr); nErrors++; }
  else { nPages++; Serial.print('.'); }
  pageDirty = false;
  return ok;
}

static void putByte(uint32_t addr, uint8_t b) {
  uint32_t pa = addr & ~(PAGE - 1);
  if (pa != pageAddr) {
    flushPage();
    pageAddr = pa;
    memset(pageBuf, 0xFF, PAGE);
  }
  ((uint8_t *)pageBuf)[addr - pageAddr] = b;
  pageDirty = true;
  nWords++;
}

// Intel HEX: :LLAAAATT<data>CC. Types 00 data, 01 EOF, 04 upper 16 address bits.
static uint32_t hexBase = 0;
static int hx(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  return -1;
}
static void hexLine(char *s) {
  if (s[0] != ':') return;
  uint8_t b[300]; int n = 0, sum = 0;
  for (char *p = s + 1; p[0] && p[1] && n < (int)sizeof b; p += 2) {
    int h = hx(p[0]), l = hx(p[1]);
    if (h < 0 || l < 0) break;
    b[n++] = (h << 4) | l;
  }
  if (n < 5) return;
  for (int i = 0; i < n; i++) sum += b[i];
  if (sum & 0xFF) { Serial.println(F("\nchecksum error")); nErrors++; return; }
  uint8_t len = b[0], type = b[3];
  uint32_t off = ((uint32_t)b[1] << 8) | b[2];
  // 04 is an extended LINEAR address (upper 16 bits); 02 is an extended SEGMENT address,
  // which is the segment shifted left by 4. The nordicnrf52 builds emit 02, the Adafruit
  // bootloader hex emits 04, so both have to work. docs/handoff.md.
  if (type == 0x04) { hexBase = (((uint32_t)b[4] << 8) | b[5]) << 16; return; }
  if (type == 0x02) { hexBase = (((uint32_t)b[4] << 8) | b[5]) << 4;  return; }
  if (type == 0x01) {
    flushPage();
    Serial.printf("\ndone: %u bytes, %u pages, %u errors\n", nWords, nPages, nErrors);
    if (!nErrors) {
      Serial.println(F("Reset the board and plug J1 into USB - it should mount as a drive."));
      nrfSoftReset();
    }
    programming = false;
    return;
  }
  if (type != 0x00) return;
  for (uint8_t i = 0; i < len; i++) putByte(hexBase + off + i, b[4 + i]);
}

void setup() {
  // A page flush (erase, write, read back) takes over 100 ms, and hex records keep
  // arriving the whole time. The stock 256-byte RX buffer overflows after about five of
  // them, which shows up as checksum errors and a short write. docs/handoff.md.
  Serial.setRxBufferSize(8192);
  Serial.begin(115200);
  delay(300);
  swdPark();        // never drive the target before a command asks for it
  banner();
}

static char line[600];
static size_t li = 0;

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c != '\n' && li < sizeof line - 1) { line[li++] = c; continue; }
    line[li] = 0; li = 0;
    if (programming) {
      hexLine(line);
      Serial.write('>');            // one ack per record; the host paces itself on these
      continue;
    }
    switch (line[0]) {
      case 'i': identify(); break;
      case 'u':
        if (!connect()) break;
        Serial.println(F("CTRL-AP ERASEALL - this wipes flash and UICR."));
        Serial.println(nrfRecover() ? F("unlocked") : F("recover failed"));
        break;
      case 'e':
        if (!connect()) break;
        Serial.println(nrfEraseAll() ? F("flash erased") : F("erase failed"));
        break;
      case 'p':
        if (!connect()) break;
        if (!nrfApProtectOpen()) { Serial.println(F("locked - run 'u' first")); break; }
        // Halt the core first. Whatever is executing - the bootloader, or an application
        // in a reset loop - can drive NVMC and read flash underneath us, and that is what
        // made this fail at the same word every time while a healthy, idle application
        // had let it through. Every real programmer halts before it writes.
        // docs/handoff.md, "Halt before programming".
        swdMemWrite(0xE000EDF0, 0xA05F0003);   // DBGKEY | C_HALT | C_DEBUGEN
        {
          uint32_t st = 0;
          for (int i = 0; i < 200; i++) {
            if (swdMemRead(0xE000EDF0, &st) && (st & (1u << 17))) break;
            delay(1);
          }
          Serial.println((st & (1u << 17)) ? F("core halted for programming")
                                           : F("WARNING: could not halt - writes may not stick"));
        }
        memset(written, 0, sizeof written);
        nWords = nPages = nErrors = 0; hexBase = 0;
        pageAddr = 0xFFFFFFFF; pageDirty = false;
        programming = true;
        Serial.println(F("send the hex now (software/utilities/send_hex.py), one dot per page"));
        break;
      // Wire check, before blaming the protocol. The nRF52840 holds SWDIO up internally
      // whenever it is powered, so a pulled-DOWN read that still comes back high proves
      // the wire, the ground and the target's power all at once. docs/handoff.md.
      case 'w': {
        swdPark();
        pinMode(PIN_SWDIO, INPUT_PULLDOWN); delay(5);
        const int dio = digitalRead(PIN_SWDIO);
        pinMode(PIN_SWCLK, INPUT_PULLDOWN); delay(5);
        const int clk = digitalRead(PIN_SWCLK);
        pinMode(PIN_NRST, INPUT_PULLDOWN);  delay(5);
        const int rst = digitalRead(PIN_NRST);
        swdPark();
        Serial.printf("wires (pulled down, so high = something else drives it):\n"
                      "  SWDIO GPIO%d -> J18.3 : %s\n"
                      "  SWCLK GPIO%d -> J18.4 : %s\n"
                      "  nRST  GPIO%d -> J18.5 : %s\n",
                      PIN_SWDIO, dio ? "HIGH - target is pulling it up" : "low",
                      PIN_SWCLK, clk ? "HIGH" : "low - expected, no pull-up on this pin",
                      PIN_NRST, rst ? "HIGH" : "low");
        if (dio)
          Serial.println(F("SWDIO is held high: that wire and the ground are good, and the target\n"
                           "has SOME VDD. It cannot tell real power on J1 from the trickle the\n"
                           "target gets through these very pins - check that D1 is lit."));
        else
          Serial.println(F("SWDIO is NOT held high. One of: wrong hole on J18 (pin 3 is the\n"
                           "2nd from the right in the row nearest the board edge), J18 pin 2\n"
                           "not grounded to the ESP, or no power on J1."));
        break;
      }
      // Halt the core and dump its registers. The ARMv7-M debug block lives in ordinary
      // memory, so the AHB-AP reaches it: DHCSR halts, then DCRSR selects a register and
      // DCRDR returns it. Feed the pc to addr2line to find out where it stopped.
      // ARM DDI 0403, "Debug Core Register" registers. docs/handoff.md.
      case 'h': {
        if (!connect()) break;
        const uint32_t DHCSR = 0xE000EDF0, DCRSR = 0xE000EDF4, DCRDR = 0xE000EDF8;
        swdMemWrite(DHCSR, 0xA05F0003);          // DBGKEY | C_HALT | C_DEBUGEN
        uint32_t st = 0;
        for (int i = 0; i < 200; i++) {
          if (swdMemRead(DHCSR, &st) && (st & (1u << 17))) break;   // S_HALT
          delay(1);
        }
        if (!(st & (1u << 17))) { Serial.printf("halt failed, DHCSR %08X\n", st); break; }
        uint32_t v[17];
        for (int r = 0; r <= 16; r++) {
          swdMemWrite(DCRSR, (uint32_t)r);
          uint32_t rs = 0;
          for (int i = 0; i < 200; i++) {
            if (swdMemRead(DHCSR, &rs) && (rs & (1u << 16))) break;  // S_REGRDY
            delay(1);
          }
          if (!swdMemRead(DCRDR, &v[r])) v[r] = 0xDEADBEEF;
        }
        Serial.printf("halted  pc %08X  lr %08X  sp %08X  xpsr %08X\n", v[15], v[14], v[13], v[16]);
        Serial.printf("  r0 %08X r1 %08X r2 %08X r3 %08X r4 %08X r5 %08X\n",
                      v[0], v[1], v[2], v[3], v[4], v[5]);
        // xPSR bits 8:0 are the exception number: 0 means thread mode, 3 a HardFault.
        Serial.printf("  exception number %lu (0 = thread mode, 3 = HardFault)\n",
                      (unsigned long)(v[16] & 0x1FF));
        uint32_t stack[8];
        if (swdMemReadBlock(v[13] & ~3u, stack, 8)) {
          Serial.printf("  stack at sp:");
          for (int i = 0; i < 8; i++) Serial.printf(" %08X", stack[i]);
          Serial.println();
        }
        break;
      }
      // Let it run again, and hand the debug block back.
      case 'g': {
        if (!connect()) break;
        swdMemWrite(0xE000EDF0, 0xA05F0001);     // clear C_HALT, keep C_DEBUGEN
        swdMemWrite(0xE000EDF0, 0xA05F0000);     // release the debug block
        Serial.println(F("resumed"));
        break;
      }
      // Write one 32-bit word: "m <hex addr> <hex value>". For poking peripheral registers
      // while the core is halted, which is how a driver's state can be tested without
      // rebuilding its firmware. docs/handoff.md.
      case 'm': {
        if (!connect()) break;
        char *end = nullptr;
        const uint32_t a = strtoul(line + 1, &end, 16) & ~3u;
        const uint32_t v = strtoul(end, nullptr, 16);
        uint32_t before = 0;
        swdMemRead(a, &before);
        if (swdMemWrite(a, v)) {
          uint32_t after = 0;
          swdMemRead(a, &after);
          Serial.printf("%08X: %08X -> %08X (read back %08X)\n", a, before, v, after);
        } else {
          Serial.println(F("write failed"));
        }
        break;
      }
      case 'r':
        if (connect()) Serial.println(nrfSoftReset() ? F("reset") : F("reset failed"));
        break;
      case 'd': {
        if (!connect()) break;
        uint32_t a = strtoul(line + 1, nullptr, 16) & ~3u, w[8];
        if (swdMemReadBlock(a, w, 8)) {
          Serial.printf("%08X:", a);
          for (int i = 0; i < 8; i++) Serial.printf(" %08X", w[i]);
          Serial.println();
        } else Serial.println(F("read failed"));
        break;
      }
      // Opening the monitor after the board has booted shows an empty screen, because
      // the banner only prints at startup. Enter brings it back.
      case 0:
      default: banner();
    }
    // Hand the bus back between commands, so a target that is powered down afterwards is
    // not left being fed through its ESD diodes.
    if (!programming) swdPark();
  }
}
