// uplink.cpp — Cola + tarea FreeRTOS (núcleo 0) que hace POST de cada lectura a
// <SERVER_URL>/api/v1/ingest/readings con la cabecera X-Device-Key.
// La recepción LoRa corre en loop() (núcleo 1) y nunca espera a la red.
#include "uplink.h"

#include <HTTPClient.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <stdarg.h>

#include "ciot_json.h"
#include "config.h"

struct UplinkItem {
  CiotReading reading;
  int rssi;
  uint32_t rxMs;  // millis() al recibirla por LoRa
  uint8_t attempts;
};

static QueueHandle_t queue = nullptr;
static SemaphoreHandle_t serialMutex = nullptr;
static volatile UplinkState state = UPLINK_DISABLED;
static volatile int lastHttpCode = 0;
static char ingestUrl[200];

// ---------------------------------------------------------------------------
// Serial protegido (las líneas de trama y de diagnóstico nunca se mezclan)
// ---------------------------------------------------------------------------
void serial_line(const char *line) {
  if (serialMutex == nullptr) serialMutex = xSemaphoreCreateMutex();
  xSemaphoreTake(serialMutex, portMAX_DELAY);
  Serial.print(line);
  Serial.print('\n');
  xSemaphoreGive(serialMutex);
}

void diag(const char *fmt, ...) {
  char buf[220] = "# ";
  va_list args;
  va_start(args, fmt);
  vsnprintf(buf + 2, sizeof(buf) - 2, fmt, args);
  va_end(args);
  // Un diagnóstico nunca debe contener saltos de línea.
  for (char *p = buf; *p; p++) {
    if (*p == '\n' || *p == '\r') *p = ' ';
  }
  serial_line(buf);
}

// ---------------------------------------------------------------------------
// HTTP
// ---------------------------------------------------------------------------
static int httpPost(const char *json, String *errorBody) {
  // Los clientes se declaran antes que HTTPClient para que se destruyan después.
  WiFiClient plain;
  WiFiClientSecure secure;
  HTTPClient http;
  http.setConnectTimeout(HTTP_TIMEOUT_MS);
  http.setTimeout(HTTP_TIMEOUT_MS);
  http.setReuse(false);

  bool began;
  if (strncmp(ingestUrl, "https://", 8) == 0) {
    secure.setInsecure();  // prototipo: sin verificación de certificado
    began = http.begin(secure, ingestUrl);
  } else {
    began = http.begin(plain, ingestUrl);
  }
  if (!began) return -100;

  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Device-Key", DEVICE_KEY);
  int code = http.POST(reinterpret_cast<uint8_t *>(const_cast<char *>(json)), strlen(json));
  if (code >= 400 && errorBody != nullptr) *errorBody = http.getString().substring(0, 120);
  http.end();
  return code;
}

static void uplinkTask(void *) {
  UplinkItem item;
  bool have = false;
  uint32_t nextTryMs = 0;
  uint32_t disconnectedSince = millis();
  bool announced = false;

  for (;;) {
    if (WiFi.status() != WL_CONNECTED) {
      state = UPLINK_NO_WIFI;
      announced = false;
      // Si lleva 30 s sin conectar, reiniciar el intento de conexión.
      if (millis() - disconnectedSince > 30000UL) {
        disconnectedSince = millis();
        WiFi.disconnect();
        WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
      }
      vTaskDelay(pdMS_TO_TICKS(500));
      continue;
    }
    disconnectedSince = millis();
    if (!announced) {
      announced = true;
      diag("WiFi conectado a \"%s\" IP %s -> %s", WIFI_SSID, WiFi.localIP().toString().c_str(), ingestUrl);
      configTzTime(NTP_TZ, NTP_SERVER_1, NTP_SERVER_2);
      if (state == UPLINK_NO_WIFI) state = UPLINK_IDLE;
    }

    if (!have) {
      if (xQueueReceive(queue, &item, pdMS_TO_TICKS(1000)) != pdTRUE) continue;
      have = true;
      item.attempts = 0;
      nextTryMs = millis();
    }
    if (static_cast<int32_t>(millis() - nextTryMs) < 0) {
      vTaskDelay(pdMS_TO_TICKS(200));
      continue;
    }

    String errorBody;
    char json[270];
    long ageS = static_cast<long>((millis() - item.rxMs) / 1000UL);
    if (ciot_build_ingest_json(item.reading, item.rssi, json, sizeof(json), ageS) == 0) {
      diag("ERROR: JSON demasiado grande, no se envia");
      have = false;
      continue;
    }
    int code = httpPost(json, &errorBody);
    lastHttpCode = code;
    if (code == 201 || code == 200) {
      state = UPLINK_OK;
      have = false;
      diag("POST OK HTTP %d (en cola: %d)", code, uplink_pending());
    } else if (code >= 400 && code < 500) {
      // Error del lado del cliente: reintentar no sirve (401 clave, 404 nodo sin pila, 400 rango).
      state = UPLINK_REJECTED;
      have = false;
      const char *hint = code == 401   ? " -> revisar DEVICE_KEY en secrets.h"
                         : code == 404 ? " -> asignar el nodo a una pila activa en la web"
                                       : "";
      diag("POST rechazado HTTP %d, lectura descartada%s | %s", code, hint, errorBody.c_str());
    } else {
      item.attempts++;
      state = UPLINK_RETRY;
      if (item.attempts >= UPLINK_MAX_ATTEMPTS) {
        diag("POST fallido (%d) tras %d intentos, lectura descartada (queda en microSD)", code, item.attempts);
        have = false;
      } else {
        uint32_t backoff = 2000UL << (item.attempts - 1);  // 2, 4, 8, 16 s
        if (backoff > 30000UL) backoff = 30000UL;
        nextTryMs = millis() + backoff;
        diag("POST fallido (%d: %s), reintento %d/%d en %lu s", code, HTTPClient::errorToString(code).c_str(),
             item.attempts, UPLINK_MAX_ATTEMPTS, static_cast<unsigned long>(backoff / 1000UL));
      }
    }
  }
}

// ---------------------------------------------------------------------------
// API pública
// ---------------------------------------------------------------------------
bool uplink_enabled() { return sizeof(WIFI_SSID) > 1; }

void uplink_begin() {
  if (serialMutex == nullptr) serialMutex = xSemaphoreCreateMutex();
  if (!uplink_enabled()) {
    state = UPLINK_DISABLED;
    return;
  }
  // URL de ingesta: SERVER_URL sin barra final + /api/v1/ingest/readings
  snprintf(ingestUrl, sizeof(ingestUrl), "%s", SERVER_URL);
  size_t n = strlen(ingestUrl);
  while (n > 0 && ingestUrl[n - 1] == '/') ingestUrl[--n] = '\0';
  strncat(ingestUrl, INGEST_PATH, sizeof(ingestUrl) - strlen(ingestUrl) - 1);

  queue = xQueueCreate(UPLINK_QUEUE_LEN, sizeof(UplinkItem));
  state = UPLINK_NO_WIFI;
  WiFi.mode(WIFI_STA);
  WiFi.persistent(false);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  // Núcleo 0 (el mismo de la pila WiFi); loop() y LoRa quedan libres en el núcleo 1.
  xTaskCreatePinnedToCore(uplinkTask, "uplink", 8192, nullptr, 1, nullptr, 0);
  diag("WiFi: conectando a \"%s\"...", WIFI_SSID);
}

void uplink_enqueue(const CiotReading &reading, int rssi) {
  if (queue == nullptr) return;
  UplinkItem item = {reading, rssi, millis(), 0};
  if (xQueueSend(queue, &item, 0) != pdTRUE) {
    UplinkItem dropped;
    xQueueReceive(queue, &dropped, 0);
    xQueueSend(queue, &item, 0);
    diag("cola de envio llena (%d): se descarta la lectura mas antigua", UPLINK_QUEUE_LEN);
  }
}

UplinkState uplink_state() { return state; }
int uplink_last_http_code() { return lastHttpCode; }
int uplink_pending() { return queue == nullptr ? 0 : static_cast<int>(uxQueueMessagesWaiting(queue)); }
bool uplink_wifi_connected() { return uplink_enabled() && WiFi.status() == WL_CONNECTED; }
