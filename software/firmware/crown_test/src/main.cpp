// Crown bring-up test: e-ink, four servos and the AD8232, driven by line commands at
// 115200 baud. Type HELP in any serial monitor, or run test_rig.py.
//
// The AD8232 sampler and its stream writer run on core 0. loop() on core 1 owns the
// command parser, the servos and the e-ink, so a blocking refresh cannot gap the signal.

#include <Arduino.h>
#include <ESP32Servo.h>
#include <Fonts/FreeMonoBold12pt7b.h>
#include <GxEPD2_4C.h>
#include <SPI.h>
#include <esp_system.h>
#include <esp_timer.h>
#include <stdarg.h>

#include "GxEPD2_290c_FPC7519.h"
#include "config.h"
#include "pins.h"

#define STRINGIFY_(x) #x
#define STRINGIFY(x) STRINGIFY_(x)

// --- Serial output ----------------------------------------------------------------

// One Serial.write per line: a single write is what stops the stream task landing in
// the middle of a reply.
static void say(const char *fmt, ...) {
  char line[200];
  va_list args;
  va_start(args, fmt);
  int n = vsnprintf(line, sizeof(line) - 1, fmt, args);
  va_end(args);
  if (n < 0) return;
  if (n > static_cast<int>(sizeof(line)) - 2) n = sizeof(line) - 2;
  line[n++] = '\n';
  Serial.write(reinterpret_cast<const uint8_t *>(line), n);
}

// --- Servos -----------------------------------------------------------------------

struct ServoState {
  Servo servo;
  int angle = 0;
  int target = 0;
  bool attached = false;
  int sweepLeg = 0; // 0 when no sweep is running.
};

static ServoState g_servos[SERVO_COUNT];
static uint32_t g_lastStepMs = 0;
static volatile uint32_t g_lastMoveMs = 0;
static bool g_fullActive = false;
static int g_fullSwingsLeft = 0;
static int g_fullDeg = SERVO_FULL_MIN_DEG;
static int g_fullWritten = 0; // Servos already sent this swing.
static uint32_t g_fullSwingStartMs = 0;
static int g_minDeg[SERVO_COUNT]; // Live limits, set from SERVO_CONFIG at boot.
static int g_maxDeg[SERVO_COUNT];
static uint32_t g_stepMs = SERVO_STEP_MS;

static int clampAngle(int i, int deg) {
  return constrain(deg, g_minDeg[i], g_maxDeg[i]);
}

static void servoAttach(int i) {
  ServoState &s = g_servos[i];
  if (s.attached) return;
  s.servo.attach(SERVO_CONFIG[i].pin, SERVO_MIN_US, SERVO_MAX_US);
  s.servo.setTimerWidth(SERVO_TIMER_BITS); // Every attach resets it to the coarse default.
  s.servo.write(s.angle);
  s.attached = true;
}

static void servoSetTarget(int i, int deg) {
  ServoState &s = g_servos[i];
  g_fullActive = false;
  s.sweepLeg = 0;
  servoAttach(i);
  s.target = clampAngle(i, deg);
}

static void servoDetach(int i) {
  ServoState &s = g_servos[i];
  g_fullActive = false;
  s.sweepLeg = 0;
  s.target = s.angle;
  if (s.attached) s.servo.detach();
  s.attached = false;
}

// Moves a running sweep on to its next waypoint.
static void sweepAdvance(int i) {
  ServoState &s = g_servos[i];
  const int center = SERVO_CONFIG[i].centerDeg;
  switch (s.sweepLeg++) {
    case 1: s.target = clampAngle(i, center + SERVO_SWEEP_DEG); break;
    case 2: s.target = clampAngle(i, center - SERVO_SWEEP_DEG); break;
    case 3: s.target = clampAngle(i, center); break;
    default: s.sweepLeg = 0; break;
  }
}

// Starts the full-range swings. They run a set number of times, so nothing is left thrashing.
static void fullStart(int cycles) {
  for (int i = 0; i < SERVO_COUNT; i++) {
    g_servos[i].sweepLeg = 0;
    servoAttach(i);
  }
  g_fullSwingsLeft = cycles * 2;
  g_fullDeg = SERVO_FULL_MIN_DEG;
  g_fullWritten = SERVO_COUNT;
  g_fullSwingStartMs = millis() - SERVO_FULL_SWING_MS;
  g_fullActive = true;
}

// Jumps straight to each end stop with no ramp, then hands back to the normal slow stepping
// to return to centre.
static void fullTick(uint32_t now) {
  if (now - g_fullSwingStartMs >= SERVO_FULL_SWING_MS) {
    if (g_fullSwingsLeft == 0) {
      for (int i = 0; i < SERVO_COUNT; i++) g_servos[i].target = clampAngle(i, SERVO_CONFIG[i].centerDeg);
      g_fullActive = false;
      return;
    }
    g_fullSwingsLeft--;
    g_fullDeg = g_fullDeg == SERVO_FULL_MIN_DEG ? SERVO_FULL_MAX_DEG : SERVO_FULL_MIN_DEG;
    g_fullSwingStartMs = now;
    g_fullWritten = 0;
  }
  while (g_fullWritten < SERVO_COUNT &&
         now - g_fullSwingStartMs >= g_fullWritten * SERVO_FULL_STAGGER_MS) {
    ServoState &s = g_servos[g_fullWritten++];
    s.angle = s.target = g_fullDeg;
    s.servo.write(g_fullDeg);
  }
  g_lastMoveMs = now;
}

// Steps at most one servo per tick. Other servos with pending moves wait their turn,
// which is what keeps movement to one servo at a time.
static void servosTick() {
  const uint32_t now = millis();
  if (g_fullActive) {
    fullTick(now);
    return;
  }
  if (now - g_lastStepMs >= g_stepMs) {
    for (int i = 0; i < SERVO_COUNT; i++) {
      ServoState &s = g_servos[i];
      if (s.angle == s.target && s.sweepLeg) sweepAdvance(i);
      if (s.angle == s.target) continue;
      s.angle += s.target > s.angle ? 1 : -1;
      s.servo.write(s.angle);
      g_lastStepMs = now;
      g_lastMoveMs = now;
      break;
    }
  }
}

// Centres each servo at boot and goes no further: the wing mechanism may be fitted.
// Hobby servos report no position, so this first move runs at the servo's own speed.
static void servosBegin() {
  for (int t = 0; t < 4; t++) ESP32PWM::allocateTimer(t);
  for (int i = 0; i < SERVO_COUNT; i++) {
    ServoState &s = g_servos[i];
    g_minDeg[i] = SERVO_CONFIG[i].minDeg;
    g_maxDeg[i] = SERVO_CONFIG[i].maxDeg;
    s.angle = s.target = clampAngle(i, SERVO_CONFIG[i].centerDeg);
    s.servo.setPeriodHertz(50);
    servoAttach(i);
    delay(SERVO_BOOT_STAGGER_MS);
  }
  g_lastMoveMs = millis();
}

// --- AD8232 sampling --------------------------------------------------------------

struct Sample {
  uint32_t ms;
  uint16_t adc;
  uint8_t loPlus;
  uint8_t loMinus;
  uint8_t moving;
};

static QueueHandle_t g_sampleQueue = nullptr;
static TaskHandle_t g_samplerTask = nullptr;
static volatile bool g_streaming = false;
static volatile bool g_sdnRunning = true;
static volatile Sample g_lastSample = {};
static volatile uint32_t g_sampleCount = 0;
static volatile uint32_t g_droppedCount = 0;

static void onSampleTimer(void *) { xTaskNotifyGive(g_samplerTask); }

// analogRead takes a lock, so it cannot run in the timer callback itself.
static void samplerTask(void *) {
  for (;;) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    const uint32_t lastMoveMs = g_lastMoveMs; // Read first so ms can never be older.
    Sample s;
    s.ms = millis();
    s.adc = analogRead(PIN_AD8232_OUT);
    s.loPlus = digitalRead(PIN_AD8232_LO_PLUS);
    s.loMinus = digitalRead(PIN_AD8232_LO_MINUS);
    s.moving = s.ms - lastMoveMs <= SERVO_MOVING_TAIL_MS;
    g_lastSample.ms = s.ms;
    g_lastSample.adc = s.adc;
    g_lastSample.loPlus = s.loPlus;
    g_lastSample.loMinus = s.loMinus;
    g_sampleCount = g_sampleCount + 1;
    if (g_streaming && xQueueSend(g_sampleQueue, &s, 0) != pdTRUE) {
      g_droppedCount = g_droppedCount + 1;
    }
  }
}

static void streamTask(void *) {
  Sample s;
  char line[40];
  for (;;) {
    if (xQueueReceive(g_sampleQueue, &s, portMAX_DELAY) != pdTRUE) continue;
    const int n = snprintf(line, sizeof(line), "E,%lu,%u,%u,%u,%u\n",
                           static_cast<unsigned long>(s.ms), s.adc, s.loPlus, s.loMinus, s.moving);
    Serial.write(reinterpret_cast<const uint8_t *>(line), n);
  }
}

static void signalBegin() {
  pinMode(PIN_AD8232_SDN, OUTPUT);
  digitalWrite(PIN_AD8232_SDN, HIGH);
  pinMode(PIN_AD8232_LO_PLUS, INPUT);
  pinMode(PIN_AD8232_LO_MINUS, INPUT);
  analogReadResolution(12);
  analogSetPinAttenuation(PIN_AD8232_OUT, ADC_11db);

  g_sampleQueue = xQueueCreate(SAMPLE_QUEUE_LEN, sizeof(Sample));
  xTaskCreatePinnedToCore(samplerTask, "sampler", 3072, nullptr, 10, &g_samplerTask, 0);
  xTaskCreatePinnedToCore(streamTask, "stream", 3072, nullptr, 3, nullptr, 0);

  esp_timer_create_args_t timerArgs = {};
  timerArgs.callback = onSampleTimer;
  timerArgs.name = "sample";
  esp_timer_handle_t timer = nullptr;
  esp_timer_create(&timerArgs, &timer);
  esp_timer_start_periodic(timer, 1000000 / SAMPLE_RATE_HZ);
}

// --- E-ink ------------------------------------------------------------------------

static GxEPD2_4C<EINK_DRIVER, EINK_DRIVER::HEIGHT> g_display(
    EINK_DRIVER(PIN_EINK_CS, PIN_EINK_DC, PIN_EINK_RST, PIN_EINK_BUSY));

// Counter area of the landscape test screen.
constexpr int EINK_COUNT_X = 10;
constexpr int EINK_COUNT_Y = 92;
constexpr int EINK_COUNT_W = 160;
constexpr int EINK_COUNT_H = 26;
constexpr int EINK_SWATCH_X = 240;
constexpr int EINK_SWATCH_W = 44;

static const SPISettings EINK_SPI(EINK_SPI_HZ, MSBFIRST, SPI_MODE0);

// Keeps servos stepping through a refresh, which holds BUSY for seconds.
static void einkBusyTick(const void *) {
  servosTick();
  delay(1);
}

static void einkBegin() {
  // Must run before display.init(): the library's own SPI.begin() then does nothing and
  // the remap stands. MISO -1 makes the core route GPIO 19 (LO-) to SPI's input. That is
  // harmless: the pin stays an input, digitalRead still sees it, and this bus never reads.
  SPI.begin(PIN_EINK_SCK, -1, PIN_EINK_MOSI, -1);
  g_display.epd2.setBusyCallback(einkBusyTick);
}

static void drawTestScreen() {
  g_display.setRotation(1);
  g_display.fillScreen(GxEPD_WHITE);
  g_display.setTextColor(GxEPD_BLACK);
  g_display.drawRect(0, 0, g_display.width(), g_display.height(), GxEPD_BLACK);
  g_display.drawRect(2, 2, g_display.width() - 4, g_display.height() - 4, GxEPD_BLACK);

  g_display.setFont(&FreeMonoBold12pt7b);
  g_display.setCursor(10, 26);
  g_display.print("CROWN TEST");

  g_display.setFont(nullptr);
  g_display.setCursor(10, 38);
  g_display.printf("SCK %d MOSI %d RES %d DC %d BUSY %d", PIN_EINK_SCK, PIN_EINK_MOSI, PIN_EINK_RST,
                   PIN_EINK_DC, PIN_EINK_BUSY);
  g_display.setCursor(10, 50);
  g_display.printf("SERVO %d %d %d %d", PIN_SERVO_1, PIN_SERVO_2, PIN_SERVO_3, PIN_SERVO_4);
  g_display.setCursor(10, 62);
  g_display.printf("AD8232 OUT %d LO+ %d LO- %d SDN %d", PIN_AD8232_OUT, PIN_AD8232_LO_PLUS,
                   PIN_AD8232_LO_MINUS, PIN_AD8232_SDN);
  g_display.setCursor(10, 74);
  g_display.print("DRIVER " STRINGIFY(EINK_DRIVER));

  // Solid swatches only show on a panel that really has these inks.
  g_display.fillRect(EINK_SWATCH_X, 10, EINK_SWATCH_W, 30, GxEPD_RED);
  g_display.fillRect(EINK_SWATCH_X, 44, EINK_SWATCH_W, 30, GxEPD_YELLOW);
  g_display.fillRect(EINK_SWATCH_X, 78, EINK_SWATCH_W, 30, GxEPD_BLACK);
}

static void drawCounter(int value) {
  g_display.setPartialWindow(EINK_COUNT_X, EINK_COUNT_Y, EINK_COUNT_W, EINK_COUNT_H);
  g_display.firstPage();
  do {
    g_display.fillScreen(GxEPD_WHITE);
    g_display.setFont(&FreeMonoBold12pt7b);
    g_display.setCursor(EINK_COUNT_X + 4, EINK_COUNT_Y + 19);
    g_display.printf("COUNT %d", value);
  } while (g_display.nextPage());
}

static void cmdEinkTest() {
  g_display.init(0, true, 10, false, SPI, EINK_SPI);

  uint32_t start = millis();
  g_display.setFullWindow();
  g_display.firstPage();
  do {
    drawTestScreen();
  } while (g_display.nextPage());
  const uint32_t fullMs = millis() - start;

  uint32_t partialMs = 0;
  for (int i = 1; i <= EINK_PARTIAL_STEPS; i++) {
    start = millis();
    drawCounter(i);
    partialMs = millis() - start;
  }
  g_display.hibernate();

  if (fullMs < EINK_MIN_FULL_MS) {
    say("ERR EINK refresh took %lu ms, panel never went busy. Check DC, SCL, SDA, RES and BUSY",
        static_cast<unsigned long>(fullMs));
  } else if (fullMs > EINK_MAX_FULL_MS) {
    say("ERR EINK refresh took %lu ms, BUSY stayed busy", static_cast<unsigned long>(fullMs));
  } else {
    say("OK EINK TEST driver=" STRINGIFY(EINK_DRIVER) " full_ms=%lu partial_ms=%lu",
        static_cast<unsigned long>(fullMs), static_cast<unsigned long>(partialMs));
  }
}

// --- Commands ---------------------------------------------------------------------

static bool parseInt(const char *text, int *value) {
  if (!text || !*text) return false;
  char *end = nullptr;
  const long parsed = strtol(text, &end, 10);
  if (*end) return false;
  *value = static_cast<int>(parsed);
  return true;
}

static void cmdHelp() {
  say("# HELP");
  say("# EINK TEST                     full refresh, partial counter, hibernate");
  say("# SERVO <1-4> CENTER            go to centre");
  say("# SERVO <1-4> ANGLE <deg>       go to an angle, clamped to limits");
  say("# SERVO <1-4> JOG <+/-deg>      move relative, clamped to limits");
  say("# SERVO <1-4> SWEEP             one slow sweep around centre");
  say("# SERVO <1-4> DETACH            stop and go limp");
  say("# SERVO ALL CENTER | DETACH     all servos, one at a time");
  say("# SERVO ALL FULL [cycles]        full travel, full speed, ignores limits");
  say("# SERVO <1-4> LIMITS <min> <max> set limits until reboot, 0-180");
  say("# SERVO SPEED <ms>               ms per degree until reboot, 1-50");
  say("# ECG START | ECG STOP          stream E,<millis>,<adc>,<lo+>,<lo->,<moving>");
  say("# SDN ON | SDN OFF              ON runs the AD8232, OFF sleeps it");
  say("# STATUS                        pins, servos, lead-off state");
  say("OK HELP");
}

static void cmdStatus() {
  say("# PINS eink sck=%d mosi=%d res=%d dc=%d cs=%d busy=%d driver=" STRINGIFY(EINK_DRIVER),
      PIN_EINK_SCK, PIN_EINK_MOSI, PIN_EINK_RST, PIN_EINK_DC, PIN_EINK_CS, PIN_EINK_BUSY);
  say("# PINS ad8232 out=%d lo+=%d lo-=%d sdn=%d", PIN_AD8232_OUT, PIN_AD8232_LO_PLUS,
      PIN_AD8232_LO_MINUS, PIN_AD8232_SDN);
  for (int i = 0; i < SERVO_COUNT; i++) {
    const ServoConfig &c = SERVO_CONFIG[i];
    const ServoState &s = g_servos[i];
    say("# SERVO %d pin=%d role=%s angle=%d target=%d min=%d center=%d max=%d attached=%d us=%d", i + 1,
        c.pin, c.role, s.angle, s.target, g_minDeg[i], c.centerDeg, g_maxDeg[i], s.attached,
        s.attached ? const_cast<Servo &>(s.servo).readMicroseconds() : 0);
  }
  say("# SERVO speed step_ms=%lu", static_cast<unsigned long>(g_stepMs));
  say("# ECG streaming=%d sdn_running=%d adc=%u lo+=%u lo-=%u samples=%lu dropped=%lu", g_streaming,
      g_sdnRunning, g_lastSample.adc, g_lastSample.loPlus, g_lastSample.loMinus,
      static_cast<unsigned long>(g_sampleCount), static_cast<unsigned long>(g_droppedCount));
  say("OK STATUS uptime_ms=%lu", static_cast<unsigned long>(millis()));
}

static void replyServoTarget(int i, int asked) {
  const int target = g_servos[i].target;
  if (asked == target) {
    say("OK SERVO %d TARGET %d", i + 1, target);
  } else {
    say("OK SERVO %d TARGET %d (asked %d, clamped to limits)", i + 1, target, asked);
  }
}

static void cmdServo(const char *which, const char *verb, const char *arg, const char *arg2) {
  if (!which || !verb) {
    say("ERR SERVO needs a servo and an action, try HELP");
    return;
  }
  if (!strcmp(which, "SPEED")) {
    int ms = 0;
    if (!parseInt(verb, &ms) || ms < SERVO_MIN_STEP_MS || ms > SERVO_MAX_STEP_MS) {
      say("ERR SPEED takes %d-%d ms per degree", SERVO_MIN_STEP_MS, SERVO_MAX_STEP_MS);
      return;
    }
    g_stepMs = ms;
    say("OK SERVO SPEED step_ms=%d", ms);
    return;
  }
  if (!strcmp(which, "ALL")) {
    if (!strcmp(verb, "CENTER")) {
      for (int i = 0; i < SERVO_COUNT; i++) servoSetTarget(i, SERVO_CONFIG[i].centerDeg);
      say("OK SERVO ALL CENTER");
    } else if (!strcmp(verb, "DETACH")) {
      for (int i = 0; i < SERVO_COUNT; i++) servoDetach(i);
      say("OK SERVO ALL DETACH");
    } else if (!strcmp(verb, "FULL")) {
      int cycles = 5;
      if (arg && !parseInt(arg, &cycles)) cycles = 0;
      if (cycles < 1 || cycles > SERVO_FULL_MAX_CYCLES) {
        say("ERR FULL takes 1-%d cycles", SERVO_FULL_MAX_CYCLES);
        return;
      }
      fullStart(cycles);
      say("OK SERVO ALL FULL cycles=%d range=%d-%d", cycles, SERVO_FULL_MIN_DEG, SERVO_FULL_MAX_DEG);
    } else {
      say("ERR SERVO ALL takes CENTER, DETACH or FULL");
    }
    return;
  }

  int number = 0;
  if (!parseInt(which, &number) || number < 1 || number > SERVO_COUNT) {
    say("ERR SERVO number must be 1-%d or ALL", SERVO_COUNT);
    return;
  }
  const int i = number - 1;
  ServoState &s = g_servos[i];

  if (!strcmp(verb, "CENTER")) {
    servoSetTarget(i, SERVO_CONFIG[i].centerDeg);
    replyServoTarget(i, SERVO_CONFIG[i].centerDeg);
  } else if (!strcmp(verb, "ANGLE")) {
    int deg = 0;
    if (!parseInt(arg, &deg)) {
      say("ERR ANGLE needs a whole number of degrees");
      return;
    }
    servoSetTarget(i, deg);
    replyServoTarget(i, deg);
  } else if (!strcmp(verb, "JOG")) {
    int delta = 0;
    if (!parseInt(arg, &delta)) {
      say("ERR JOG needs a signed number of degrees");
      return;
    }
    const int asked = s.target + delta;
    servoSetTarget(i, asked);
    replyServoTarget(i, asked);
  } else if (!strcmp(verb, "SWEEP")) {
    servoAttach(i);
    s.target = s.angle;
    s.sweepLeg = 1;
    say("OK SERVO %d SWEEP center=%d span=%d", number, SERVO_CONFIG[i].centerDeg, SERVO_SWEEP_DEG);
  } else if (!strcmp(verb, "DETACH")) {
    servoDetach(i);
    say("OK SERVO %d DETACH", number);
  } else if (!strcmp(verb, "LIMITS")) {
    int low = 0, high = 0;
    if (!parseInt(arg, &low) || !parseInt(arg2, &high) || low < SERVO_ABS_MIN_DEG ||
        high > SERVO_ABS_MAX_DEG || low >= high) {
      say("ERR LIMITS takes min max, with %d <= min < max <= %d", SERVO_ABS_MIN_DEG, SERVO_ABS_MAX_DEG);
      return;
    }
    g_minDeg[i] = low;
    g_maxDeg[i] = high;
    s.target = clampAngle(i, s.target); // A target outside the new range is pulled back in.
    say("OK SERVO %d LIMITS min=%d max=%d", number, low, high);
  } else {
    say("ERR SERVO action must be CENTER, ANGLE, JOG, SWEEP, DETACH or LIMITS");
  }
}

static void handleLine(char *line) {
  for (char *p = line; *p; p++) *p = toupper(*p);
  char *rest = nullptr;
  const char *a = strtok_r(line, " \t", &rest);
  const char *b = strtok_r(nullptr, " \t", &rest);
  const char *c = strtok_r(nullptr, " \t", &rest);
  const char *d = strtok_r(nullptr, " \t", &rest);
  const char *e = strtok_r(nullptr, " \t", &rest);
  if (!a) return;

  if (!strcmp(a, "HELP")) {
    cmdHelp();
  } else if (!strcmp(a, "STATUS")) {
    cmdStatus();
  } else if (!strcmp(a, "EINK") && b && !strcmp(b, "TEST")) {
    cmdEinkTest();
  } else if (!strcmp(a, "SERVO")) {
    cmdServo(b, c, d, e);
  } else if (!strcmp(a, "ECG") && b && !strcmp(b, "START")) {
    g_streaming = true;
    say("OK ECG START rate_hz=%lu", static_cast<unsigned long>(SAMPLE_RATE_HZ));
  } else if (!strcmp(a, "ECG") && b && !strcmp(b, "STOP")) {
    g_streaming = false;
    xQueueReset(g_sampleQueue);
    say("OK ECG STOP");
  } else if (!strcmp(a, "SDN") && b && (!strcmp(b, "ON") || !strcmp(b, "OFF"))) {
    g_sdnRunning = !strcmp(b, "ON");
    digitalWrite(PIN_AD8232_SDN, g_sdnRunning ? HIGH : LOW);
    say("OK SDN %s (GPIO %d %s, AD8232 %s)", b, PIN_AD8232_SDN, g_sdnRunning ? "HIGH" : "LOW",
        g_sdnRunning ? "running" : "asleep");
  } else {
    say("ERR unknown command, try HELP");
  }
}

// --- Setup and loop ---------------------------------------------------------------

static const char *resetReason() {
  switch (esp_reset_reason()) {
    case ESP_RST_POWERON: return "poweron";
    case ESP_RST_EXT: return "external";
    case ESP_RST_SW: return "software";
    case ESP_RST_PANIC: return "panic";
    case ESP_RST_INT_WDT:
    case ESP_RST_TASK_WDT:
    case ESP_RST_WDT: return "watchdog";
    case ESP_RST_BROWNOUT: return "brownout";
    default: return "other";
  }
}

void setup() {
  Serial.setTxBufferSize(2048);
  Serial.begin(115200);
  say("# BOOT crown_test reset=%s", resetReason());
  signalBegin();
  einkBegin();
  servosBegin();
  say("# READY, type HELP");
}

void loop() {
  static char line[64];
  static size_t length = 0;
  while (Serial.available()) {
    const char c = Serial.read();
    if (c == '\n' || c == '\r') {
      line[length] = '\0';
      if (length) handleLine(line);
      length = 0;
    } else if (length < sizeof(line) - 1) {
      line[length++] = c;
    }
  }
  servosTick();
  delay(1);
}
