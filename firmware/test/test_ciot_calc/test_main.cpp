// Pruebas nativas (PC) de las conversiones de sensores del Nodo Emisor:
// divisor 10k/15k, recta de pH CWT-Soil-PH-V5 (pH = 1.2·V + 3) y humedad resistiva.
//
//   pio test -e native
#include <unity.h>

#include "ciot_calc.h"

static const CiotPhLine FACTORY = {1.2f, 3.0f};
static const float DIVIDER_10K_15K = 1.6667f;  // (10k + 15k) / 15k

void setUp() {}
void tearDown() {}

void test_divider_10k_15k() {
  // 5 V del sensor -> 3.0 V en GPIO39 -> se recuperan 5 V.
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 5.0f, ciot_divider_source_v(3.0f, DIVIDER_10K_15K));
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 2.5f, ciot_divider_source_v(1.5f, DIVIDER_10K_15K));
  TEST_ASSERT_FLOAT_WITHIN(0.0001f, 0.0f, ciot_divider_source_v(0.0f, DIVIDER_10K_15K));
  // Divisor de batería integrado 100k/100k
  TEST_ASSERT_FLOAT_WITHIN(0.0001f, 3.9f, ciot_divider_source_v(1.95f, 2.0f));
}

void test_ph_factory_line() {
  float ph = 0;
  TEST_ASSERT_TRUE(ciot_ph_from_sensor_v(0.5f, FACTORY, &ph));
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 3.6f, ph);
  TEST_ASSERT_TRUE(ciot_ph_from_sensor_v(2.5f, FACTORY, &ph));
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 6.0f, ph);
  TEST_ASSERT_TRUE(ciot_ph_from_sensor_v(5.0f, FACTORY, &ph));
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 9.0f, ph);
  // Cadena completa: 1.95 V en el ADC -> 3.25 V del sensor -> pH 6.9
  TEST_ASSERT_TRUE(ciot_ph_from_sensor_v(ciot_divider_source_v(1.95f, DIVIDER_10K_15K), FACTORY, &ph));
  TEST_ASSERT_FLOAT_WITHIN(0.005f, 6.9f, ph);
}

void test_ph_no_sensor_and_limits() {
  float ph = -1;
  // Sensor desconectado / sin 12 V: ~0 V -> NA (no pH 3)
  TEST_ASSERT_FALSE(ciot_ph_from_sensor_v(0.0f, FACTORY, &ph));
  TEST_ASSERT_FALSE(ciot_ph_from_sensor_v(0.049f, FACTORY, &ph));
  // 0.05 V -> 3.06, válido
  TEST_ASSERT_TRUE(ciot_ph_from_sensor_v(0.05f, FACTORY, &ph));
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 3.06f, ph);
  // Por encima de 9.0 dentro de la tolerancia (<= 9.5) se recorta a 9.0
  TEST_ASSERT_TRUE(ciot_ph_from_sensor_v(5.3f, FACTORY, &ph));  // 9.36
  TEST_ASSERT_EQUAL_FLOAT(9.0f, ph);
  // Fuera de la tolerancia -> NA
  TEST_ASSERT_FALSE(ciot_ph_from_sensor_v(5.5f, FACTORY, &ph));  // 9.6
  // Con una recta calibrada que da < 3.0 dentro de tolerancia se recorta a 3.0; < 2.5 -> NA
  CiotPhLine low = {1.2f, 2.4f};
  TEST_ASSERT_TRUE(ciot_ph_from_sensor_v(0.4f, low, &ph));  // 2.88
  TEST_ASSERT_EQUAL_FLOAT(3.0f, ph);
  TEST_ASSERT_FALSE(ciot_ph_from_sensor_v(0.06f, low, &ph));  // 2.47
}

// Curva de esp_adc_cal para ADC1 a 11 dB con Vref 1100 mV (coeficientes de ESP-IDF v4.4).
static float esp_adc_cal_v(int raw) { return (1100.0f * 196602.0f / 4096.0f / 65536.0f * raw + 142.0f) / 1000.0f; }

static bool ph_from_raw(int raw, float *ph) {
  float v = ciot_adc_v_or_zero(raw, esp_adc_cal_v(raw));
  return ciot_ph_from_sensor_v(ciot_divider_source_v(v, DIVIDER_10K_15K), FACTORY, ph);
}

void test_ph_disconnected_through_adc() {
  float ph = -1;
  // Sonda desconectada: R3 lleva IO39 a 0 V (crudo ~0, con algo de ruido) -> NA, no pH 3.28
  TEST_ASSERT_FALSE(ph_from_raw(0, &ph));
  TEST_ASSERT_FALSE(ph_from_raw(CIOT_ADC_RAW_FLOOR - 1, &ph));
  // Lecturas reales: pH 4 y pH 7 (0.5 V y 2.0 V en IO39)
  TEST_ASSERT_TRUE(ph_from_raw(445, &ph));
  TEST_ASSERT_FLOAT_WITHIN(0.02f, 4.0f, ph);
  TEST_ASSERT_TRUE(ph_from_raw(2307, &ph));
  TEST_ASSERT_FLOAT_WITHIN(0.02f, 7.0f, ph);
}

void test_ph_two_point_calibration() {
  CiotPhLine line;
  // Puntos ideales de fábrica: buffer 4.01 -> 0.8417 V, buffer 6.86 -> 3.2167 V
  TEST_ASSERT_TRUE(ciot_ph_line_two_point(0.8417f, 4.01f, 3.2167f, 6.86f, &line));
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 1.2f, line.slope);
  TEST_ASSERT_FLOAT_WITHIN(0.002f, 3.0f, line.offset);
  // Sensor real algo desplazado: 0.90 V y 3.30 V
  TEST_ASSERT_TRUE(ciot_ph_line_two_point(0.90f, 4.01f, 3.30f, 6.86f, &line));
  float ph;
  TEST_ASSERT_TRUE(ciot_ph_from_sensor_v(0.90f, line, &ph));
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 4.01f, ph);
  TEST_ASSERT_TRUE(ciot_ph_from_sensor_v(3.30f, line, &ph));
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 6.86f, ph);
  // Puntos inválidos: mismo voltaje o pendiente negativa
  TEST_ASSERT_FALSE(ciot_ph_line_two_point(1.0f, 4.01f, 1.02f, 6.86f, &line));
  TEST_ASSERT_FALSE(ciot_ph_line_two_point(3.3f, 4.01f, 0.9f, 6.86f, &line));
}

void test_humidity_resistive() {
  // AO alto = seco (4095), bajo = mojado (1500)
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 0.0f, ciot_hum_pct_from_raw(4095, 4095, 1500));
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 100.0f, ciot_hum_pct_from_raw(1500, 4095, 1500));
  TEST_ASSERT_FLOAT_WITHIN(0.05f, 50.0f, ciot_hum_pct_from_raw(2797, 4095, 1500));
  // Recorte 0..100
  TEST_ASSERT_EQUAL_FLOAT(100.0f, ciot_hum_pct_from_raw(900, 4095, 1500));
  TEST_ASSERT_EQUAL_FLOAT(0.0f, ciot_hum_pct_from_raw(4200, 4095, 1500));
  // Calibración degenerada
  TEST_ASSERT_EQUAL_FLOAT(0.0f, ciot_hum_pct_from_raw(2000, 2000, 2000));
}

void test_battery_cutoff() {
  uint8_t n = 0;
  // Una sola lectura baja no apaga; la segunda consecutiva sí (needed = 2).
  TEST_ASSERT_FALSE(ciot_batt_cutoff_update(3.30f, true, 3.35f, 2, &n));
  TEST_ASSERT_EQUAL_UINT8(1, n);
  TEST_ASSERT_TRUE(ciot_batt_cutoff_update(3.31f, true, 3.35f, 2, &n));
  // Una lectura buena reinicia la cuenta.
  n = 0;
  TEST_ASSERT_FALSE(ciot_batt_cutoff_update(3.30f, true, 3.35f, 2, &n));
  TEST_ASSERT_FALSE(ciot_batt_cutoff_update(3.80f, true, 3.35f, 2, &n));
  TEST_ASSERT_EQUAL_UINT8(0, n);
  TEST_ASSERT_FALSE(ciot_batt_cutoff_update(3.30f, true, 3.35f, 2, &n));
  // Exactamente en el umbral no cuenta como baja.
  TEST_ASSERT_FALSE(ciot_batt_cutoff_update(3.35f, true, 3.35f, 2, &n));
  TEST_ASSERT_EQUAL_UINT8(0, n);
  // Una lectura inválida (ADC fuera de rango) no suma ni reinicia.
  n = 1;
  TEST_ASSERT_FALSE(ciot_batt_cutoff_update(0.0f, false, 3.35f, 2, &n));
  TEST_ASSERT_EQUAL_UINT8(1, n);
  TEST_ASSERT_TRUE(ciot_batt_cutoff_update(3.20f, true, 3.35f, 2, &n));
  // Saturación y argumentos límite
  n = 255;
  TEST_ASSERT_TRUE(ciot_batt_cutoff_update(3.0f, true, 3.35f, 2, &n));
  TEST_ASSERT_EQUAL_UINT8(255, n);
  n = 0;
  TEST_ASSERT_TRUE(ciot_batt_cutoff_update(3.0f, true, 3.35f, 0, &n));
  TEST_ASSERT_FALSE(ciot_batt_cutoff_update(3.0f, true, 3.35f, 2, nullptr));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_divider_10k_15k);
  RUN_TEST(test_ph_factory_line);
  RUN_TEST(test_ph_no_sensor_and_limits);
  RUN_TEST(test_ph_disconnected_through_adc);
  RUN_TEST(test_ph_two_point_calibration);
  RUN_TEST(test_humidity_resistive);
  RUN_TEST(test_battery_cutoff);
  return UNITY_END();
}
