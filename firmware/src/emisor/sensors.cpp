// sensors.cpp — DS18B20, higrómetro resistivo (YL-69/FC-28 + YL-38), pH CWT-Soil-PH-V5 y batería.
// Las conversiones (divisor, recta de pH, % de humedad) están en lib/ciot_calc (probadas en el PC).
#include "sensors.h"

#include <DallasTemperature.h>
#include <OneWire.h>
#include <esp_sleep.h>

#include "ciot_board.h"
#include "ciot_calc.h"
#include "config.h"

static OneWire oneWire(PIN_DS18B20);
static DallasTemperature ds18b20(&oneWire);

static CiotPhLine phLine = {PH_SLOPE_PER_V, PH_OFFSET};
static char phLineDesc[80];

void sensors_early_init() {
  gpio_hold_dis(static_cast<gpio_num_t>(PIN_SOIL_PWR));  // por si venía retenido del deep sleep
  // IO12 es pin de arranque (MTDI): BAJO = flash a 3.3 V. Se mantiene como salida en BAJO
  // y solo sube durante la medición de humedad.
  digitalWrite(PIN_SOIL_PWR, LOW);
  pinMode(PIN_SOIL_PWR, OUTPUT);
  digitalWrite(PIN_SOIL_PWR, LOW);
}

void sensors_begin() {
  sensors_early_init();
  analogReadResolution(12);
  analogSetPinAttenuation(PIN_SOIL_ADC, ADC_11db);  // rango ~0.15..3.1 V
  analogSetPinAttenuation(PIN_PH_ADC, ADC_11db);
  analogSetPinAttenuation(PIN_BATT_ADC, ADC_11db);
  pinMode(PIN_SPARE_ADC, INPUT);  // GPIO34 libre (solo entrada)

  ds18b20.begin();
  ds18b20.setResolution(DS18B20_RESOLUTION_BITS);
  // Con batería la conversión (≤ 750 ms a 12 bit) se espera en light-sleep (0.8 mA)
  // en vez de en espera activa; la resolución y los reintentos no cambian.
  ds18b20.setWaitForConversion(!POWER_BATTERY);

  phLine.slope = PH_SLOPE_PER_V;
  phLine.offset = PH_OFFSET;
  const char *origin = "fabrica";
#if PH_CAL_ENABLED
  CiotPhLine cal;
  if (ciot_ph_line_two_point(PH_CAL_V1, PH_CAL_PH1, PH_CAL_V2, PH_CAL_PH2, &cal)) {
    phLine = cal;
    origin = "calibracion 2 puntos";
  } else {
    origin = "fabrica (PH_CAL invalida, revisar config.h)";
  }
#endif
  snprintf(phLineDesc, sizeof(phLineDesc), "pH = %.3f * V + %.3f [%s]", phLine.slope, phLine.offset, origin);
}

int sensors_ds18b20_count() { return ds18b20.getDeviceCount(); }

const char *sensors_ph_line_desc() { return phLineDesc; }

static int average_raw(uint8_t pin, int samples) {
  uint32_t sum = 0;
  for (int i = 0; i < samples; i++) {
    sum += analogRead(pin);
    delayMicroseconds(200);
  }
  return static_cast<int>(sum / static_cast<uint32_t>(samples));
}

// analogReadMilliVolts usa la calibración de fábrica (eFuse) del ADC, pero nunca baja de ~0.14 V:
// el promedio crudo dice si de verdad hay señal (ver ciot_adc_v_or_zero).
static float average_volts(uint8_t pin, int samples) {
  int raw = average_raw(pin, samples);
  uint32_t sum = 0;
  for (int i = 0; i < samples; i++) {
    sum += analogReadMilliVolts(pin);
    delayMicroseconds(200);
  }
  return ciot_adc_v_or_zero(raw, static_cast<float>(sum) / static_cast<float>(samples) / 1000.0f);
}

#if POWER_BATTERY
// Duerme el ESP32 en light-sleep (RAM, GPIO y periféricos se conservan) durante ms.
static void light_sleep_ms(uint32_t ms) {
  Serial.flush();
  esp_sleep_enable_timer_wakeup(static_cast<uint64_t>(ms) * 1000ULL);
  esp_light_sleep_start();
}
#endif

static bool read_temperature(float *out) {
  for (int attempt = 0; attempt < TEMP_READ_RETRIES; attempt++) {
    if (ds18b20.getDeviceCount() == 0) ds18b20.begin();  // reintentar detección
    ds18b20.requestTemperatures();
#if POWER_BATTERY
    // Tiempo máximo de conversión de la hoja de datos para la resolución configurada.
    light_sleep_ms(DallasTemperature::millisToWaitForConversion(DS18B20_RESOLUTION_BITS));
#endif
    float t = ds18b20.getTempCByIndex(0);
    // -127 = sensor desconectado; 85.0 exacto = valor de encendido (no hubo conversión).
    bool invalid = (t == DEVICE_DISCONNECTED_C) || (t == 85.0f) ||
                   (t < TEMP_MIN_VALID_C) || (t > TEMP_MAX_VALID_C);
    if (!invalid) {
      *out = t;
      return true;
    }
    delay(100);
  }
  return false;
}

// Enciende el higrómetro solo durante la medición (menos corrosión de la horquilla).
static int read_humidity_raw() {
  digitalWrite(PIN_SOIL_PWR, HIGH);
  delay(HUM_POWER_SETTLE_MS);
  int raw = average_raw(PIN_SOIL_ADC, HUM_SAMPLES);
  digitalWrite(PIN_SOIL_PWR, LOW);
  return raw;
}

void sensors_read_raw(int *hum_raw, float *ph_v) {
  *hum_raw = read_humidity_raw();
  *ph_v = ciot_divider_source_v(average_volts(PIN_PH_ADC, PH_SAMPLES), PH_DIVIDER_RATIO);
}

SensorData sensors_read() {
  SensorData d = {};
  d.temp_ok = read_temperature(&d.temp_c);

  sensors_read_raw(&d.hum_raw, &d.ph_v);
  d.hum_pct = ciot_hum_pct_from_raw(d.hum_raw, HUM_RAW_DRY, HUM_RAW_WET);

#if PH_ENABLED
  d.ph_ok = ciot_ph_from_sensor_v(d.ph_v, phLine, &d.ph);
#else
  d.ph_ok = false;
#endif

#if POWER_BATTERY
  d.batt_v = ciot_divider_source_v(average_volts(PIN_BATT_ADC, BATT_SAMPLES), BATT_DIVIDER_RATIO);
  d.batt_ok = d.batt_v > 2.5f && d.batt_v < 4.5f;
#else
  d.batt_ok = false;
#endif
  return d;
}
