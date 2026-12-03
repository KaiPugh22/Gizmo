#pragma once
#include <stdint.h>

// SWD line protocol, bit-banged. Debug port (DP) and access port (AP) reads and writes,
// plus memory access through the AHB-AP. ARM IHI 0031 is the definition; docs/handoff.md
// says which parts of it this implements and which it skips.

enum SwdAck { SWD_OK = 1, SWD_WAIT = 2, SWD_FAULT = 4, SWD_NOREPLY = 7 };

void swdBegin();                              // drive the pins, park the bus idle
void swdPark();                               // release all three pins to high-Z
void swdLineReset();                          // 56 clocks high, then idle
bool swdConnect(uint32_t *idcode);            // reset, JTAG-to-SWD, read IDCODE, power up
uint8_t swdDpRead(uint8_t addr, uint32_t *v);
uint8_t swdDpWrite(uint8_t addr, uint32_t v);
uint8_t swdApRead(uint8_t addr, uint32_t *v);
uint8_t swdApWrite(uint8_t addr, uint32_t v);
void swdSelectAp(uint8_t apsel, uint8_t bank); // DP SELECT: which AP, which register bank
bool swdMemRead(uint32_t addr, uint32_t *v);
bool swdMemWrite(uint32_t addr, uint32_t v);
bool swdMemWriteBlock(uint32_t addr, const uint32_t *w, uint32_t n); // TAR auto-increment
bool swdMemReadBlock(uint32_t addr, uint32_t *w, uint32_t n);
const char *swdAckName(uint8_t ack);
