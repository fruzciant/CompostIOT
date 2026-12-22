// ciot_calc.cpp — Conversiones puras de sensores del Nodo Emisor.
#include "ciot_calc.h"

#include <math.h>

float ciot_adc_v_or_zero(int raw_avg, float cal_v) { return raw_avg < CIOT_ADC_RAW_FLOOR ? 0.0f : cal_v; }

float ciot_divider_source_v(float v_adc, float ratio) { return v_adc * ratio; }

bool ciot_ph_line_two_point(float v1, float ph1, float v2, float ph2, CiotPhLine *out) {
  if (out == nullptr || fabsf(v2 - v1) < 0.05f) return false;
  float slope = (ph2 - ph1) / (v2 - v1);
  if (!(slope > 0.0f) || !isfinite(slope)) return false;
  out->slope = slope;
  out->offset = ph1 - slope * v1;
  return true;
}

bool ciot_ph_from_sensor_v(float v_sensor, CiotPhLine line, float *ph_out) {
  if (ph_out == nullptr || !isfinite(v_sensor) || v_sensor < CIOT_PH_NO_SENSOR_V) return false;
  float ph = line.slope * v_sensor + line.offset;
  if (!isfinite(ph) || ph < CIOT_PH_TOL_MIN || ph > CIOT_PH_TOL_MAX) return false;
  if (ph < CIOT_PH_VALID_MIN) ph = CIOT_PH_VALID_MIN;
  if (ph > CIOT_PH_VALID_MAX) ph = CIOT_PH_VALID_MAX;
  *ph_out = ph;
  return true;
}

float ciot_hum_pct_from_raw(int raw, int raw_dry, int raw_wet) {
  if (raw_dry == raw_wet) return 0.0f;
  float pct = 100.0f * static_cast<float>(raw_dry - raw) / static_cast<float>(raw_dry - raw_wet);
  if (pct < 0.0f) pct = 0.0f;
  if (pct > 100.0f) pct = 100.0f;
  return pct;
}

bool ciot_batt_cutoff_update(float v, bool valid, float cutoff_v, uint8_t needed, uint8_t *count) {
  if (count == nullptr) return false;
  if (needed == 0) needed = 1;
  if (valid) {
    if (v < cutoff_v) {
      if (*count < 255) (*count)++;
    } else {
      *count = 0;
    }
  }
  return *count >= needed;
}
