// ciot_frame.cpp — implementación de la trama CompostIOT v1.
#include "ciot_frame.h"

#include <ctype.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

uint16_t ciot_crc16(const void *data, size_t len) {
  const uint8_t *p = static_cast<const uint8_t *>(data);
  uint16_t crc = 0xFFFF;
  for (size_t i = 0; i < len; i++) {
    crc ^= static_cast<uint16_t>(p[i]) << 8;
    for (int b = 0; b < 8; b++) {
      crc = (crc & 0x8000) ? static_cast<uint16_t>((crc << 1) ^ 0x1021) : static_cast<uint16_t>(crc << 1);
    }
  }
  return crc;
}

// NODE_ID permitido: A-Z, 0-9 y '-' (se convierte a mayúsculas como en el backend).
static bool normalize_node_id(const char *in, char *out) {
  // Recortar espacios (equivalente a strings.TrimSpace del backend).
  while (*in == ' ' || *in == '\t') in++;
  size_t n = strlen(in);
  while (n > 0 && (in[n - 1] == ' ' || in[n - 1] == '\t')) n--;
  if (n == 0 || n > CIOT_NODE_ID_MAX) return false;
  for (size_t i = 0; i < n; i++) {
    char c = static_cast<char>(toupper(static_cast<unsigned char>(in[i])));
    if (!((c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '-')) return false;
    out[i] = c;
  }
  out[n] = '\0';
  return true;
}

int ciot_format_frame(const CiotReading *r, char *out, size_t out_size) {
  if (r == nullptr || out == nullptr || out_size == 0) return -1;
  char node[CIOT_NODE_ID_MAX + 1];
  if (!normalize_node_id(r->node_id, node)) return -1;
  if (!isfinite(r->temp_c) || !isfinite(r->hum_pct)) return -1;
  if (r->has_ph && !isfinite(r->ph)) return -1;
  if (r->has_batt && !isfinite(r->batt_v)) return -1;

  char ph[16];
  char batt[16];
  if (r->has_ph) {
    snprintf(ph, sizeof(ph), "%.2f", r->ph);
  } else {
    strcpy(ph, "NA");
  }
  if (r->has_batt) {
    snprintf(batt, sizeof(batt), "%.2f", r->batt_v);
  } else {
    strcpy(batt, "NA");
  }

  int body_len = snprintf(out, out_size, "CIOT|v1|%s|%u|%.1f|%.1f|%s|%c|%s", node,
                          static_cast<unsigned>(r->seq), r->temp_c, r->hum_pct, ph,
                          r->on_battery ? 'B' : 'M', batt);
  if (body_len < 0 || static_cast<size_t>(body_len) + 5 >= out_size) return -1;

  uint16_t crc = ciot_crc16(out, static_cast<size_t>(body_len));
  int total = body_len + snprintf(out + body_len, out_size - static_cast<size_t>(body_len), "*%04X", crc);
  return total;
}

static int hex_value(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  return -1;
}

// Número decimal estricto: -?[0-9]+(\.[0-9]+)?  (lo que produce el emisor).
static bool parse_number(const char *s, double *out) {
  const char *p = s;
  if (*p == '-') p++;
  if (!isdigit(static_cast<unsigned char>(*p))) return false;
  while (isdigit(static_cast<unsigned char>(*p))) p++;
  if (*p == '.') {
    p++;
    if (!isdigit(static_cast<unsigned char>(*p))) return false;
    while (isdigit(static_cast<unsigned char>(*p))) p++;
  }
  if (*p != '\0') return false;
  *out = strtod(s, nullptr);
  return isfinite(*out);
}

CiotStatus ciot_parse_frame(const char *frame, size_t len, CiotReading *out) {
  if (frame == nullptr || out == nullptr) return CIOT_ERR_EMPTY;

  // Recortar espacios, CR y LF.
  while (len > 0 && isspace(static_cast<unsigned char>(frame[0]))) {
    frame++;
    len--;
  }
  while (len > 0 && isspace(static_cast<unsigned char>(frame[len - 1]))) len--;
  if (len == 0) return CIOT_ERR_EMPTY;
  if (len >= CIOT_FRAME_MAX) return CIOT_ERR_TOO_LONG;

  for (size_t i = 0; i < len; i++) {
    unsigned char c = static_cast<unsigned char>(frame[i]);
    if (c < 0x20 || c > 0x7E) return CIOT_ERR_BINARY;
  }

  // Último '*' seguido exactamente de 4 dígitos hexadecimales.
  size_t star = len;
  for (size_t i = len; i > 0; i--) {
    if (frame[i - 1] == '*') {
      star = i - 1;
      break;
    }
  }
  if (star == len || len - star != 5) return CIOT_ERR_NO_CRC;
  uint16_t rx_crc = 0;
  for (size_t i = star + 1; i < len; i++) {
    int v = hex_value(frame[i]);
    if (v < 0) return CIOT_ERR_NO_CRC;
    rx_crc = static_cast<uint16_t>((rx_crc << 4) | v);
  }
  if (ciot_crc16(frame, star) != rx_crc) return CIOT_ERR_CRC;

  // Separar los 9 campos del cuerpo.
  char body[CIOT_FRAME_MAX];
  memcpy(body, frame, star);
  body[star] = '\0';
  char *fields[9];
  int count = 0;
  char *cursor = body;
  while (true) {
    if (count == 9) return CIOT_ERR_FORMAT;  // demasiados campos
    fields[count++] = cursor;
    char *bar = strchr(cursor, '|');
    if (bar == nullptr) break;
    *bar = '\0';
    cursor = bar + 1;
  }
  if (count != 9 || strcmp(fields[0], "CIOT") != 0 || strcmp(fields[1], "v1") != 0) return CIOT_ERR_FORMAT;

  CiotReading r;
  memset(&r, 0, sizeof(r));
  if (!normalize_node_id(fields[2], r.node_id)) return CIOT_ERR_FIELD;

  // SEQ: solo dígitos, 0..65535.
  const char *s = fields[3];
  if (*s == '\0' || strlen(s) > 5) return CIOT_ERR_FIELD;
  unsigned long seq = 0;
  for (; *s; s++) {
    if (!isdigit(static_cast<unsigned char>(*s))) return CIOT_ERR_FIELD;
    seq = seq * 10 + static_cast<unsigned long>(*s - '0');
  }
  if (seq > 65535UL) return CIOT_ERR_FIELD;
  r.seq = static_cast<uint16_t>(seq);

  if (!parse_number(fields[4], &r.temp_c)) return CIOT_ERR_FIELD;
  if (!parse_number(fields[5], &r.hum_pct)) return CIOT_ERR_FIELD;

  if (strcmp(fields[6], "NA") == 0) {
    r.has_ph = false;
  } else if (parse_number(fields[6], &r.ph)) {
    r.has_ph = true;
  } else {
    return CIOT_ERR_FIELD;
  }

  if (strcmp(fields[7], "M") == 0 || strcmp(fields[7], "m") == 0) {
    r.on_battery = false;
  } else if (strcmp(fields[7], "B") == 0 || strcmp(fields[7], "b") == 0) {
    r.on_battery = true;
  } else {
    return CIOT_ERR_FIELD;
  }

  if (strcmp(fields[8], "NA") == 0) {
    r.has_batt = false;
  } else if (parse_number(fields[8], &r.batt_v)) {
    r.has_batt = true;
  } else {
    return CIOT_ERR_FIELD;
  }

  *out = r;
  return CIOT_OK;
}

const char *ciot_status_str(CiotStatus st) {
  switch (st) {
    case CIOT_OK: return "OK";
    case CIOT_ERR_EMPTY: return "trama vacia";
    case CIOT_ERR_TOO_LONG: return "trama demasiado larga";
    case CIOT_ERR_BINARY: return "caracteres no imprimibles";
    case CIOT_ERR_NO_CRC: return "sin *CRC16";
    case CIOT_ERR_CRC: return "CRC16 invalido";
    case CIOT_ERR_FORMAT: return "formato CIOT|v1 invalido";
    case CIOT_ERR_FIELD: return "campo invalido";
  }
  return "desconocido";
}
