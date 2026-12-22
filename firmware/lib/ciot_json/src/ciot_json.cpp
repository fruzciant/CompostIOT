// ciot_json.cpp — construcción del JSON de ingesta con ArduinoJson.
#include "ciot_json.h"

#include <ArduinoJson.h>
#include <stdio.h>

size_t ciot_build_ingest_json(const CiotReading &r, int rssi, char *out, size_t out_size, long age_s) {
  // Se formatean los números como texto con la misma precisión de la trama
  // para que el backend reciba exactamente 58.4 y no 58.40000153.
  char temp[16], hum[16], ph[16], batt[16];
  snprintf(temp, sizeof(temp), "%.1f", r.temp_c);
  snprintf(hum, sizeof(hum), "%.1f", r.hum_pct);
  snprintf(ph, sizeof(ph), "%.2f", r.ph);
  snprintf(batt, sizeof(batt), "%.2f", r.batt_v);

  JsonDocument doc;
  doc["node_id"] = r.node_id;
  doc["temperature_c"] = serialized(static_cast<const char *>(temp));
  doc["humidity_pct"] = serialized(static_cast<const char *>(hum));
  if (r.has_ph) {
    doc["ph"] = serialized(static_cast<const char *>(ph));
  } else {
    doc["ph"] = nullptr;
  }
  doc["power_source"] = r.on_battery ? "battery" : "mains";
  if (r.has_batt) {
    doc["battery_v"] = serialized(static_cast<const char *>(batt));
  } else {
    doc["battery_v"] = nullptr;
  }
  doc["rssi"] = rssi;
  doc["seq"] = r.seq;
  if (age_s >= 0) doc["age_s"] = age_s;

  if (measureJson(doc) + 1 > out_size) return 0;
  return serializeJson(doc, out, out_size);
}
