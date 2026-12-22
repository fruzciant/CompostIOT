// ciot_json.h — JSON de ingesta para POST /api/v1/ingest/readings
// (ver specs/api-contract.md). Usa ArduinoJson 7.
#pragma once

#include <stddef.h>

#include "ciot_frame.h"

// Escribe en `out` el cuerpo JSON:
// {"node_id":"NODO-01","temperature_c":58.4,"humidity_pct":54.2,"ph":null,
//  "power_source":"mains","battery_v":null,"rssi":-78,"seq":142}
// Los números se escriben con la misma cantidad de decimales que la trama
// (1 para T y H, 2 para pH y batería). Devuelve la longitud o 0 si no cabe.
// Con age_s >= 0 agrega "age_s": segundos desde que se recibió la lectura. El servidor calcula
// con él la hora de la medición, así que no hace falta reloj ni NTP.
size_t ciot_build_ingest_json(const CiotReading &r, int rssi, char *out, size_t out_size, long age_s = -1);
