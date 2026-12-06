# SWD flasher

An ESP32-S3 that writes the first image to a blank nRF52840 over SWD, because BC-EYE's
HJ-840 module ships with no bootloader and so cannot be reached over USB.

**Start at [docs/handoff.md](docs/handoff.md)** — wiring, the flashing order, and why this
exists rather than OpenOCD.

```bash
pio run -t upload          # flash the ESP32-S3
pio device monitor         # the port marked UART, then press i
python3 software/utilities/send_hex.py /dev/cu.usbserial-XXXX bootloader.hex
```

Needed once per BC-EYE board. After that `software/firmware/bc_eye` uploads over USB on `J1`.
