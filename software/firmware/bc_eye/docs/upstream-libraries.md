# Upstream libraries: what was swapped in, what was not, and what it cost

Written 2026-11-20, when four hand-written drivers were checked against what exists
upstream. Two were replaced, two could not be. The rationale lives here rather than in
code comments, so the drivers read as drivers.

The short version:

| Part | Was | Is now |
| --- | --- | --- |
| PCA9685 | ours, from the data sheet | **Adafruit_PWMServoDriver 3.0.3**, with three things kept |
| servos on nRF pins (the wing fans, 2026-12-14) | - | **the core's `HardwarePWM`** (`lib/pin_servo`), one module per servo; not its `Servo` library (see below) |
| LSM6DS3TR-C | ours, from the data sheet | **Adafruit_LSM6DS 4.7.4**, with the units kept |
| FFT | ours, radix-2 | **CMSIS-DSP `arm_rfft_fast_f32`** on the board, ours on the host |
| ADS1299 | ours, from SBAS499C | **unchanged** - nothing exists to swap to |
| 2.9" four-colour panel | GxEPD2's 213c class, resized | **unchanged** - upstream has no 128x296 four-colour class |

What it cost, measured:

| build | flash before | flash after | RAM before | RAM after |
| --- | --- | --- | --- | --- |
| `bc_eye` (bench) | 141,620 | 274,888 | 196,028 | 197,248 |
| `bc_eye_worn` | 120,976 | 253,748 | 195,848 | 197,068 |

Flash went up by about 130 kB, nearly all of it CMSIS-DSP, and still sits at a third of
the 815 kB available. RAM went up by 1.2 kB and is the number to watch: it was already at
82% before any of this, and the BLE stack has to come out of what is left.

---

## PCA9685 - swapped, with the boot order kept

`Adafruit_PWMServoDriver` now does the register work: `setPWMFreq()` (which sleeps the
oscillator before writing the prescaler, as the part requires), `setPWM()`, `getPWM()`,
`setOutputMode()`.

Three things stayed in `lib/pca9685`, because that library has none of them and
netlist §3 asks for all three:

1. **The nine-clock bus clear.** Raw pin bashing before the bus is claimed, for an I2C
   slave holding SDA low mid-byte. Has to run before `Wire.begin()`.
2. **The general-call software reset** - byte `0x06` to address `0x00`, which resets every
   PCA9685 on the bus. Adafruit's `reset()` is the MODE1 RESTART bit, a different thing.
3. **The full-off read-back.** Every one of the sixteen channels is written full-off and
   read back before OE is ever released, because a write that silently failed there means
   a servo twitching the moment the outputs go live. `getPWM(ch, true)` returns the whole
   16-bit OFF register including the full-off bit, so the check survives the swap intact.

The per-channel phase shift - `on = channel * 311 % 4096`, so sixteen pulses do not rise
on the same count - is policy, not part, and stays ours.

**What got worse.** `pca9685_last_error()` used to return Wire's `endTransmission()` code.
Adafruit goes through Adafruit_BusIO, which reports pass or fail and not why, so the error
is now `0` or `0xFE` meaning "the transfer failed and the code is not available". The boot
log line that printed an I2C error number is that much less useful.

Also: `begin()` sets 1000 Hz before we set 50 Hz, so the prescaler is written twice at
boot, and it `new`s an `Adafruit_I2CDevice`. One small permanent allocation at boot, which
is the library's own behaviour, and `lib/pca9685` now does the same for the driver object
because the address arrives with the config.

## LSM6DS3TR-C - swapped, with the units kept

`Adafruit_LSM6DS3TRC::begin_I2C()` checks WHO_AM_I, resets the part and sets the block
data update bit, which is what our own `begin()` was doing by hand. Register
auto-increment is the part's default and the library relies on it.

The configuration is still this board's: 52 Hz on both, +/-2 g, +/-250 dps (the part's
+/-245), accelerometer data-ready on INT1. The INT1 *pin* stays ours - `pinMode()` before
anything else, because whoever configures the pin last wins.

**Do not use `readAcceleration()` or `readGyroscope()`.** They are the library's
Arduino-compatibility shim and they hard-code the scale for +/-4 g and +/-2000 dps
regardless of the range actually configured. At our ranges they would report acceleration
2x too large and rotation 8x too large - and 8x on the rotation gate is the difference
between rejecting a head turn and rejecting every blink. `lsm6ds3_read()` calls
`getEvent()`, which does honour the configured range, and then takes the raw counts from
the public `rawAccX` / `rawGyroX` members and applies the data sheet's scale factors
itself. One 14-byte transfer, exact counts, no round trip through m/s^2 and rad/s.

## The FFT - CMSIS-DSP on the board, ours on the host

`real_fft()` is new: a real-input forward transform, which is all `welch_psd()` ever
wanted. On the board it is `arm_rfft_fast_f32` from the prebuilt
`libarm_cortexM4lf_math.a` that ships inside `framework-cmsis` - nothing to fetch,
nothing to compile, and the linker takes only what is used. Everywhere else it falls back
to the portable radix-2 `fft()`, which is unchanged and still what `test/host` compiles.

Selected by `-DCROWN_DSP_CMSIS` in `platformio.ini`, along with the include and library
paths. **To back it out, delete those four flags** - nothing else changes, and the
portable path is still there.

**What this costs, and the one thing done about it.** `crown_dsp` depending on nothing but
the C standard library is what lets `test/host` compile the same translation units for a
Mac and diff them against SciPy. That is no longer true of the FFT: the board now runs
code the host diff never sees. Since `check_dsp.py` is the only test this pipeline has
until the board is in hand, that is a real loss and worth naming rather than burying.

What was done about it: the library itself is Arm's and tested, so the part that could
plausibly be wrong is *our* unpacking of its output, which packs X[0] and X[N/2] into the
first complex sample. So `unpack_rfft()` is compiled in both builds, CMSIS or not, and
`test/host/fft_check.cpp` takes the portable FFT as reference, packs its result the way
CMSIS documents, unpacks it, and requires bin-for-bin equality at 64, 128 and 256 - the
three sizes the pipeline asks for. It passes exactly, zero error. Run it with
`make check` in `test/host`.

What remains unverified is whether CMSIS really packs the way its documentation and source
say. Both say the same thing - `stage_rfft_f32()` carries the comment "pack first and last
sample of the frequency domain together" - but the first spectrum off the real board
should still be compared against a recording through the laptop pipeline before any of it
is believed.

Flash is the sore point: about 124 kB. The prebuilt library's table object carries the
twiddle and bit-reversal tables for every transform size from 32 to 4096, and the linker
cannot take half an object. Compiling the handful of CMSIS sources from `framework-cmsis`
directly, with `ARM_DSP_CONFIG_TABLES` and only the `ARM_TABLE_*` entries for 64, 128 and
256, would cut most of it. Not done: flash is at a third of capacity and the prebuilt
library needs no build plumbing at all.

---

## ADS1299 - nothing to swap to

Searched: the PlatformIO registry, the Arduino library list, GitHub, and Espressif's
component registry. What exists:

- **`openbci/OpenBCI_32bit_Library`** - the only ADS1299 result in the PlatformIO
  registry. It is the Cyton's application firmware for a PIC32MX250F128B, not a driver,
  and its start-up is specifically what `lib/ads1299` documents not doing: `delay(50)`
  before the reset where the data sheet wants VCAP1 above 1.1 V, which with the crown's
  100 uF is seconds.
- **`carlos-lorenzo/ads1299`** - an ESP-IDF component. Wrong framework; it is built on
  ESP-IDF's SPI master driver.
- **OpenBCI's `ADS1299.zip`** on SourceForge - an Arduino Due sketch library, unmaintained.
- **HackEEG** - an Arduino Due shield's firmware with a Python client.

None of them is an Arduino library for an nRF52, and none does the three things
`lib/ads1299` exists to do: wait for VCAP1, keep a tSDECODE gap after every register byte,
and read back every register it writes. It stays ours.

## The e-ink panel - upstream still has no class for it

`lib/GxEPD2_290c_FPC7519` is Jean-Marc Zingg's `GxEPD2_213c_GDEY0213F51` resized from
128x250 to 128x296 (see `../CREDITS.md`). Checked against GxEPD2's current master, 1.6.9 -
seven releases past the 1.6.2 this project pins - by listing `src/epd4c`. The four-colour
classes there are:

```
GxEPD2_154c_GDEM0154F51H   GxEPD2_213c_GDEY0213F51   GxEPD2_266c_GDEY0266F51H
GxEPD2_290c_GDEY029F51H    GxEPD2_300c               GxEPD2_350c_GDEM035F51
GxEPD2_397c_GDEM0397F81    GxEPD2_420c_GDEY0420F51   GxEPD2_437c
GxEPD2_579c_GDEY0579F51    GxEPD2_750c_GDEM075F52    GxEPD2_1160c_GDEY116F51
```

The 2.9 inch one, `GxEPD2_290c_GDEY029F51H`, is a **different panel**: 168x384 on a
JD79667. There is still nothing upstream for a 128x296 four-colour on the JD79661 family,
so the resized 213c remains the right base. An Arduino forum thread from February 2025
reports the same conclusion and the same fix.

Worth revisiting if GxEPD2 ever adds `GxEPD2_290c_GDEY029F51` without the `H`.

---

## Servos on nRF pins - the core's HardwarePWM, not its Servo library (2026-12-14)

The two wing fans moved off U22 onto `P0.02`/`P0.03` (J18 pins 9 and 10). `lib/pin_servo` is a thin layer over the
Adafruit nRF52 core's `HardwarePWM` class: one PWM module per fan, the /16 prescaler and a top of 20000, so 50 Hz in
1 us steps.

**Why not the core's `Servo` library.** It was the first version, and the review of 2026-12-14 found it unsafe for
two servos at once. `Servo::attach()` puts every servo on one module it already owns, and `HardwarePWM::addPin()` /
`removePin()` on a running module disable it, zero that channel's word (no polarity bit: a constant high), re-enable
and restart it. So each fan stage, which starts the two fans 30 ms apart, would hold the second fan's signal high
for up to a frame (an over-long pulse, past its end into the cam slot's hard stop) and cut the first fan's pulse
short; releasing them did the same in reverse. So here each fan gets its own module, its pin goes on in `begin()`
while that module is still disabled, and it never comes off.

Two other things stay ours:
- **The angle map.** The board's servos use 500..2400 us (`SERVO_MIN_US`/`SERVO_MAX_US`), the same map as
  `lib/pca9685`, so an angle is the same pulse on either driver.
- **The off state.** Limp after a move writes a word of 0 (constant low from the next period on, so the last pulse is
  never cut short) and leaves the module running. The hard kill, a brownout reinit and a dead rail disable the module
  at once; the pin goes back to its GPIO latch, which is low. A high pin into a servo whose rail is down feeds that
  servo through its signal wire, so a pin that is not pulsing is always driven low.

What got better: 1 us steps against U22's 4.9 us.
