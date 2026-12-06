#include <Arduino.h>
#include "swd.h"
#include "pins.h"

// Half a clock period. digitalWrite on the S3 is already about a microsecond, which puts
// this near 300 kHz - fast enough that a 50 kB bootloader lands in seconds, and slow
// enough to survive loose jumper wires. Lean on purpose; docs/handoff.md.
static inline void half() { delayMicroseconds(1); }

static inline void clkLow()  { digitalWrite(PIN_SWCLK, LOW);  half(); }
static inline void clkHigh() { digitalWrite(PIN_SWCLK, HIGH); half(); }
static inline void dioOut()  { pinMode(PIN_SWDIO, OUTPUT); }
static inline void dioIn()   { pinMode(PIN_SWDIO, INPUT_PULLUP); }

static void wr(uint32_t v, int n) {            // LSB first, host drives
  for (int i = 0; i < n; i++) {
    digitalWrite(PIN_SWDIO, (v >> i) & 1);
    clkLow(); clkHigh();
  }
}
static uint32_t rd(int n) {                    // LSB first, target drives on falling edge
  uint32_t v = 0;
  for (int i = 0; i < n; i++) {
    clkLow();
    if (digitalRead(PIN_SWDIO)) v |= (1UL << i);
    clkHigh();
  }
  return v;
}
static void turn() { clkLow(); clkHigh(); }    // one turnaround cycle
static int par(uint32_t v) { int p = 0; while (v) { p ^= (v & 1); v >>= 1; } return p; }

void swdBegin() {
  pinMode(PIN_SWCLK, OUTPUT);
  pinMode(PIN_NRST, INPUT);                    // released; only driven when asked
  dioOut();
  digitalWrite(PIN_SWCLK, HIGH);
  digitalWrite(PIN_SWDIO, HIGH);
}

// Released, not driven. A driven pin on an unpowered target forward-biases the nRF's ESD
// clamp from that pin to its VDD and partly powers the chip through diodes that are not a
// power path - the "it lights up with only the ESP connected" failure. docs/handoff.md.
void swdPark() {
  pinMode(PIN_SWCLK, INPUT);
  pinMode(PIN_SWDIO, INPUT);
  pinMode(PIN_NRST, INPUT);
}

void swdLineReset() {
  dioOut(); digitalWrite(PIN_SWDIO, HIGH);
  for (int i = 0; i < 56; i++) { clkLow(); clkHigh(); }
  digitalWrite(PIN_SWDIO, LOW);
  for (int i = 0; i < 4; i++) { clkLow(); clkHigh(); }
}

// Start=1, APnDP, RnW, A2, A3, parity, Stop=0, Park=1 - in that order on the wire.
static uint8_t req(bool ap, bool read, uint8_t a) {
  uint8_t a2 = (a >> 2) & 1, a3 = (a >> 3) & 1;
  uint8_t p = (ap ^ read ^ a2 ^ a3) & 1;
  return 0x81 | (ap << 1) | (read << 2) | (a2 << 3) | (a3 << 4) | (p << 5);
}

static uint8_t xfer(bool ap, bool read, uint8_t a, uint32_t *v) {
  for (int attempt = 0; attempt < 64; attempt++) {
    dioOut();
    wr(req(ap, read, a), 8);
    dioIn();
    turn();
    uint8_t ack = rd(3);
    if (ack == SWD_OK) {
      if (read) {
        uint32_t d = rd(32);
        int p = rd(1);
        turn();
        dioOut(); digitalWrite(PIN_SWDIO, LOW);
        if (par(d) != p) return SWD_FAULT;
        *v = d;
      } else {
        turn();
        dioOut();
        wr(*v, 32);
        wr(par(*v), 1);
      }
      // eight idle clocks so the target can retire the access
      dioOut(); digitalWrite(PIN_SWDIO, LOW);
      for (int i = 0; i < 8; i++) { clkLow(); clkHigh(); }
      return SWD_OK;
    }
    turn();
    dioOut(); digitalWrite(PIN_SWDIO, LOW);
    for (int i = 0; i < 8; i++) { clkLow(); clkHigh(); }
    if (ack == SWD_WAIT) continue;             // target busy: the spec says retry
    return ack ? ack : SWD_NOREPLY;
  }
  return SWD_WAIT;
}

uint8_t swdDpRead(uint8_t a, uint32_t *v)  { return xfer(false, true,  a, v); }
uint8_t swdDpWrite(uint8_t a, uint32_t v)  { return xfer(false, false, a, &v); }
uint8_t swdApWrite(uint8_t a, uint32_t v)  { return xfer(true,  false, a, &v); }

// AP reads are pipelined: the value for this access arrives on the next one, so take it
// from RDBUFF. ARM IHI 0031, "Posted reads".
uint8_t swdApRead(uint8_t a, uint32_t *v) {
  uint32_t t;
  uint8_t ack = xfer(true, true, a, &t);
  if (ack != SWD_OK) return ack;
  return swdDpRead(0xC, v);
}

void swdSelectAp(uint8_t apsel, uint8_t bank) {
  swdDpWrite(0x8, ((uint32_t)apsel << 24) | ((bank & 0xF) << 4));
}

bool swdConnect(uint32_t *idcode) {
  swdBegin();
  swdLineReset();
  dioOut(); wr(0xE79E, 16);                    // JTAG-to-SWD switch
  swdLineReset();
  if (swdDpRead(0x0, idcode) != SWD_OK) return false;
  swdDpWrite(0x0, 0x1E);                       // ABORT: clear any sticky error
  swdSelectAp(0, 0);
  swdDpWrite(0x4, 0x50000000);                 // CSYSPWRUPREQ | CDBGPWRUPREQ
  for (int i = 0; i < 200; i++) {
    uint32_t s;
    if (swdDpRead(0x4, &s) == SWD_OK && (s & 0xF0000000) == 0xF0000000) {
      // AHB-AP CSW: 32-bit accesses, privileged, auto-increment off for now
      swdSelectAp(0, 0);
      swdApWrite(0x00, 0x23000052);
      return true;
    }
    delay(1);
  }
  return false;
}

bool swdMemRead(uint32_t addr, uint32_t *v) {
  swdSelectAp(0, 0);
  if (swdApWrite(0x04, addr) != SWD_OK) return false;   // TAR
  return swdApRead(0x0C, v) == SWD_OK;                  // DRW
}
bool swdMemWrite(uint32_t addr, uint32_t v) {
  swdSelectAp(0, 0);
  if (swdApWrite(0x04, addr) != SWD_OK) return false;
  return swdApWrite(0x0C, v) == SWD_OK;
}

// CSW bit 4 turns on TAR auto-increment, which stops us resending the address for every
// word. It only increments within a 1 kB window, so the caller is split on that boundary.
static bool blockSetup(uint32_t addr, bool inc) {
  swdSelectAp(0, 0);
  if (swdApWrite(0x00, inc ? 0x23000052 : 0x23000042) != SWD_OK) return false;
  return swdApWrite(0x04, addr) == SWD_OK;
}
bool swdMemWriteBlock(uint32_t addr, const uint32_t *w, uint32_t n) {
  while (n) {
    uint32_t room = (0x400 - (addr & 0x3FF)) / 4, k = n < room ? n : room;
    if (!blockSetup(addr, true)) return false;
    for (uint32_t i = 0; i < k; i++)
      if (swdApWrite(0x0C, w[i]) != SWD_OK) return false;
    addr += k * 4; w += k; n -= k;
  }
  return true;
}
bool swdMemReadBlock(uint32_t addr, uint32_t *w, uint32_t n) {
  while (n) {
    uint32_t room = (0x400 - (addr & 0x3FF)) / 4, k = n < room ? n : room;
    if (!blockSetup(addr, true)) return false;
    // Each DRW read posts a read at the current TAR and advances it, and swdApRead
    // collects that value from RDBUFF - so a plain loop walks the window in order.
    for (uint32_t i = 0; i < k; i++)
      if (swdApRead(0x0C, &w[i]) != SWD_OK) return false;
    addr += k * 4; w += k; n -= k;
  }
  return true;
}
const char *swdAckName(uint8_t a) {
  switch (a) { case SWD_OK: return "OK"; case SWD_WAIT: return "WAIT";
    case SWD_FAULT: return "FAULT"; default: return "no reply"; }
}
