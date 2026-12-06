#pragma once
#include <stdint.h>

// nRF52840 specifics: who the chip says it is, whether the debug port is locked, and
// writing flash through the NVMC. Register addresses are from nRF52840 PS v1.11
// (FICR 4.2, NVMC 4.4) and the CTRL-AP section; docs/handoff.md lists them.

struct NrfInfo {
  uint32_t part, variant, package, ramKb, flashKb, pageSize, pages;
  bool unlocked;
};

bool nrfIdentify(NrfInfo *out);
bool nrfApProtectOpen();          // true if the debug port is already unlocked
bool nrfRecover();                // CTRL-AP ERASEALL: wipes the chip and clears APPROTECT
bool nrfEraseAll();               // NVMC ERASEALL
bool nrfErasePage(uint32_t addr);
bool nrfWritePage(uint32_t addr, const uint32_t *words, uint32_t n);
bool nrfWriteUicr(uint32_t addr, const uint32_t *words, uint32_t n);
bool nrfSoftReset();
