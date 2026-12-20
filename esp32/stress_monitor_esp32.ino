#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <Wire.h>
#include "MAX30105.h"
#include "heartRate.h"

// ══════════════════════════════════════
// CHANGE THESE 3 LINES ONLY
// ══════════════════════════════════════
const char* ssid     = "YOUR_WIFI_NAME";
const char* password = "YOUR_WIFI_PASSWORD";
const char* serverIP = "YOUR_LAPTOP_IP";
// ══════════════════════════════════════

String serverURL;
MAX30105 particleSensor;

// Heart rate
const byte RATE_SIZE = 8;
byte rates[RATE_SIZE];
byte rateSpot = 0;
long lastBeat = 0;
float beatsPerMinute = 0;
int beatAvg = 0;

// IBI buffer
float ibi[300];
int ibi_count = 0;

unsigned long lastSend = 0;

// ── READ MAX30205 ─────────────────────
float readSkinTemp() {
  Wire.beginTransmission(0x48);
  Wire.write(0x00);
  Wire.endTransmission(false);
  Wire.requestFrom(0x48, 2);
  if (Wire.available() >= 2) {
    int16_t raw =
      (Wire.read() << 8) |
       Wire.read();
    float temp = raw * 0.00390625;
    if (temp > 25 && temp < 45)
      return temp;
  }
  return 0.0;
}

// ── READ SHT30 ────────────────────────
bool readSHT30(float &temp,
               float &hum) {
  Wire.beginTransmission(0x44);
  Wire.write(0x24);
  Wire.write(0x00);
  if (Wire.endTransmission() != 0)
    return false;
  delay(30);
  Wire.requestFrom(0x44, 6);
  if (Wire.available() < 6)
    return false;
  uint16_t rawT =
    (Wire.read() << 8) | Wire.read();
  Wire.read();
  uint16_t rawH =
    (Wire.read() << 8) | Wire.read();
  Wire.read();
  temp = -45.0 +
         175.0 * rawT / 65535.0;
  hum  = 100.0 * rawH / 65535.0;
  return true;
}

// ── HRV CALCULATIONS ─────────────────
float calcSDNN() {
  if (ibi_count < 5) return 0;
  float sum = 0;
  for (int i = 0; i < ibi_count; i++)
    sum += ibi[i];
  float mean = sum / ibi_count;
  float sq = 0;
  for (int i = 0; i < ibi_count; i++)
    sq += pow(ibi[i] - mean, 2);
  return sqrt(sq / (ibi_count - 1));
}

float calcRMSSD() {
  if (ibi_count < 2) return 0;
  float sq = 0;
  for (int i = 1; i < ibi_count; i++)
    sq += pow(ibi[i]-ibi[i-1], 2);
  return sqrt(sq / (ibi_count - 1));
}

float calcLFHF(float sdnn,
               float rmssd) {
  if (rmssd < 1) return 1.63;
  return constrain(
    (sdnn / rmssd) * 1.1, 0.5, 6.0);
}

float calcMSI(float sdnn,
              float lfhf,
              float hr) {
  float base = 0.303 -
    (0.003 * sdnn) +
    (0.028 * lfhf);
  float msi = (hr > 80) ?
    base * (hr / 100.0) :
    base * (hr / 60.0);
  return constrain(msi, 0.0, 2.0);
}

// ── SEND TO DASHBOARD ─────────────────
void sendData() {
  float skinTemp = readSkinTemp();
  float ambTemp  = 0;
  float humidity = 0;
  bool  sht30ok  =
    readSHT30(ambTemp, humidity);

  float sdnn  = calcSDNN();
  float rmssd = calcRMSSD();
  float lfhf  = calcLFHF(sdnn, rmssd);
  float msi   = calcMSI(
    sdnn, lfhf, (float)beatAvg);
  String label = msi > 0.22 ?
    "High Stress" : "Low/Normal";

  // Print to Serial
  Serial.println(
    "================================");
  Serial.print("HR (BPM):   ");
  Serial.println(beatAvg);
  Serial.print("SDNN (ms):  ");
  Serial.println(sdnn, 2);
  Serial.print("RMSSD (ms): ");
  Serial.println(rmssd, 2);
  Serial.print("LF/HF:      ");
  Serial.println(lfhf, 3);
  Serial.print("MSI:        ");
  Serial.println(msi, 4);
  Serial.print("Stress:     ");
  Serial.println(label);
  Serial.print("Skin Temp:  ");
  Serial.println(skinTemp, 2);
  Serial.print("Amb Temp:   ");
  Serial.println(ambTemp, 2);
  Serial.print("Humidity:   ");
  Serial.println(humidity, 2);
  Serial.print("IBI count:  ");
  Serial.println(ibi_count);

  // Send to dashboard if WiFi ok
  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;
    http.begin(serverURL);
    http.addHeader(
      "Content-Type",
      "application/json");

    StaticJsonDocument<512> doc;
    doc["heart_rate"] = beatAvg;
    doc["spo2"]       = 98;
    doc["sdnn"]       = sdnn;
    doc["rmssd"]      = rmssd;
    doc["lf_hf"]      = lfhf;
    doc["msi"]        = msi;
    doc["msi_label"]  = label;
    doc["skin_temp"]  = skinTemp;
    doc["amb_temp"]   = ambTemp;
    doc["humidity"]   = humidity;
    doc["ir_raw"]     =
      (int)particleSensor.getIR();

    String body;
    serializeJson(doc, body);

    int code = http.POST(body);
    if (code == 200) {
      Serial.println(
        "Dashboard: Sent OK ✓");
    } else {
      Serial.print(
        "Dashboard Error: ");
      Serial.println(code);
    }
    http.end();
  } else {
    Serial.println(
      "WiFi: Not connected");
  }
}

// ── SETUP ────────────────────────────
void setup() {
  Serial.begin(115200);
  delay(2000);

  Serial.println();
  Serial.println(
    "================================");
  Serial.println(
    "  STRESS MONITOR — ESP32");
  Serial.println(
    "================================");

  // Build server URL
  serverURL = "http://";
  serverURL += serverIP;
  serverURL +=
    ":5000/api/sensor_input";
  Serial.print("Server: ");
  Serial.println(serverURL);

  // Connect WiFi
  Serial.print("Connecting to: ");
  Serial.println(ssid);
  WiFi.begin(ssid, password);

  int tries = 0;
  while (WiFi.status() !=
         WL_CONNECTED && tries < 20) {
    delay(500);
    Serial.print(".");
    tries++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println();
    Serial.println("WiFi: Connected ✓");
    Serial.print("ESP32 IP: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println();
    Serial.println(
      "WiFi: FAILED - continuing");
    Serial.println(
      "Will still print sensor data");
  }

  // Initialize I2C
  Wire.begin(21, 22);
  Serial.println("I2C: Started");

  // Initialize MAX30102
  Serial.println(
    "Checking MAX30102...");
  if (!particleSensor.begin(
      Wire, I2C_SPEED_STANDARD)) {
    Serial.println(
      "MAX30102: NOT FOUND ✗");
    Serial.println(
      "Check wiring and resistors!");
  } else {
    Serial.println(
      "MAX30102: Found ✓");
    particleSensor.setup(
      60, 4, 2, 100, 411, 4096);
    Serial.println(
      "MAX30102: Configured ✓");
  }

  // Check MAX30205
  Serial.println(
    "Checking MAX30205...");
  float t = readSkinTemp();
  if (t > 25) {
    Serial.print(
      "MAX30205: Found ✓ Temp=");
    Serial.println(t);
  } else {
    Serial.println(
      "MAX30205: NOT FOUND ✗");
    Serial.println(
      "Check wiring!");
  }

  // Check SHT30
  Serial.println(
    "Checking SHT30...");
  float at, h;
  if (readSHT30(at, h)) {
    Serial.print(
      "SHT30: Found ✓ Temp=");
    Serial.print(at);
    Serial.print(" RH=");
    Serial.println(h);
  } else {
    Serial.println(
      "SHT30: NOT FOUND ✗");
    Serial.println(
      "Check wiring!");
  }

  Serial.println(
    "================================");
  Serial.println("System Ready!");
  Serial.println(
    "Place finger on MAX30102");
  Serial.println(
    "================================");
}

// ── LOOP ─────────────────────────────
void loop() {
  long irValue =
    particleSensor.getIR();

  // Detect heartbeat
  if (checkForBeat(irValue)) {
    long now   = millis();
    long delta = now - lastBeat;
    lastBeat   = now;

    beatsPerMinute =
      60.0 / (delta / 1000.0);

    if (beatsPerMinute > 20 &&
        beatsPerMinute < 255) {

      rates[rateSpot++] =
        (byte)beatsPerMinute;
      rateSpot %= RATE_SIZE;

      beatAvg = 0;
      for (byte x = 0;
           x < RATE_SIZE; x++)
        beatAvg += rates[x];
      beatAvg /= RATE_SIZE;

      // Store IBI value
      if (delta > 300 &&
          delta < 2000) {
        if (ibi_count < 300) {
          ibi[ibi_count++] =
            (float)delta;
        } else {
          for (int i = 0;
               i < 299; i++)
            ibi[i] = ibi[i+1];
          ibi[299] = (float)delta;
        }
      }
    }
  }

  // Send every 3 seconds
  if (millis() - lastSend > 3000) {
    lastSend = millis();
    sendData();
  }
}