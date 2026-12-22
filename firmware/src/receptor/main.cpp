// CompostIOT — Nodo Receptor / Gateway (TTGO LoRa32 V2.1_1.6, SX1278 433 MHz)
//
// - Recepción LoRa continua (el SX1278 guarda el paquete aunque loop() esté ocupado).
// - Valida prefijo CIOT|v1 y CRC-16; muestra los datos en la OLED.
// - Serial 115200: cada trama válida sale sola en su línea como
//       <trama> RSSI=<rssi>
//   (formato que acepta backend/cmd/serial-bridge). Todo lo demás empieza por '#'.
// - WiFi opcional (src/receptor/secrets.h): POST JSON a /api/v1/ingest/readings
//   con cabecera X-Device-Key, desde una tarea aparte (ver uplink.cpp).
// - Copia CSV en microSD si hay tarjeta.
//
// IMPORTANTE: si el receptor tiene WiFi configurado NO ejecutes al mismo tiempo el
// serial-bridge en el PC, o cada lectura se registrará dos veces.

#include <Arduino.h>
#include <FS.h>
#include <SD.h>
#include <SPI.h>
#include <U8g2lib.h>
#include <Wire.h>
#include <esp_sleep.h>
#include <time.h>

#include "ciot_board.h"
#include "ciot_calc.h"
#include "ciot_frame.h"
#include "ciot_json.h"
#include "ciot_radio.h"
#include "config.h"
#include "uplink.h"

#if OLED_ROTATION == 2
#define CIOT_OLED_ROT U8G2_R2
#elif OLED_ROTATION == 0
#define CIOT_OLED_ROT U8G2_R0
#else
#error "OLED_ROTATION debe ser 0 o 2"
#endif
static U8G2_SSD1306_128X64_NONAME_F_HW_I2C oled(CIOT_OLED_ROT, U8X8_PIN_NONE, PIN_OLED_SCL, PIN_OLED_SDA);
static SPIClass sdSPI(HSPI);

static bool oledOk = false;
static bool loraOk = false;
static bool sdOk = false;

// Última lectura válida y estado del último paquete
static bool haveReading = false;
static CiotReading last = {};
static int lastRssi = 0;
static float lastSnr = 0;
static uint32_t lastRxMs = 0;
static bool lastPacketOk = true;
static uint32_t rxOk = 0;
static uint32_t rxBad = 0;
static uint32_t ledOffAt = 0;

#if RECEPTOR_BATTERY
// Batería del receptor
static bool battOk = false;
static float battV = 0;
static uint8_t battLowCount = 0;

static void readBattery() {
  uint32_t sum = 0;
  for (int i = 0; i < RX_BATT_SAMPLES; i++) {
    sum += analogReadMilliVolts(PIN_BATT_ADC);
    delayMicroseconds(200);
  }
  float v_adc = static_cast<float>(sum) / static_cast<float>(RX_BATT_SAMPLES) / 1000.0f;
  battV = ciot_divider_source_v(v_adc, RX_BATT_DIVIDER_RATIO);
  battOk = battV > 2.5f && battV < 4.5f;  // fuera de rango: sin batería o ADC inválido
}
#endif

// ---------------------------------------------------------------------------
// OLED
// ---------------------------------------------------------------------------
static bool oledBegin() {
  Wire.begin(PIN_OLED_SDA, PIN_OLED_SCL);
  Wire.beginTransmission(OLED_I2C_ADDR);
  if (Wire.endTransmission() != 0) return false;
  oled.setI2CAddress(OLED_I2C_ADDR << 1);
  oled.begin();
  oled.setBusClock(400000);
  oled.enableUTF8Print();
  return true;
}

static void drawBoot(const char *status) {
  if (!oledOk) return;
  oled.clearBuffer();
  oled.setFont(u8g2_font_6x10_tf);
  oled.drawUTF8(0, 10, "CompostIOT · Receptor");
  oled.setFont(u8g2_font_9x15B_tf);
  oled.drawUTF8(0, 30, "Gateway");
  oled.setFont(u8g2_font_6x10_tf);
  oled.drawUTF8(0, 44, "LoRa 433 MHz SF9");
  oled.drawUTF8(0, 60, status);
  oled.sendBuffer();
}

static void uplinkText(char *out, size_t size) {
  switch (uplink_state()) {
    case UPLINK_DISABLED: snprintf(out, size, "Solo USB"); break;
    case UPLINK_NO_WIFI: snprintf(out, size, "WiFi --"); break;
    case UPLINK_IDLE: snprintf(out, size, "WiFi OK"); break;
    case UPLINK_OK: snprintf(out, size, "Srv OK"); break;
    case UPLINK_RETRY: snprintf(out, size, "RETRY q%d", uplink_pending()); break;
    case UPLINK_REJECTED: snprintf(out, size, "Srv %d", uplink_last_http_code()); break;
  }
}

static void drawStatus() {
  if (!oledOk) return;
  char line[40];
  oled.clearBuffer();
  oled.setFont(u8g2_font_6x10_tf);

  if (!haveReading) {
    oled.drawUTF8(0, 9, "Receptor CompostIOT");
    oled.drawHLine(0, 12, 128);
    oled.setFont(u8g2_font_7x14B_tf);
    oled.drawUTF8(0, 32, loraOk ? "Esperando..." : "LoRa ERROR");
    oled.setFont(u8g2_font_6x10_tf);
    oled.drawUTF8(0, 46, loraOk ? "433 MHz SF9 BW125" : "Revisar antena/pines");
  } else {
    // Encabezado: nodo + secuencia + OK / CRC!
    snprintf(line, sizeof(line), "%s #%u", last.node_id, static_cast<unsigned>(last.seq));
    oled.drawUTF8(0, 9, line);
    const char *st = lastPacketOk ? "OK" : "CRC!";
    int w = oled.getUTF8Width(st) + 4;
    if (lastPacketOk) {
      oled.drawUTF8(128 - w + 2, 9, st);
    } else {
      oled.drawRBox(128 - w, 0, w, 11, 2);
      oled.setDrawColor(0);
      oled.drawUTF8(128 - w + 2, 9, st);
      oled.setDrawColor(1);
    }
    oled.drawHLine(0, 12, 128);

    oled.setFont(u8g2_font_7x14B_tf);
    snprintf(line, sizeof(line), "T %.1f °C", last.temp_c);
    oled.drawUTF8(0, 27, line);

    oled.setFont(u8g2_font_6x10_tf);
    if (last.has_ph) {
      snprintf(line, sizeof(line), "H %.1f%%  pH %.2f", last.hum_pct, last.ph);
    } else {
      snprintf(line, sizeof(line), "H %.1f%%  pH --", last.hum_pct);
    }
    oled.drawUTF8(0, 39, line);
    snprintf(line, sizeof(line), "RSSI %d  SNR %.1f", lastRssi, lastSnr);
    oled.drawUTF8(0, 51, line);
  }

  // Línea inferior: estado del envío al servidor + antigüedad de la lectura
  uplinkText(line, sizeof(line));
#if RECEPTOR_BATTERY
  // Con batería, la línea alterna cada 2 s entre el estado del servidor y el voltaje.
  if ((millis() / 2000UL) % 2UL == 1UL) {
    if (battOk) {
      snprintf(line, sizeof(line), battLowCount > 0 ? "BAT BAJA %.2fV" : "Bat %.2fV", battV);
    } else {
      snprintf(line, sizeof(line), "Bat --");
    }
  }
#endif
  oled.drawUTF8(0, 63, line);
  if (haveReading) {
    unsigned long ago = (millis() - lastRxMs) / 1000UL;
    if (ago < 1000) {
      snprintf(line, sizeof(line), "hace %lus", ago);
    } else {
      snprintf(line, sizeof(line), "hace %lum", ago / 60UL);
    }
    oled.drawUTF8(128 - oled.getUTF8Width(line), 63, line);
  }
  oled.sendBuffer();
}

// ---------------------------------------------------------------------------
// microSD
// ---------------------------------------------------------------------------
static bool sdBegin() {
#if SD_LOG_ENABLED
  sdSPI.begin(PIN_SD_SCK, PIN_SD_MISO, PIN_SD_MOSI, PIN_SD_CS);
  return SD.begin(PIN_SD_CS, sdSPI, 4000000);
#else
  return false;
#endif
}

static void sdLog(const CiotReading &r, int rssi, float snr, const char *frame) {
#if SD_LOG_ENABLED
  if (!sdOk) sdOk = sdBegin();
  if (!sdOk) return;
  File f = SD.open(SD_LOG_FILE, FILE_APPEND);
  if (!f) {
    diag("microSD: no se pudo abrir %s (se reintentara)", SD_LOG_FILE);
    SD.end();
    sdOk = false;
    return;
  }
  if (f.size() == 0) f.println("fecha_hora,uptime_s,node_id,seq,temp_c,hum_pct,ph,pwr,batt_v,rssi,snr,trama");

  char when[32] = "";
  struct tm tmNow;
  if (getLocalTime(&tmNow, 0)) strftime(when, sizeof(when), "%Y-%m-%dT%H:%M:%S-05:00", &tmNow);
  char ph[12] = "NA";
  char batt[12] = "NA";
  if (r.has_ph) snprintf(ph, sizeof(ph), "%.2f", r.ph);
  if (r.has_batt) snprintf(batt, sizeof(batt), "%.2f", r.batt_v);
  f.printf("%s,%lu,%s,%u,%.1f,%.1f,%s,%c,%s,%d,%.1f,%s\n", when, static_cast<unsigned long>(millis() / 1000UL),
           r.node_id, static_cast<unsigned>(r.seq), r.temp_c, r.hum_pct, ph, r.on_battery ? 'B' : 'M', batt, rssi,
           snr, frame);
  f.close();
#else
  (void)r;
  (void)rssi;
  (void)snr;
  (void)frame;
#endif
}

// ---------------------------------------------------------------------------
// Recepción
// ---------------------------------------------------------------------------
static void handlePacket() {
  int size = LoRa.parsePacket();
  if (size <= 0) {
    // DIO0 activo sin paquete válido: error de CRC a nivel de radio.
    int rssi = LoRa.packetRssi();
    LoRa.receive();
    rxBad++;
    lastPacketOk = false;
    diag("paquete descartado: CRC de radio invalido RSSI=%d (malos: %lu)", rssi, static_cast<unsigned long>(rxBad));
    return;
  }

  char buf[CIOT_FRAME_MAX + 1];
  size_t n = 0;
  while (LoRa.available()) {
    int c = LoRa.read();
    if (n < CIOT_FRAME_MAX) buf[n++] = static_cast<char>(c);
  }
  buf[n] = '\0';
  int rssi = LoRa.packetRssi();
  float snr = LoRa.packetSnr();
  LoRa.receive();  // volver a escuchar cuanto antes

  CiotReading r;
  CiotStatus st = ciot_parse_frame(buf, n, &r);
  if (st != CIOT_OK) {
    rxBad++;
    lastPacketOk = false;
    // Mostrar el contenido sin caracteres de control (nunca empieza por CIOT: lleva '#').
    for (size_t i = 0; i < n; i++) {
      if (buf[i] < 0x20 || buf[i] > 0x7E) buf[i] = '?';
    }
    diag("paquete descartado (%s) len=%u RSSI=%d SNR=%.1f: %s", ciot_status_str(st), static_cast<unsigned>(n), rssi,
         snr, buf);
    return;
  }

  // Trama válida: recortar espacios de los extremos (ciot_parse_frame ya los ignoró).
  const char *start = buf;
  size_t len = n;
  while (len > 0 && (*start == ' ' || *start == '\r' || *start == '\n' || *start == '\t')) {
    start++;
    len--;
  }
  while (len > 0 && (start[len - 1] == ' ' || start[len - 1] == '\r' || start[len - 1] == '\n' || start[len - 1] == '\t')) {
    len--;
  }
  char frame[CIOT_FRAME_MAX + 1];
  memcpy(frame, start, len);
  frame[len] = '\0';

  char line[CIOT_FRAME_MAX + 24];
  snprintf(line, sizeof(line), "%s RSSI=%d", frame, rssi);
  serial_line(line);

  rxOk++;
  last = r;
  lastRssi = rssi;
  lastSnr = snr;
  lastRxMs = millis();
  lastPacketOk = true;
  haveReading = true;
  digitalWrite(PIN_LED, HIGH);
  ledOffAt = millis() + 150;

  if (uplink_enabled()) {
    char json[240];
    if (ciot_build_ingest_json(r, rssi, json, sizeof(json)) > 0) {
      uplink_enqueue(json);
    } else {
      diag("ERROR: JSON demasiado grande, no se envia");
    }
  }
  sdLog(r, rssi, snr, frame);
  drawStatus();
}

// ---------------------------------------------------------------------------
// setup / loop
// ---------------------------------------------------------------------------
void setup() {
#if RECEPTOR_BATTERY
  setCpuFrequencyMhz(RX_BATT_CPU_MHZ);
#endif
  Serial.begin(115200);
  delay(50);
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, LOW);
  serial_line("");
  diag("CompostIOT Receptor | LoRa 433 MHz SF9 BW125 CR4/5 sync 0x%02X%s", LORA_SYNC_WORD,
       RECEPTOR_BATTERY ? " | bateria 2x18650" : "");
#if RECEPTOR_BATTERY
  analogReadResolution(12);
  analogSetPinAttenuation(PIN_BATT_ADC, ADC_11db);
  readBattery();
  diag("bateria receptor: %s", battOk ? String(battV, 2).c_str() : "no detectada (solo USB)");
#endif

  oledOk = oledBegin();
  if (!oledOk) diag("OLED no detectada en I2C 0x3C (SDA %d, SCL %d). Se continua sin pantalla.", PIN_OLED_SDA, PIN_OLED_SCL);
  drawBoot("Iniciando...");

  loraOk = ciot_radio_begin();
  if (loraOk) {
    pinMode(PIN_LORA_DIO0, INPUT);
    LoRa.receive();  // modo RX continuo, DIO0 = RxDone
    diag("LoRa OK, escuchando");
  } else {
    diag("ERROR: LoRa no inicia. Revisar antena y pines (CS %d, RST %d, DIO0 %d).", PIN_LORA_CS, PIN_LORA_RST,
         PIN_LORA_DIO0);
    drawBoot("LoRa ERROR: antena?");
    delay(2000);
  }

  sdOk = sdBegin();
  diag("microSD: %s", sdOk ? "OK (registro CSV activo)" : "no detectada (se continua sin registro)");

  uplink_begin();
  if (!uplink_enabled()) diag("WiFi deshabilitado (sin secrets.h): usar serial-bridge en el PC");
  drawStatus();
}

void loop() {
  static uint32_t lastDraw = 0;
  static uint32_t lastLoraRetry = 0;
#if RECEPTOR_BATTERY
  static uint32_t lastBatt = 0;
  static uint32_t lastBattLog = 0;
  if (millis() - lastBatt >= RX_BATT_READ_MS) {
    lastBatt = millis();
    readBattery();
    if (millis() - lastBattLog >= RX_BATT_LOG_MS) {
      lastBattLog = millis();
      if (battOk) diag("bateria receptor %.2f V", battV);
    }
    if (ciot_batt_cutoff_update(battV, battOk, RX_BATT_CUTOFF_V, RX_BATT_CUTOFF_COUNT, &battLowCount)) {
      diag("BATERIA AGOTADA (%.2f V): el receptor se apaga para proteger las celdas. Cargar y pulsar RST.", battV);
      if (oledOk) {
        oled.clearBuffer();
        oled.setFont(u8g2_font_6x10_tf);
        oled.drawUTF8(0, 20, "BATERIA AGOTADA");
        oled.drawUTF8(0, 40, "Cargar y pulsar RST");
        oled.sendBuffer();
        delay(5000);
        oled.setPowerSave(1);
      }
      if (loraOk) LoRa.sleep();
      Serial.flush();
      esp_sleep_disable_wakeup_source(ESP_SLEEP_WAKEUP_ALL);
      esp_deep_sleep_start();
    }
  }
#endif

  if (loraOk) {
    if (digitalRead(PIN_LORA_DIO0) == HIGH) handlePacket();
  } else if (millis() - lastLoraRetry > 5000) {
    lastLoraRetry = millis();
    loraOk = ciot_radio_begin();
    if (loraOk) {
      pinMode(PIN_LORA_DIO0, INPUT);
      LoRa.receive();
      diag("LoRa OK tras reintento, escuchando");
    }
  }

  if (ledOffAt != 0 && static_cast<int32_t>(millis() - ledOffAt) >= 0) {
    digitalWrite(PIN_LED, LOW);
    ledOffAt = 0;
  }

  if (millis() - lastDraw >= 1000) {
    lastDraw = millis();
    drawStatus();
  }
  delay(2);
}
