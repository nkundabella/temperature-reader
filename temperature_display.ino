/*
 * Temperature Reading, I2C LCD Display, and Serial Transmission
 * Board: Arduino Uno
 *
 * Wiring:
 *   DHT11 VCC   -> 3.3V
 *   DHT11 GND   -> GND
 *   DHT11 DATA  -> D2
 *   I2C LCD     -> SDA (A4), SCL (A5), VCC (5V), GND
 */

#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <DHT.h>

// ----- Configuration -----
const char CANDIDATE_NAME[] = "Nkunda Isabella Akamanzi";

#define DHT_PIN 2
#define DHT_TYPE DHT11

#define LCD_I2C_ADDRESS 0x27   
#define LCD_COLS 16
#define LCD_ROWS 2

#define READ_INTERVAL_MS   2000
#define SCROLL_INTERVAL_MS  300
#define SERIAL_BAUD        9600

// ----- Hardware objects -----
DHT dht(DHT_PIN, DHT_TYPE);
LiquidCrystal_I2C lcd(LCD_I2C_ADDRESS, LCD_COLS, LCD_ROWS);

// ----- Scrolling state -----
unsigned long lastScrollMs = 0;
unsigned long lastReadMs   = 0;
uint16_t scrollOffset      = 0;
char scrollBuffer[64];

void setup() {
  Serial.begin(SERIAL_BAUD);

  // Give DHT11 time to stabilise after power-on (needs ~1 s minimum)
  delay(2000);
  dht.begin();

  lcd.init();
  lcd.backlight();
  lcd.clear();

  buildScrollBuffer();
  showStaticSecondRow("Starting...");

  Serial.println(F("READY"));
}

void loop() {
  unsigned long now = millis();

  if (now - lastReadMs >= READ_INTERVAL_MS) {
    lastReadMs = now;
    readAndPublishTemperature();
  }

  updateNameRow(now);
}

// ---- Scrolling helpers ----

void buildScrollBuffer() {
  size_t nameLen = strlen(CANDIDATE_NAME);
  if (nameLen <= LCD_COLS) {
    scrollBuffer[0] = '\0';
    return;
  }
  // Pad with spaces so the name scrolls off cleanly before looping
  snprintf(scrollBuffer, sizeof(scrollBuffer), "%s    ", CANDIDATE_NAME);
}

void updateNameRow(unsigned long now) {
  size_t nameLen = strlen(CANDIDATE_NAME);

  if (nameLen <= LCD_COLS) {
    lcd.setCursor(0, 0);
    lcd.print(CANDIDATE_NAME);
    padRow(0, nameLen);
    return;
  }

  if (now - lastScrollMs < SCROLL_INTERVAL_MS) return;
  lastScrollMs = now;

  size_t bufferLen = strlen(scrollBuffer);
  if (bufferLen == 0) return;

  char window[LCD_COLS + 1];
  for (uint8_t i = 0; i < LCD_COLS; i++) {
    window[i] = scrollBuffer[(scrollOffset + i) % bufferLen];
  }
  window[LCD_COLS] = '\0';

  lcd.setCursor(0, 0);
  lcd.print(window);

  scrollOffset = (scrollOffset + 1) % bufferLen;
}

// ---- Temperature reading ----

void readAndPublishTemperature() {
  float humidity    = dht.readHumidity();
  float temperatureC = dht.readTemperature();

  if (isnan(humidity) || isnan(temperatureC)) {
    showStaticSecondRow("Sensor error");
    Serial.println(F("{\"temperature_c\":null,\"status\":\"error\"}"));
    return;
  }

  char tempLine[LCD_COLS + 1];
  dtostrf(temperatureC, 0, 1, tempLine);
  strncat(tempLine, " C", sizeof(tempLine) - strlen(tempLine) - 1);
  showStaticSecondRow(tempLine);

  // JSON line for PC
  Serial.print(F("{\"temperature_c\":"));
  Serial.print(temperatureC, 1);
  Serial.print(F(",\"humidity\":"));
  Serial.print(humidity, 1);
  Serial.println(F(",\"status\":\"ok\"}"));
}

// ---- LCD helpers ----

void showStaticSecondRow(const char *text) {
  lcd.setCursor(0, 1);
  lcd.print(text);
  padRow(1, strlen(text));
}

void padRow(uint8_t row, size_t usedCols) {
  for (size_t i = usedCols; i < LCD_COLS; i++) {
    lcd.setCursor(i, row);
    lcd.print(' ');
  }
}