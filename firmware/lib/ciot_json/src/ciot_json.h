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
size_t ciot_build_ingest_json(const CiotReading &r, int rssi, char *out, size_t out_size);
