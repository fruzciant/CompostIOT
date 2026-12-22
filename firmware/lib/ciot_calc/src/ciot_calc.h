// ciot_calc.h — Conversiones de sensores del Nodo Emisor (funciones puras, sin Arduino,
// probadas en el PC con `pio test -e native`).
#pragma once

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

// ---- pH: sonda ComWinTop CWT-Soil-PH-V5 (salida 0–5 V, pH 3–9) ----
#define CIOT_PH_NO_SENSOR_V 0.05f  // por debajo: sensor desconectado o sin 12 V -> NA
#define CIOT_PH_VALID_MIN 3.0f     // rango del fabricante
#define CIOT_PH_VALID_MAX 9.0f
#define CIOT_PH_TOL_MIN 2.5f       // banda de tolerancia: entre 2.5 y 3.0 se recorta a 3.0
#define CIOT_PH_TOL_MAX 9.5f       // entre 9.0 y 9.5 se recorta a 9.0; fuera -> NA

// Recta pH = slope * V_sensor + offset  (fábrica: slope 1.2 pH/V, offset 3.0)
typedef struct {
  float slope;
  float offset;
} CiotPhLine;

// El ADC del ESP32 (11 dB) no distingue nada por debajo de ~0.14 V: da crudo 0, pero la calibración
// de Espressif (esp_adc_cal: a·crudo + 142 mV) lo entrega como 0.142 V. Con la sonda desconectada
// eso parecería pH 3.28. Un promedio crudo menor que CIOT_ADC_RAW_FLOOR se toma como 0 V; a cambio,
// un pH real menor que ~3.3 también sale NA.
#define CIOT_ADC_RAW_FLOOR 10
float ciot_adc_v_or_zero(int raw_avg, float cal_v);

// Voltaje en la entrada de un divisor a partir del voltaje medido en el ADC.
// Divisor 10k (arriba) / 15k (abajo): ratio = (10 + 15) / 15 = 1.6667.
float ciot_divider_source_v(float v_adc, float ratio);

// Recta a partir de dos puntos (V1, pH1) y (V2, pH2) medidos en soluciones buffer.
// Devuelve false si los puntos están a menos de 0.05 V o la pendiente no es positiva.
bool ciot_ph_line_two_point(float v1, float ph1, float v2, float ph2, CiotPhLine *out);

// pH a partir del voltaje de salida del sensor (ya corregido por el divisor).
// Devuelve false (-> enviar NA) si V < CIOT_PH_NO_SENSOR_V o el pH sale de 2.5..9.5;
// dentro de la tolerancia recorta a 3.0..9.0.
bool ciot_ph_from_sensor_v(float v_sensor, CiotPhLine line, float *ph_out);

// ---- Humedad: higrómetro resistivo YL-69/FC-28 + YL-38 (AO alto = seco) ----
// Interpolación lineal entre raw_dry (0 %) y raw_wet (100 %), recortada a 0..100.
float ciot_hum_pct_from_raw(int raw, int raw_dry, int raw_wet);

// ---- Batería 18650: corte por bajo voltaje con confirmación ----
// Lleva la cuenta de lecturas CONSECUTIVAS por debajo de cutoff_v en *count:
//  - lectura inválida (valid = false): no cambia la cuenta (una falla del ADC no apaga el nodo);
//  - v < cutoff_v: suma 1 (se satura en 255);
//  - v >= cutoff_v: vuelve a 0.
// Devuelve true cuando la cuenta llega a `needed` (needed = 0 se trata como 1).
bool ciot_batt_cutoff_update(float v, bool valid, float cutoff_v, uint8_t needed, uint8_t *count);

#ifdef __cplusplus
}
#endif
