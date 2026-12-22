// sensors.h — Lectura de sensores del Nodo Emisor.
#pragma once

#include <Arduino.h>

struct SensorData {
  bool temp_ok;      // false: DS18B20 desconectado / lectura inválida
  float temp_c;
  float hum_pct;     // 0..100 (recortado)
  int hum_raw;       // promedio ADC crudo de AO (para calibrar)
  bool ph_ok;        // false: deshabilitado, sin sensor o fuera de 2.5..9.5
  float ph;
  float ph_v;        // voltaje de salida del sensor de pH (0–5 V, para calibrar)
  bool batt_ok;      // solo con POWER_BATTERY = 1
  float batt_v;
};

// Poner IO12 (VCC del higrómetro) en BAJO lo antes posible al arrancar.
void sensors_early_init();
void sensors_begin();
int sensors_ds18b20_count();
SensorData sensors_read();
// Lectura rápida solo de ADC (sin DS18B20) para el diagnóstico en vivo.
void sensors_read_raw(int *hum_raw, float *ph_v);
// Descripción de la recta de pH en uso (fábrica o calibración de campo), para el serial.
const char *sensors_ph_line_desc();
