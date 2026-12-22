// ciot_frame.h — Trama LoRa CompostIOT v1 (CRC-16/CCITT-FALSE).
//
// Formato (ASCII, sin salto de línea):
//   CIOT|v1|<NODE_ID>|<SEQ>|<TEMP_C>|<HUM_PCT>|<PH|NA>|<M|B>|<BATT_V|NA>*<CRC16>
//
// Debe coincidir byte a byte con backend/internal/lora/frame.go (FormatFrame).
// Esta biblioteca no depende de Arduino: se compila igual en el ESP32 y en el
// PC (entorno `native` de PlatformIO) para las pruebas unitarias.
#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define CIOT_NODE_ID_MAX 16   // caracteres máximos del NODE_ID
#define CIOT_FRAME_MAX 128    // tamaño máximo de trama (incluye '\0')

typedef struct {
  char node_id[CIOT_NODE_ID_MAX + 1];
  uint16_t seq;     // 0..65535, da la vuelta a 0
  double temp_c;    // 1 decimal en la trama
  double hum_pct;   // 1 decimal en la trama
  bool has_ph;      // false -> "NA"
  double ph;        // 2 decimales
  bool on_battery;  // true -> 'B', false -> 'M' (toma eléctrica)
  bool has_batt;    // false -> "NA"
  double batt_v;    // 2 decimales
} CiotReading;

typedef enum {
  CIOT_OK = 0,
  CIOT_ERR_EMPTY,      // trama vacía
  CIOT_ERR_TOO_LONG,   // supera CIOT_FRAME_MAX
  CIOT_ERR_BINARY,     // contiene caracteres no imprimibles
  CIOT_ERR_NO_CRC,     // falta "*XXXX"
  CIOT_ERR_CRC,        // CRC no coincide
  CIOT_ERR_FORMAT,     // prefijo/versión/número de campos incorrecto
  CIOT_ERR_FIELD       // algún campo no es válido
} CiotStatus;

// CRC-16/CCITT-FALSE: polinomio 0x1021, valor inicial 0xFFFF, sin reflexión ni XOR final.
uint16_t ciot_crc16(const void *data, size_t len);

// Construye la trama completa en `out`. Devuelve la longitud escrita (sin '\0')
// o -1 si los datos no son válidos (NODE_ID vacío/inválido, valores no finitos)
// o el búfer es demasiado pequeño.
int ciot_format_frame(const CiotReading *r, char *out, size_t out_size);

// Valida y decodifica una trama recibida (`len` bytes, no necesita '\0').
// Ignora espacios / CR / LF al inicio y al final.
CiotStatus ciot_parse_frame(const char *frame, size_t len, CiotReading *out);

// Texto corto en español para diagnóstico.
const char *ciot_status_str(CiotStatus st);

#ifdef __cplusplus
}
#endif
