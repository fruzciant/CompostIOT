// Pruebas nativas (PC) de la trama CIOT|v1, el CRC-16 y el JSON de ingesta.
// Los valores esperados se generaron con backend/internal/lora.FormatFrame (Go),
// por lo que estas pruebas garantizan compatibilidad byte a byte con el backend.
//
//   pio test -e native
#include <stdio.h>
#include <string.h>
#include <unity.h>

#include "ciot_frame.h"
#include "ciot_json.h"

void setUp() {}
void tearDown() {}

static CiotReading make(const char *node, uint16_t seq, double t, double h) {
  CiotReading r;
  memset(&r, 0, sizeof(r));
  strncpy(r.node_id, node, CIOT_NODE_ID_MAX);
  r.seq = seq;
  r.temp_c = t;
  r.hum_pct = h;
  return r;
}

static void assert_frame(const CiotReading &r, const char *expected) {
  char out[CIOT_FRAME_MAX];
  int n = ciot_format_frame(&r, out, sizeof(out));
  TEST_ASSERT_EQUAL_INT((int)strlen(expected), n);
  TEST_ASSERT_EQUAL_STRING(expected, out);
}

void test_crc_check_value() {
  // Valor de verificación estándar de CRC-16/CCITT-FALSE.
  TEST_ASSERT_EQUAL_HEX16(0x29B1, ciot_crc16("123456789", 9));
  TEST_ASSERT_EQUAL_HEX16(0xFFFF, ciot_crc16("", 0));
}

void test_format_mains_no_ph() {
  assert_frame(make("NODO-01", 142, 58.4, 54.2), "CIOT|v1|NODO-01|142|58.4|54.2|NA|M|NA*FE52");
  assert_frame(make("NODO-01", 42, 58.4, 54.2), "CIOT|v1|NODO-01|42|58.4|54.2|NA|M|NA*E382");
}

void test_format_battery_with_ph() {
  CiotReading r = make("NODO-01", 143, 59.1, 53.8);
  r.has_ph = true;
  r.ph = 7.12;
  r.on_battery = true;
  r.has_batt = true;
  r.batt_v = 3.94;
  assert_frame(r, "CIOT|v1|NODO-01|143|59.1|53.8|7.12|B|3.94*D514");

  CiotReading r2 = make("NODO-02", 42, 61.2, 51.0);
  r2.has_ph = true;
  r2.ph = 7.15;
  r2.on_battery = true;
  r2.has_batt = true;
  r2.batt_v = 3.92;
  assert_frame(r2, "CIOT|v1|NODO-02|42|61.2|51.0|7.15|B|3.92*2185");
}

void test_format_edges_and_rounding() {
  assert_frame(make("NODO-01", 0, -5.25, 0.0), "CIOT|v1|NODO-01|0|-5.2|0.0|NA|M|NA*85FE");
  CiotReading r = make("NODO-01", 65535, 110.0, 100.0);
  r.has_ph = true;
  r.ph = 14.0;
  assert_frame(r, "CIOT|v1|NODO-01|65535|110.0|100.0|14.00|M|NA*579D");
  CiotReading r2 = make("NODO-01", 7, 23.45, 67.85);
  r2.has_ph = true;
  r2.ph = 6.865;
  assert_frame(r2, "CIOT|v1|NODO-01|7|23.4|67.8|6.87|M|NA*77BE");
  // NODE_ID en minúsculas y con espacios se normaliza como en el backend.
  assert_frame(make("  nodo-01 ", 142, 58.4, 54.2), "CIOT|v1|NODO-01|142|58.4|54.2|NA|M|NA*FE52");
}

void test_format_rejects_bad_input() {
  char out[CIOT_FRAME_MAX];
  CiotReading r = make("", 1, 20.0, 50.0);
  TEST_ASSERT_EQUAL_INT(-1, ciot_format_frame(&r, out, sizeof(out)));
  r = make("NODO|01", 1, 20.0, 50.0);
  TEST_ASSERT_EQUAL_INT(-1, ciot_format_frame(&r, out, sizeof(out)));
  r = make("NODO-01", 1, 20.0, 50.0);
  TEST_ASSERT_EQUAL_INT(-1, ciot_format_frame(&r, out, 20));  // búfer pequeño
}

void test_parse_roundtrip() {
  CiotReading r;
  const char *fb = "CIOT|v1|NODO-01|143|59.1|53.8|7.12|B|3.94*D514";
  TEST_ASSERT_EQUAL_INT(CIOT_OK, ciot_parse_frame(fb, strlen(fb), &r));
  TEST_ASSERT_EQUAL_STRING("NODO-01", r.node_id);
  TEST_ASSERT_EQUAL_UINT16(143, r.seq);
  TEST_ASSERT_EQUAL_DOUBLE(59.1, r.temp_c);
  TEST_ASSERT_EQUAL_DOUBLE(53.8, r.hum_pct);
  TEST_ASSERT_TRUE(r.has_ph);
  TEST_ASSERT_EQUAL_DOUBLE(7.12, r.ph);
  TEST_ASSERT_TRUE(r.on_battery);
  TEST_ASSERT_TRUE(r.has_batt);
  TEST_ASSERT_EQUAL_DOUBLE(3.94, r.batt_v);

  const char *f = "CIOT|v1|NODO-01|142|58.4|54.2|NA|M|NA*fe52\r\n";  // hex en minúscula + CRLF
  TEST_ASSERT_EQUAL_INT(CIOT_OK, ciot_parse_frame(f, strlen(f), &r));
  TEST_ASSERT_FALSE(r.has_ph);
  TEST_ASSERT_FALSE(r.on_battery);
  TEST_ASSERT_FALSE(r.has_batt);
  TEST_ASSERT_EQUAL_DOUBLE(58.4, r.temp_c);
}

static CiotStatus parse(const char *s) {
  CiotReading r;
  return ciot_parse_frame(s, strlen(s), &r);
}

void test_parse_rejects() {
  TEST_ASSERT_EQUAL_INT(CIOT_ERR_CRC, parse("CIOT|v1|NODO-01|1|50.0|50.0|NA|M|NA*0000"));
  TEST_ASSERT_EQUAL_INT(CIOT_ERR_CRC, parse("CIOT|v1|NODO-01|142|58.5|54.2|NA|M|NA*FE52"));
  TEST_ASSERT_EQUAL_INT(CIOT_ERR_NO_CRC, parse("CIOT|v1|NODO-01|142|58.4|54.2|NA|M|NA"));
  TEST_ASSERT_EQUAL_INT(CIOT_ERR_NO_CRC, parse("CIOT|v1|NODO-01|142|58.4|54.2|NA|M|NA*FE5"));
  TEST_ASSERT_EQUAL_INT(CIOT_ERR_EMPTY, parse("   "));
  TEST_ASSERT_EQUAL_INT(CIOT_ERR_BINARY, parse("CIOT|v1\x01"));
  // Las tramas siguientes tienen CRC correcto pero contenido inválido.
  char buf[CIOT_FRAME_MAX];
  const char *bodies[] = {
      "XXXX|v1|NODO-01|1|50.0|50.0|NA|M|NA",     // prefijo
      "CIOT|v2|NODO-01|1|50.0|50.0|NA|M|NA",     // versión
      "CIOT|v1|NODO-01|1|50.0|50.0|NA|M",        // faltan campos
      "CIOT|v1|NODO-01|1|50.0|50.0|NA|M|NA|X",   // sobran campos
  };
  for (const char *b : bodies) {
    snprintf(buf, sizeof(buf), "%s*%04X", b, ciot_crc16(b, strlen(b)));
    TEST_ASSERT_EQUAL_INT_MESSAGE(CIOT_ERR_FORMAT, parse(buf), b);
  }
  const char *badFields[] = {
      "CIOT|v1||1|50.0|50.0|NA|M|NA",            // nodo vacío
      "CIOT|v1|NODO-01|70000|50.0|50.0|NA|M|NA", // seq > 65535
      "CIOT|v1|NODO-01|1|abc|50.0|NA|M|NA",      // temperatura
      "CIOT|v1|NODO-01|1|50.0|50.0|7,1|M|NA",    // pH con coma
      "CIOT|v1|NODO-01|1|50.0|50.0|NA|X|NA",     // PWR
      "CIOT|v1|NODO-01|1|50.0|50.0|NA|B|nan",    // batería
  };
  for (const char *b : badFields) {
    snprintf(buf, sizeof(buf), "%s*%04X", b, ciot_crc16(b, strlen(b)));
    TEST_ASSERT_EQUAL_INT_MESSAGE(CIOT_ERR_FIELD, parse(buf), b);
  }
}

void test_ingest_json() {
  char json[240];
  CiotReading r = make("NODO-01", 142, 58.4, 54.2);
  TEST_ASSERT_TRUE(ciot_build_ingest_json(r, -78, json, sizeof(json)) > 0);
  TEST_ASSERT_EQUAL_STRING(
      "{\"node_id\":\"NODO-01\",\"temperature_c\":58.4,\"humidity_pct\":54.2,\"ph\":null,"
      "\"power_source\":\"mains\",\"battery_v\":null,\"rssi\":-78,\"seq\":142}",
      json);

  CiotReading b;
  const char *f = "CIOT|v1|NODO-02|42|61.2|51.0|7.15|B|3.92*2185";
  TEST_ASSERT_EQUAL_INT(CIOT_OK, ciot_parse_frame(f, strlen(f), &b));
  TEST_ASSERT_TRUE(ciot_build_ingest_json(b, -101, json, sizeof(json)) > 0);
  TEST_ASSERT_EQUAL_STRING(
      "{\"node_id\":\"NODO-02\",\"temperature_c\":61.2,\"humidity_pct\":51.0,\"ph\":7.15,"
      "\"power_source\":\"battery\",\"battery_v\":3.92,\"rssi\":-101,\"seq\":42}",
      json);

  TEST_ASSERT_EQUAL_UINT(0, ciot_build_ingest_json(b, -101, json, 40));  // no cabe
}

void test_ingest_json_age() {
  char json[270];
  CiotReading r = make("NODO-01", 142, 58.4, 54.2);
  TEST_ASSERT_TRUE(ciot_build_ingest_json(r, -78, json, sizeof(json), 4800) > 0);
  TEST_ASSERT_NOT_NULL(strstr(json, "\"seq\":142,\"age_s\":4800}"));
  // El caso más largo cabe en el búfer del receptor
  CiotReading m = make("NODO-01", 65535, -10.5, 100.0);
  memset(m.node_id, 'N', CIOT_NODE_ID_MAX);
  m.node_id[CIOT_NODE_ID_MAX] = '\0';
  m.has_ph = m.on_battery = m.has_batt = true;
  m.ph = 14.0;
  m.batt_v = 4.20;
  TEST_ASSERT_TRUE(ciot_build_ingest_json(m, -164, json, sizeof(json), 4294967L) > 0);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_crc_check_value);
  RUN_TEST(test_format_mains_no_ph);
  RUN_TEST(test_format_battery_with_ph);
  RUN_TEST(test_format_edges_and_rounding);
  RUN_TEST(test_format_rejects_bad_input);
  RUN_TEST(test_parse_roundtrip);
  RUN_TEST(test_parse_rejects);
  RUN_TEST(test_ingest_json);
  RUN_TEST(test_ingest_json_age);
  return UNITY_END();
}
