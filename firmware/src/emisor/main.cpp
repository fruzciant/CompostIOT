// CompostIOT — Nodo Emisor (TTGO LoRa32 V2.1_1.6, SX1278 433 MHz)
//
// Ciclo: lee DS18B20 + higrómetro resistivo (IO12 lo alimenta solo al medir) + pH CWT-Soil-PH-V5 (opcional) -> arma la trama
// CIOT|v1|...*CRC16 -> la transmite por LoRa -> la imprime por Serial (115200)
// -> la agrega como fila CSV en la microSD (si hay tarjeta).
//
// Salida serial: las tramas salen solas en su línea (empiezan por "CIOT|");
// todo lo demás es diagnóstico y empieza por '#'.
//
// Comandos por monitor serial: t = alternar modo prueba, e = enviar ahora,
// c = lectura de calibración, ? = ayuda.

#include <Arduino.h>
#include <FS.h>
#include <Preferences.h>
#include <SD.h>
#include <SPI.h>
#include <U8g2lib.h>
#include <Wire.h>
#include <esp_sleep.h>

#include "config.h"  // antes de ciot_radio.h (define LORA_TX_POWER_DBM)
#include "ciot_board.h"
#include "ciot_calc.h"
#include "ciot_frame.h"
#include "ciot_radio.h"
#include "sensors.h"

// ---------------------------------------------------------------------------
// Estado
// ---------------------------------------------------------------------------
#if OLED_ROTATION == 2
#define CIOT_OLED_ROT U8G2_R2
#elif OLED_ROTATION == 0
#define CIOT_OLED_ROT U8G2_R0
#else
#error "OLED_ROTATION debe ser 0 o 2"
#endif
static U8G2_SSD1306_128X64_NONAME_F_HW_I2C oled(CIOT_OLED_ROT, U8X8_PIN_NONE, PIN_OLED_SCL, PIN_OLED_SDA);
static SPIClass sdSPI(HSPI);
static Preferences prefs;

// Variables que sobreviven al deep sleep (modo batería).
static const uint32_t RTC_MAGIC = 0xC1070001;
RTC_DATA_ATTR static uint32_t rtcMagic = 0;
RTC_DATA_ATTR static uint16_t rtcSeq = 0;
RTC_DATA_ATTR static bool rtcTestMode = false;
#if POWER_BATTERY
RTC_DATA_ATTR static bool rtcSdPresent = false;  // ¿había microSD al arrancar en frío?
RTC_DATA_ATTR static uint8_t rtcLowCount = 0;    // lecturas seguidas bajo BATT_CUTOFF_V
#endif

enum TxStatus { TX_NONE, TX_OK, TX_FAIL, TX_SKIPPED_SENSOR, TX_NO_RADIO };

static uint16_t seq = 0;
static bool testMode = CIOT_TEST_MODE;
static bool oledOk = false;
static bool loraOk = false;
static bool sdOk = false;
static bool haveData = false;
static SensorData lastData = {};
static TxStatus lastStatus = TX_NONE;
static bool txActive = false;
static uint32_t lastCycleMs = 0;
static uint32_t lastTxMs = 0;
static bool forceCycle = true;  // primera medición inmediata

static uint32_t intervalMs() { return (testMode ? TX_INTERVAL_TEST_S : TX_INTERVAL_S) * 1000UL; }

// ---------------------------------------------------------------------------
// Serial (diagnóstico siempre con prefijo '#')
// ---------------------------------------------------------------------------
static void diag(const char *fmt, ...) {
  char buf[200];
  va_list args;
  va_start(args, fmt);
  vsnprintf(buf, sizeof(buf), fmt, args);
  va_end(args);
  Serial.print("# ");
  Serial.println(buf);
}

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

static void drawBoot(int windowLeftS) {
  if (!oledOk) return;
  oled.clearBuffer();
  oled.setFont(u8g2_font_6x10_tf);
  oled.drawUTF8(0, 10, "CompostIOT · Emisor");
  oled.setFont(u8g2_font_9x15B_tf);
  oled.drawUTF8(0, 30, NODE_ID);
  oled.setFont(u8g2_font_6x10_tf);
  oled.drawUTF8(0, 44, "LoRa 433 MHz SF9");
  char line[32];
  if (windowLeftS > 0) {
    snprintf(line, sizeof(line), "BOOT=modo prueba %ds", windowLeftS);
    oled.drawUTF8(0, 60, line);
  } else if (testMode) {
    oled.drawUTF8(0, 60, "MODO PRUEBA (30 s)");
  }
  oled.sendBuffer();
}

static void drawStatus() {
  if (!oledOk) return;
  char line[40];
  oled.clearBuffer();

  // Encabezado: nodo + secuencia + indicador TX
  oled.setFont(u8g2_font_6x10_tf);
  snprintf(line, sizeof(line), "%s #%u", NODE_ID, static_cast<unsigned>(seq));
  oled.drawUTF8(0, 9, line);
  bool showTx = txActive || (lastStatus == TX_OK && millis() - lastTxMs < 1500);
  if (showTx) {
    oled.drawRBox(106, 0, 22, 11, 2);
    oled.setDrawColor(0);
    oled.drawStr(111, 9, "TX");
    oled.setDrawColor(1);
  }
  oled.drawHLine(0, 12, 128);

  // Temperatura y humedad en letra grande
  oled.setFont(u8g2_font_7x14B_tf);
  if (!haveData) {
    oled.drawUTF8(0, 28, "Midiendo...");
  } else {
    if (lastData.temp_ok) {
      snprintf(line, sizeof(line), "T %.1f °C", lastData.temp_c);
    } else {
      snprintf(line, sizeof(line), "T ERROR");
    }
    oled.drawUTF8(0, 28, line);
    snprintf(line, sizeof(line), "H %.1f %%", lastData.hum_pct);
    oled.drawUTF8(0, 43, line);
  }

  // pH y alimentación
  oled.setFont(u8g2_font_6x10_tf);
  if (haveData) {
    if (lastData.ph_ok) {
      snprintf(line, sizeof(line), "pH %.1f", lastData.ph);  // la trama lleva 2 decimales
    } else {
      snprintf(line, sizeof(line), "pH --");
    }
    oled.drawUTF8(0, 53, line);
  }
#if POWER_BATTERY
  if (haveData && lastData.batt_ok) {
    snprintf(line, sizeof(line), "Bat %.2fV", lastData.batt_v);
  } else {
    snprintf(line, sizeof(line), "Bat --");
  }
#else
  snprintf(line, sizeof(line), "Red 5V");
#endif
  oled.drawUTF8(128 - oled.getUTF8Width(line), 53, line);

  // Estado del último envío + tiempo al próximo
  const char *st = "";
  switch (lastStatus) {
    case TX_NONE: st = "--"; break;
    case TX_OK: st = "TX OK"; break;
    case TX_FAIL: st = "TX FALLO"; break;
    case TX_SKIPPED_SENSOR: st = "SIN TX:T"; break;
    case TX_NO_RADIO: st = "LoRa ERR"; break;
  }
  oled.drawUTF8(0, 64, st);
  uint32_t elapsed = millis() - lastCycleMs;
  uint32_t left = elapsed >= intervalMs() ? 0 : (intervalMs() - elapsed) / 1000UL;
  snprintf(line, sizeof(line), testMode ? "PRUEBA %lus" : "prox %lus", static_cast<unsigned long>(left));
  oled.drawUTF8(128 - oled.getUTF8Width(line), 64, line);

  oled.sendBuffer();
}

static void drawMessage(const char *l1, const char *l2) {
  if (!oledOk) return;
  oled.clearBuffer();
  oled.setFont(u8g2_font_6x10_tf);
  oled.drawUTF8(0, 10, "CompostIOT · Emisor");
  oled.drawUTF8(0, 30, l1);
  oled.drawUTF8(0, 44, l2);
  oled.sendBuffer();
}

// ---------------------------------------------------------------------------
// microSD (bus HSPI propio)
// ---------------------------------------------------------------------------
static bool sdBegin() {
#if SD_LOG_ENABLED
  sdSPI.begin(PIN_SD_SCK, PIN_SD_MISO, PIN_SD_MOSI, PIN_SD_CS);
  return SD.begin(PIN_SD_CS, sdSPI, 4000000);
#else
  return false;
#endif
}

static void sdLog(const SensorData &d, bool txOk, const char *frame) {
#if SD_LOG_ENABLED
#if POWER_BATTERY
  // Con batería no se reintenta una tarjeta que no estaba al arrancar (cada intento cuesta energía).
  if (!sdOk && !rtcSdPresent) return;
#endif
  if (!sdOk) sdOk = sdBegin();  // por si insertaron la tarjeta después
  if (!sdOk) return;
  File f = SD.open(SD_LOG_FILE, FILE_APPEND);
  if (!f) {
    diag("microSD: no se pudo abrir %s (se reintentara)", SD_LOG_FILE);
    SD.end();
    sdOk = false;
    return;
  }
  if (f.size() == 0) {
    f.println("uptime_s,seq,temp_c,hum_pct,ph,pwr,batt_v,hum_raw,ph_v,tx_ok,trama");
  }
  char ph[12] = "NA";
  char batt[12] = "NA";
  if (d.ph_ok) snprintf(ph, sizeof(ph), "%.2f", d.ph);
  if (d.batt_ok) snprintf(batt, sizeof(batt), "%.2f", d.batt_v);
  f.printf("%lu,%u,%.1f,%.1f,%s,%c,%s,%d,%.3f,%d,%s\n", static_cast<unsigned long>(millis() / 1000UL),
           static_cast<unsigned>(seq), d.temp_c, d.hum_pct, ph, POWER_BATTERY ? 'B' : 'M', batt, d.hum_raw,
           d.ph_v, txOk ? 1 : 0, frame);
  f.close();
#else
  (void)d;
  (void)txOk;
  (void)frame;
#endif
}

// ---------------------------------------------------------------------------
// Secuencia persistente
// ---------------------------------------------------------------------------
static void seqLoad(bool wokeFromSleep) {
  if (wokeFromSleep && rtcMagic == RTC_MAGIC) {
    seq = rtcSeq;
    testMode = rtcTestMode;
    return;
  }
#if SEQ_PERSIST_NVS
  prefs.begin("ciot", true);
  seq = prefs.getUShort("seq", 0);
  prefs.end();
#endif
}

static void seqSave() {
  rtcMagic = RTC_MAGIC;
  rtcSeq = seq;
  rtcTestMode = testMode;
#if SEQ_PERSIST_NVS
  prefs.begin("ciot", false);
  prefs.putUShort("seq", seq);
  prefs.end();
#endif
}

// ---------------------------------------------------------------------------
// Ciclo de medición y envío
// ---------------------------------------------------------------------------
static void runCycle() {
  lastCycleMs = millis();
  SensorData d = sensors_read();
  lastData = d;
  haveData = true;

  diag("lectura T=%s%.2f H=%.1f%% (raw=%d) pH=%s (ph_v=%.3f V)%s", d.temp_ok ? "" : "ERROR ", d.temp_c, d.hum_pct,
       d.hum_raw, d.ph_ok ? String(d.ph, 2).c_str() : "NA", d.ph_v, PH_ENABLED ? "" : " [pH deshabilitado]");

  // Sin alimentación en el YL-38, AO cae a 0 V y parecería 100 % de humedad: avisar en el serial.
  if (d.hum_raw < CIOT_ADC_RAW_FLOOR)
    diag("ADVERTENCIA humedad: AO en 0 V. Revisar cable IO12 -> VCC y AO -> IO36, o puntas en corto. El 100 %% puede ser falso.");

  if (!d.temp_ok) {
    lastStatus = TX_SKIPPED_SENSOR;
    diag("ERROR DS18B20: sin lectura valida (-127/85 o fuera de rango). Revisar sonda y pull-up 4.7k en GPIO%d. No se transmite.",
         PIN_DS18B20);
    sdLog(d, false, "SIN_TRAMA");
    return;
  }

  CiotReading r = {};
  strncpy(r.node_id, NODE_ID, CIOT_NODE_ID_MAX);
  r.seq = seq;
  r.temp_c = d.temp_c;
  r.hum_pct = d.hum_pct;
  r.has_ph = d.ph_ok;
  r.ph = d.ph;
  r.on_battery = POWER_BATTERY;
  r.has_batt = d.batt_ok;
  r.batt_v = d.batt_v;

  char frame[CIOT_FRAME_MAX];
  int n = ciot_format_frame(&r, frame, sizeof(frame));
  if (n < 0) {
    lastStatus = TX_FAIL;
    diag("ERROR: no se pudo construir la trama (revisar NODE_ID en config.h: solo A-Z, 0-9 y '-')");
    return;
  }

  if (!loraOk) loraOk = ciot_radio_begin();  // reintento por si falló al arrancar
  bool ok = false;
  if (loraOk) {
    txActive = true;
    drawStatus();
    digitalWrite(PIN_LED, HIGH);
    LoRa.beginPacket();
    LoRa.write(reinterpret_cast<const uint8_t *>(frame), static_cast<size_t>(n));
    ok = LoRa.endPacket() == 1;  // bloquea durante el tiempo en aire (~0.4 s a SF9)
    digitalWrite(PIN_LED, LOW);
    txActive = false;
    lastStatus = ok ? TX_OK : TX_FAIL;
  } else {
    lastStatus = TX_NO_RADIO;
  }
  lastTxMs = millis();

  Serial.println(frame);  // la trama, sola en su línea
  if (!ok) diag("ERROR: la trama #%u no se pudo transmitir por LoRa", static_cast<unsigned>(seq));

  sdLog(d, ok, frame);
  seq++;  // 65535 -> 0 automáticamente (uint16_t)
  seqSave();
}

// ---------------------------------------------------------------------------
// Modo batería: deep sleep entre envíos (o indefinido si la batería está agotada)
// ---------------------------------------------------------------------------
#if POWER_BATTERY
static void goToSleep(bool batteryCutoff) {
  uint32_t spent = millis() - lastCycleMs;
  uint64_t sleepMs = intervalMs() > spent + 1000 ? intervalMs() - spent : 1000;
  seqSave();
  if (loraOk) LoRa.sleep();
  if (oledOk) oled.setPowerSave(1);
  digitalWrite(PIN_SOIL_PWR, LOW);
  gpio_hold_en(static_cast<gpio_num_t>(PIN_SOIL_PWR));  // mantener IO12 en BAJO durante el sueño
  gpio_deep_sleep_hold_en();
  if (batteryCutoff) {
    diag("BATERIA AGOTADA (%.2f V < %.2f V en %u lecturas seguidas): el nodo se apaga para proteger las celdas.",
         lastData.batt_v, BATT_CUTOFF_V, static_cast<unsigned>(BATT_CUTOFF_COUNT));
    diag("Cargar o cambiar las celdas y pulsar RST.");
    Serial.flush();
    esp_sleep_disable_wakeup_source(ESP_SLEEP_WAKEUP_ALL);  // sin temporizador: solo RST o reconexión
    esp_deep_sleep_start();
  }
  diag("deep sleep %lu s", static_cast<unsigned long>(sleepMs / 1000ULL));
  Serial.flush();
  esp_sleep_enable_timer_wakeup(sleepMs * 1000ULL);
  esp_deep_sleep_start();
}
#endif

// ---------------------------------------------------------------------------
// Comandos por Serial
// ---------------------------------------------------------------------------
static void printHelp() {
  diag("Comandos: t=alternar modo prueba  e=enviar ahora  c=lectura de calibracion  ?=ayuda");
}

static void handleSerial() {
  while (Serial.available()) {
    char c = static_cast<char>(Serial.read());
    switch (c) {
      case 't':
      case 'T':
        testMode = !testMode;
        rtcTestMode = testMode;
        diag("modo prueba %s (intervalo %lu s)", testMode ? "ACTIVADO" : "desactivado",
             static_cast<unsigned long>(intervalMs() / 1000UL));
        break;
      case 'e':
      case 'E':
        forceCycle = true;
        break;
      case 'c':
      case 'C': {
        int raw;
        float phv;
        sensors_read_raw(&raw, &phv);
        diag("CAL hum_raw=%d (config: SECO=%d MOJADO=%d)  ph_v=%.3f V (%s)", raw, HUM_RAW_DRY, HUM_RAW_WET, phv,
             sensors_ph_line_desc());
        break;
      }
      case '?':
      case 'h':
        printHelp();
        break;
      default:
        break;
    }
  }
}

// ---------------------------------------------------------------------------
// setup / loop
// ---------------------------------------------------------------------------
void setup() {
  sensors_early_init();  // IO12 (VCC higrómetro, pin de arranque) en BAJO cuanto antes
#if POWER_BATTERY
  setCpuFrequencyMhz(BATTERY_CPU_MHZ);
#endif
  Serial.begin(115200);
  delay(50);
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, LOW);
  pinMode(PIN_BOOT_BTN, INPUT_PULLUP);

  bool woke = esp_sleep_get_wakeup_cause() == ESP_SLEEP_WAKEUP_TIMER;
  seqLoad(woke);
#if POWER_BATTERY
  if (!woke) rtcLowCount = 0;  // arranque en frío (RST, batería nueva): reiniciar la cuenta de corte
  // Al despertar por temporizador la OLED no se enciende: sigue en ahorro desde el ciclo anterior.
  const bool useOled = !woke;
#else
  const bool useOled = true;
#endif

  Serial.println();
  diag("CompostIOT Emisor %s | LoRa 433 MHz SF9 BW125 CR4/5 sync 0x%02X | %s", NODE_ID, LORA_SYNC_WORD,
       POWER_BATTERY ? "bateria (deep sleep)" : "toma 5V");

  if (useOled) {
    oledOk = oledBegin();
    if (!oledOk) diag("OLED no detectada en I2C 0x3C (SDA %d, SCL %d). Se continua sin pantalla.", PIN_OLED_SDA, PIN_OLED_SCL);
  }

  // Pantalla de arranque + ventana para activar modo prueba con BOOT (solo en arranque en frío).
  if (!woke) {
    uint32_t t0 = millis();
    while (millis() - t0 < TEST_MODE_WINDOW_MS) {
      int left = static_cast<int>((TEST_MODE_WINDOW_MS - (millis() - t0) + 999) / 1000);
      drawBoot(left);
      if (digitalRead(PIN_BOOT_BTN) == LOW && !testMode) {
        testMode = true;
        diag("BOOT pulsado: modo prueba ACTIVADO (envio cada %d s)", TX_INTERVAL_TEST_S);
        break;
      }
      delay(50);
    }
    drawBoot(0);
    delay(testMode ? 1000 : 200);
  }

  sensors_begin();
  int n = sensors_ds18b20_count();
  diag("pH: %s", PH_ENABLED ? sensors_ph_line_desc() : "deshabilitado (PH_ENABLED 0), se envia NA");
  if (n == 0) diag("ADVERTENCIA: no se detecta DS18B20 en GPIO%d (revisar cableado y pull-up 4.7k)", PIN_DS18B20);

  loraOk = ciot_radio_begin();
  if (!loraOk) {
    diag("ERROR: LoRa no inicia. Revisar antena y pines (CS %d, RST %d, DIO0 %d).", PIN_LORA_CS, PIN_LORA_RST,
         PIN_LORA_DIO0);
    drawMessage("LoRa ERROR", "Revisar antena/pines");
    if (oledOk) delay(2000);
  }
#if POWER_BATTERY
  if (loraOk) LoRa.sleep();  // la radio duerme (0.2 µA) hasta beginPacket(), que la pasa a standby
#endif

#if POWER_BATTERY
  if (!woke) {
    sdOk = sdBegin();
    rtcSdPresent = sdOk;
  } else {
    sdOk = rtcSdPresent && sdBegin();
  }
#else
  sdOk = sdBegin();
#endif
  if (!woke) diag("microSD: %s", sdOk ? "OK (registro CSV activo)" : "no detectada (se continua sin registro)");
  diag("SEQ inicial %u, intervalo %lu s%s", static_cast<unsigned>(seq), static_cast<unsigned long>(intervalMs() / 1000UL),
       testMode ? " [MODO PRUEBA]" : "");
  if (!woke) printHelp();

#if POWER_BATTERY
  runCycle();
  bool cutoff = ciot_batt_cutoff_update(lastData.batt_v, lastData.batt_ok, BATT_CUTOFF_V, BATT_CUTOFF_COUNT,
                                        &rtcLowCount);
  if (lastData.batt_ok && rtcLowCount > 0 && !cutoff) {
    diag("bateria baja: %.2f V (corte a %.2f V)", lastData.batt_v, BATT_CUTOFF_V);
  }
  if (oledOk) {
    drawStatus();
    delay(BATTERY_OLED_ON_MS);
  }
  goToSleep(cutoff);
#endif
}

void loop() {
  static uint32_t lastDraw = 0;
  static uint32_t lastLive = 0;

  handleSerial();

  if (forceCycle || millis() - lastCycleMs >= intervalMs()) {
    forceCycle = false;
    runCycle();
    drawStatus();
  }

  // Diagnóstico en vivo (solo modo prueba) para calibrar humedad y pH.
  if (testMode && millis() - lastLive >= 2000) {
    lastLive = millis();
    int raw;
    float phv;
    sensors_read_raw(&raw, &phv);
    diag("CAL hum_raw=%d ph_v=%.3f V", raw, phv);
  }

  if (millis() - lastDraw >= 1000) {
    lastDraw = millis();
    drawStatus();
  }
  delay(10);
}
