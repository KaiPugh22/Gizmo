#include <Arduino.h>
#include "nrf52.h"
#include "swd.h"

static const uint32_t FICR = 0x10000000;
static const uint32_t NVMC = 0x4001E000;
static const uint32_t NVMC_READY    = NVMC + 0x400;
static const uint32_t NVMC_CONFIG   = NVMC + 0x504;
static const uint32_t NVMC_ERASEPG  = NVMC + 0x508;
static const uint32_t NVMC_ERASEALL = NVMC + 0x50C;
static const uint32_t NVMC_ERASEUICR= NVMC + 0x514;

// CTRL-AP is AP 1 on the nRF52. It answers even when APPROTECT has shut the AHB-AP,
// which is the only way back from a locked chip.
static const uint8_t CTRLAP = 1;
static const uint8_t CTRLAP_RESET = 0x00, CTRLAP_ERASEALL = 0x04;
static const uint8_t CTRLAP_ERASEALLSTATUS = 0x08, CTRLAP_APPROTECTSTATUS = 0x0C;

static bool waitReady(uint32_t ms = 2000) {
  uint32_t t0 = millis();
  while (millis() - t0 < ms) {
    uint32_t r;
    if (swdMemRead(NVMC_READY, &r) && (r & 1)) return true;
  }
  return false;
}
static bool config(uint32_t mode) {            // 0 read-only, 1 write, 2 erase
  if (!swdMemWrite(NVMC_CONFIG, mode)) return false;
  return waitReady();
}

bool nrfApProtectOpen() {
  swdSelectAp(CTRLAP, 0);
  uint32_t v;
  bool ok = swdApRead(CTRLAP_APPROTECTSTATUS, &v) == SWD_OK;
  swdSelectAp(0, 0);
  return ok && (v & 1);                        // bit 0 set means NOT protected
}

bool nrfRecover() {
  swdSelectAp(CTRLAP, 0);
  if (swdApWrite(CTRLAP_ERASEALL, 1) != SWD_OK) { swdSelectAp(0, 0); return false; }
  bool done = false;
  for (int i = 0; i < 300 && !done; i++) {
    uint32_t s;
    if (swdApRead(CTRLAP_ERASEALLSTATUS, &s) == SWD_OK && (s & 1) == 0) done = true;
    else delay(10);
  }
  swdApWrite(CTRLAP_RESET, 1);
  swdApWrite(CTRLAP_RESET, 0);
  swdSelectAp(0, 0);
  delay(100);
  uint32_t id;
  return done && swdConnect(&id);
}

bool nrfIdentify(NrfInfo *o) {
  o->unlocked = nrfApProtectOpen();
  if (!o->unlocked) return false;              // nothing else is readable while locked
  bool ok = true;
  ok &= swdMemRead(FICR + 0x100, &o->part);
  ok &= swdMemRead(FICR + 0x104, &o->variant);
  ok &= swdMemRead(FICR + 0x108, &o->package);
  ok &= swdMemRead(FICR + 0x10C, &o->ramKb);
  ok &= swdMemRead(FICR + 0x110, &o->flashKb);
  ok &= swdMemRead(FICR + 0x010, &o->pageSize);
  ok &= swdMemRead(FICR + 0x014, &o->pages);
  return ok;
}

bool nrfEraseAll() {
  if (!config(2)) return false;
  if (!swdMemWrite(NVMC_ERASEALL, 1)) return false;
  if (!waitReady(30000)) return false;
  return config(0);
}
bool nrfErasePage(uint32_t addr) {
  if (!config(2)) return false;
  if (!swdMemWrite(NVMC_ERASEPG, addr)) return false;
  if (!waitReady(5000)) return false;
  return config(0);
}

bool nrfWritePage(uint32_t addr, const uint32_t *w, uint32_t n) {
  if (!config(1)) return false;
  if (!swdMemWriteBlock(addr, w, n)) return false;
  if (!waitReady()) return false;
  return config(0);
}

// UICR has its own erase and does not take effect until the chip resets.
bool nrfWriteUicr(uint32_t addr, const uint32_t *w, uint32_t n) {
  if (!config(2)) return false;
  if (!swdMemWrite(NVMC_ERASEUICR, 1)) return false;
  if (!waitReady(5000)) return false;
  if (!config(1)) return false;
  for (uint32_t i = 0; i < n; i++) {
    if (w[i] == 0xFFFFFFFF) continue;          // leave erased words alone
    if (!swdMemWrite(addr + i * 4, w[i])) return false;
    if (!waitReady()) return false;
  }
  return config(0);
}

bool nrfSoftReset() {
  swdSelectAp(CTRLAP, 0);
  bool ok = swdApWrite(CTRLAP_RESET, 1) == SWD_OK;
  ok &= swdApWrite(CTRLAP_RESET, 0) == SWD_OK;
  swdSelectAp(0, 0);
  return ok;
}
