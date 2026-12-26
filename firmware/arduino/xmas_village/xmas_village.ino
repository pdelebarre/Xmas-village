/*
 * Xmas Village — Arduino Mega 2560 node
 * Lights (3x WS2812B), servos (6x SG90), carousel motor, guest sensor.
 * Controlled by a Raspberry Pi over USB serial, 115200 baud, text protocol:
 *   SHOW <0-5> | MOTOR <0-255> | STAR <0-180> | BEAK <0-180>
 *   BRIDGE <0-180> | BRIGHT <0-255> | PING
 * Shows: 0 NIGHT, 1 FRANCE, 2 BRASIL, 3 GUEST, 4 FINALE, 5 TEST
 * Libraries: Adafruit NeoPixel (bundled Adafruit GFX), Servo (built-in).
 */

#include <Adafruit_NeoPixel.h>
#include <Servo.h>

// ---------- pins ----------
constexpr uint8_t PIN_STRIP_FR = 6;   // French quarter
constexpr uint8_t PIN_STRIP_BR = 13;  // Brazilian quarter
constexpr uint8_t PIN_STRIP_CT = 12;  // centre: tree, star, grotto
constexpr uint8_t LEDS_FR = 200;
constexpr uint8_t LEDS_BR = 200;
constexpr uint8_t LEDS_CT = 200;
constexpr uint8_t PIN_MOTOR = 3;      // PWM -> TB6612
constexpr uint8_t PIN_PIR = 2;
constexpr uint8_t PIN_REED = 4;

Adafruit_NeoPixel stripFR(LEDS_FR, PIN_STRIP_FR, NEO_GRB + NEO_KHZ800);
Adafruit_NeoPixel stripBR(LEDS_BR, PIN_STRIP_BR, NEO_GRB + NEO_KHZ800);
Adafruit_NeoPixel stripCT(LEDS_CT, PIN_STRIP_CT, NEO_GRB + NEO_KHZ800);

// independent servo signals on the Mega's PWM pins
constexpr uint8_t PIN_SERVO_STAR = 10;
constexpr uint8_t PIN_SERVO_ANGEL = 11;
constexpr uint8_t PIN_SERVO_CRADLE = 7;
constexpr uint8_t PIN_SERVO_BRIDGE = 8;
constexpr uint8_t PIN_SERVO_BEAK = 14;
constexpr uint8_t PIN_SERVO_SHEPHERD = 15;

Servo servoStar, servoAngel, servoCradle, servoBridge, servoBeak, servoShepherd;

// ---------- show state ----------
enum Show : uint8_t { NIGHT, FRANCE, BRASIL, GUEST, FINALE, TEST };
Show currentShow = NIGHT;
uint8_t brightness = 90;
uint32_t lastTick = 0;
uint16_t tick = 0;
bool lidClosed = true;
bool guestPresent = false;
uint32_t lastPir = 0;

// palette
constexpr uint32_t GOLD = 0xFFC040;
constexpr uint32_t WARM_WHITE = 0xFFE0B0;
constexpr uint32_t FR_BLUE = 0x2040FF;
constexpr uint32_t BR_GREEN = 0x00FF40;
constexpr uint32_t BR_YELLOW = 0xFFFF00;
constexpr uint32_t OFF = 0x000000;

uint32_t dim(uint32_t c) {
  uint8_t r = ((c >> 16) & 0xFF) * brightness / 255;
  uint8_t g = ((c >> 8) & 0xFF) * brightness / 255;
  uint8_t b = (c & 0xFF) * brightness / 255;
  return (r << 16) | (g << 8) | b;
}

void fill(Adafruit_NeoPixel &s, uint32_t c) {
  for (uint16_t i = 0; i < s.numPixels(); i++) s.setPixelColor(i, dim(c));
  s.show();
}

// one chase step; dir = +1/-1, gap = spacing between lit pixels
void chase(Adafruit_NeoPixel &s, uint32_t c, uint16_t head, uint8_t gap, uint8_t len) {
  for (uint8_t k = 0; k < len; k++) {
    int16_t idx = (int16_t)(head - k * gap) % (int16_t)s.numPixels();
    if (idx < 0) idx += s.numPixels();
    s.setPixelColor(idx, dim(c));
  }
}

void sparkle(Adafruit_NeoPixel &s, uint8_t count, uint32_t c) {
  for (uint8_t k = 0; k < count; k++) {
    uint16_t i = random(s.numPixels());
    s.setPixelColor(i, dim(c));
  }
}

void fireworks(Adafruit_NeoPixel &s) {
  // a few random bursts per tick
  for (uint8_t b = 0; b < 3; b++) {
    uint16_t center = random(s.numPixels());
    uint32_t c = random(0x1000000);
    c &= 0xF0F0F0; // keep it pastel
    for (int8_t d = -3; d <= 3; d++) {
      int16_t idx = (int16_t)center + d * 4;
      idx = (idx + s.numPixels()) % s.numPixels();
      s.setPixelColor(idx, dim(c));
    }
  }
}

void allOff() {
  fill(stripFR, OFF);
  fill(stripBR, OFF);
  fill(stripCT, OFF);
}

void motor(int speed) { analogWrite(PIN_MOTOR, constrain(speed, 0, 255)); }

void setupShow(Show s) {
  currentShow = s;
  tick = 0;
  switch (s) {
    case NIGHT:
      motor(0);
      servoStar.write(20);
      servoAngel.write(0);
      servoBridge.write(170);
      fill(stripFR, OFF); fill(stripBR, OFF);
      fill(stripCT, WARM_WHITE); // grotto + tree only, soft
      brightness = 40;
      break;
    case FRANCE:
      brightness = 110; motor(120);
      servoStar.write(150); servoAngel.write(0);
      fill(stripFR, FR_BLUE); fill(stripBR, OFF); fill(stripCT, GOLD);
      break;
    case BRASIL:
      brightness = 110; motor(160);
      fill(stripFR, OFF); fill(stripBR, BR_GREEN); fill(stripCT, BR_YELLOW);
      break;
    case GUEST:
      brightness = 140; motor(180);
      servoStar.write(170); servoBridge.write(90);
      fill(stripFR, WARM_WHITE); fill(stripBR, WARM_WHITE); fill(stripCT, GOLD);
      break;
    case FINALE:
      brightness = 200; motor(255);
      servoStar.write(170); servoBridge.write(90); servoBeak.write(120);
      fill(stripFR, GOLD); fill(stripBR, BR_GREEN); fill(stripCT, WARM_WHITE);
      break;
    case TEST:
      brightness = 255; motor(0);
      fill(stripFR, 0xFF0000); fill(stripBR, 0x00FF00); fill(stripCT, 0x0000FF);
      break;
  }
}

// non-blocking per-tick animation, called ~30 times/second
void animate() {
  tick++;
  switch (currentShow) {
    case NIGHT: {
      // slow breathing glow on the crèche strip
      uint8_t b = 30 + 20 * sin(tick * 0.02);
      for (uint16_t i = 0; i < stripCT.numPixels(); i++)
        stripCT.setPixelColor(i, (uint32_t)(b << 16) | ((uint32_t)(b * 0.8) << 8) | (uint32_t)(b * 0.5));
      stripCT.show();
      // angel turns slowly
      servoAngel.write((tick / 4) % 180);
      break;
    }
    case FRANCE: {
      chase(stripFR, WARM_WHITE, tick * 3, 6, 10);      // Eiffel sparkle run
      sparkle(stripFR, 6, WARM_WHITE);
      stripFR.show();
      servoAngel.write((tick / 3) % 180);
      break;
    }
    case BRASIL: {
      chase(stripBR, BR_YELLOW, tick * 4, 8, 8);        // bandeirinhas chase
      sparkle(stripBR, 4, BR_GREEN);
      stripBR.show();
      // toucan chatter
      servoBeak.write((tick % 20 < 10) ? 40 : 120);
      break;
    }
    case GUEST: {
      sparkle(stripFR, 8, WARM_WHITE);
      sparkle(stripBR, 8, WARM_WHITE);
      stripFR.show(); stripBR.show();
      servoCradle.write(90 + 20 * sin(tick * 0.15));    // rocking cradle
      servoShepherd.write(90 + 60 * sin(tick * 0.05));  // walking shepherd
      break;
    }
    case FINALE: {
      fireworks(stripFR);
      fireworks(stripBR);
      chase(stripCT, GOLD, tick * 5, 4, 16);
      stripFR.show(); stripBR.show(); stripCT.show();
      servoAngel.write((tick / 2) % 180);
      servoCradle.write(90 + 25 * sin(tick * 0.2));
      servoShepherd.write(90 + 70 * sin(tick * 0.08));
      servoBeak.write((tick % 10 < 5) ? 30 : 130);
      break;
    }
    case TEST:
      break;
  }
}

void handleCommand(const String &cmd) {
  int sp = cmd.indexOf(' ');
  String verb = cmd.substring(0, sp);
  int value = cmd.substring(sp + 1).toInt();
  if (verb == "SHOW") setupShow((Show)constrain(value, 0, 5));
  else if (verb == "MOTOR") motor(value);
  else if (verb == "STAR") servoStar.write(constrain(value, 0, 180));
  else if (verb == "BEAK") servoBeak.write(constrain(value, 0, 180));
  else if (verb == "BRIDGE") servoBridge.write(constrain(value, 0, 180));
  else if (verb == "BRIGHT") { brightness = constrain(value, 0, 255); }
  else if (verb == "PING") Serial.println("OK");
}

void setup() {
  Serial.begin(115200);
  stripFR.begin(); stripBR.begin(); stripCT.begin();
  stripFR.setBrightness(255); stripBR.setBrightness(255); stripCT.setBrightness(255);
  servoStar.attach(PIN_SERVO_STAR);
  servoAngel.attach(PIN_SERVO_ANGEL);
  servoCradle.attach(PIN_SERVO_CRADLE);
  servoBridge.attach(PIN_SERVO_BRIDGE);
  servoBeak.attach(PIN_SERVO_BEAK);
  servoShepherd.attach(PIN_SERVO_SHEPHERD);
  pinMode(PIN_MOTOR, OUTPUT);
  pinMode(PIN_PIR, INPUT);
  pinMode(PIN_REED, INPUT_PULLUP);
  randomSeed(analogRead(A0));
  setupShow(NIGHT);
  Serial.println("READY");
}

void loop() {
  // serial commands from the Pi
  static String line;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') { handleCommand(line); line = ""; }
    else if (c != '\r') line += c;
  }
  // guest detection: PIR raises GUEST show, back to NIGHT 60 s after last motion
  if (digitalRead(PIN_PIR) == HIGH) {
    lastPir = millis();
    if (!guestPresent) {
      guestPresent = true;
      setupShow(GUEST);
      Serial.println("SHOW 3"); // let the Pi start the matching audio
    }
  } else if (guestPresent && millis() - lastPir > 60000) {
    guestPresent = false;
    setupShow(NIGHT);
    Serial.println("SHOW 0");
  }

  lidClosed = digitalRead(PIN_REED) == LOW;
  if (!lidClosed && currentShow != NIGHT) setupShow(NIGHT); // safety: lid open -> night light

  // ~30 fps animation tick
  if (millis() - lastTick >= 33) {
    lastTick = millis();
    animate();
  }
}
