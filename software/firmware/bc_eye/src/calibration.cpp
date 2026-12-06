#include "calibration.h"

#include <Adafruit_LittleFS.h>
#include <InternalFileSystem.h>
#include <math.h>
#include <string.h>

#include <crown_log.h>

using namespace Adafruit_LittleFS_Namespace;

// One small file rather than a raw flash page. LittleFS is already in the core, it is
// wear-levelled, and a half-finished write leaves the previous contents intact - which
// matters because this is written over a serial link from a laptop that can be
// unplugged mid-sentence.
static const char *CAL_PATH = "/cal.bin";

// Stored with a magic and a checksum. Without them a blank or partly-erased page reads
// as a struct full of zeros, and zeros here are not neutral: a zero threshold fires
// constantly and a zero leak freezes the gaze position for ever.
struct CalBlob {
  uint32_t magic;
  uint16_t version;
  uint16_t size;
  Calibration cal;
  uint32_t sum;
};
static const uint32_t CAL_MAGIC = 0x4C414342;  // "BCAL" little-endian

const Calibration CAL_DEFAULTS = {
    /* blink_band_lo_hz   */ 3.0f,
    /* blink_band_hi_hz   */ 10.0f,
    /* blink_k            */ 3.5f,
    /* blink_refractory_s */ 1.0f,
    /* eyes_rise_uv       */ 300.0f,
    /* eyes_rise_max_uv   */ 2500.0f,
    /* eyes_plateau_uv    */ 200.0f,
    /* eyes_hold_s        */ 3.0f,
    /* eyes_quiet_uv      */ 185.0f,
    // Hand-set, NOT fitted: software/utilities/fit.py refuses this capture because CH7 showed more
    // movement with the eyes still than with them moving. docs/calibration.md, "Gaze".
    /* gaze_step_uv       */ 120.0f,
    /* gaze_leak_s        */ 4.0f,
    /* gaze_full_uv       */ 340.0f,
    /* frontal_primary    */ 1,
    /* reserved           */ {0, 0, 0},
};

Calibration g_cal = CAL_DEFAULTS;
static bool g_from_flash = false;

// Every field, by name, so the console and the host app share one list and cannot
// disagree about what exists. Adding a field here is the only edit needed.
struct Field {
  const char *name;
  size_t offset;
  bool is_u8;
  float lo, hi;
};
#define F(member, lo, hi) \
  { #member, offsetof(Calibration, member), false, lo, hi }
static const Field FIELDS[] = {
    F(blink_band_lo_hz, 0.1f, 60.0f),
    F(blink_band_hi_hz, 0.5f, 120.0f),
    F(blink_k, 1.0f, 20.0f),
    F(blink_refractory_s, 0.0f, 10.0f),
    F(eyes_rise_uv, 10.0f, 10000.0f),
    F(eyes_rise_max_uv, 50.0f, 100000.0f),
    F(eyes_plateau_uv, 10.0f, 10000.0f),
    F(eyes_hold_s, 0.5f, 30.0f),
    F(eyes_quiet_uv, 10.0f, 100000.0f),
    F(gaze_step_uv, 5.0f, 10000.0f),
    F(gaze_leak_s, 0.2f, 120.0f),
    F(gaze_full_uv, 20.0f, 100000.0f),
    {"frontal_primary", offsetof(Calibration, frontal_primary), true, 0.0f, 1.0f},
};
#undef F
static const size_t FIELD_COUNT = sizeof(FIELDS) / sizeof(FIELDS[0]);

static uint32_t checksum(const Calibration &c) {
  // Plain additive sum over the bytes. Not a CRC: this guards against a blank page and
  // a truncated write, not against an adversary, and the bytes are already covered by
  // LittleFS's own integrity checks.
  const uint8_t *p = (const uint8_t *)&c;
  uint32_t s = 0x9E3779B9u;
  for (size_t i = 0; i < sizeof(c); i++) {
    s = (s << 1 | s >> 31) ^ p[i];
  }
  return s;
}

bool cal_begin() {
  if (!InternalFS.begin()) {
    LOG("cal: no filesystem - compiled defaults in use");
    return false;
  }
  File f(InternalFS);
  if (!f.open(CAL_PATH, FILE_O_READ)) {
    LOG("cal: nothing saved - compiled defaults in use");
    return false;
  }
  CalBlob blob;
  const int n = f.read((uint8_t *)&blob, sizeof(blob));
  f.close();
  if (n != (int)sizeof(blob)) {
    LOG("cal: saved blob is %d bytes, wanted %u - defaults in use", n,
        (unsigned)sizeof(blob));
    return false;
  }
  if (blob.magic != CAL_MAGIC) {
    LOG("cal: bad magic - defaults in use");
    return false;
  }
  if (blob.version != CAL_VERSION || blob.size != sizeof(Calibration)) {
    LOG("cal: saved layout is v%u/%uB, this build wants v%u/%uB - defaults in use",
        blob.version, blob.size, CAL_VERSION, (unsigned)sizeof(Calibration));
    return false;
  }
  if (blob.sum != checksum(blob.cal)) {
    LOG("cal: checksum mismatch - defaults in use");
    return false;
  }
  g_cal = blob.cal;
  g_from_flash = true;
  LOG("cal: loaded from flash");
  return true;
}

bool cal_loaded_from_flash() { return g_from_flash; }

static const Field *find(const char *key) {
  for (size_t i = 0; i < FIELD_COUNT; i++) {
    if (!strcasecmp(key, FIELDS[i].name)) return &FIELDS[i];
  }
  return nullptr;
}

bool cal_set(const char *key, float value) {
  const Field *f = find(key);
  if (!f) return false;
  // Range-checked, because this arrives over a serial link and a typo that sets a
  // threshold to zero would make the device confidently wrong rather than broken.
  if (!isfinite(value) || value < f->lo || value > f->hi) return false;
  uint8_t *base = (uint8_t *)&g_cal;
  if (f->is_u8) {
    *(uint8_t *)(base + f->offset) = (uint8_t)(value + 0.5f);
  } else {
    *(float *)(base + f->offset) = value;
  }
  return true;
}

bool cal_get(const char *key, float *out) {
  const Field *f = find(key);
  if (!f) return false;
  const uint8_t *base = (const uint8_t *)&g_cal;
  *out = f->is_u8 ? (float)*(const uint8_t *)(base + f->offset)
                  : *(const float *)(base + f->offset);
  return true;
}

bool cal_save() {
  CalBlob blob;
  blob.magic = CAL_MAGIC;
  blob.version = CAL_VERSION;
  blob.size = sizeof(Calibration);
  blob.cal = g_cal;
  blob.sum = checksum(g_cal);

  InternalFS.remove(CAL_PATH);
  File f(InternalFS);
  if (!f.open(CAL_PATH, FILE_O_WRITE)) {
    LOG("cal: could not open %s for writing", CAL_PATH);
    return false;
  }
  const size_t n = f.write((const uint8_t *)&blob, sizeof(blob));
  f.close();
  if (n != sizeof(blob)) {
    LOG("cal: wrote %u of %u bytes", (unsigned)n, (unsigned)sizeof(blob));
    return false;
  }
  g_from_flash = true;
  LOG("cal: saved %u bytes", (unsigned)sizeof(blob));
  return true;
}

bool cal_reset() {
  g_cal = CAL_DEFAULTS;
  InternalFS.remove(CAL_PATH);
  g_from_flash = false;
  LOG("cal: back to compiled defaults, saved copy removed");
  return true;
}

void cal_print() {
  LOG("cal: %s", g_from_flash ? "from flash" : "compiled defaults");
  for (size_t i = 0; i < FIELD_COUNT; i++) {
    float v = 0;
    cal_get(FIELDS[i].name, &v);
    LOG_RAW("  %s %.4f\n", FIELDS[i].name, (double)v);
  }
}
