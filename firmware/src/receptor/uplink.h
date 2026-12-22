// uplink.h — Envío WiFi/HTTP de lecturas al backend en una tarea FreeRTOS
// separada, para no bloquear nunca la recepción LoRa.
#pragma once

#include <Arduino.h>

#include "ciot_frame.h"

enum UplinkState {
  UPLINK_DISABLED,   // sin WIFI_SSID en secrets.h
  UPLINK_NO_WIFI,    // configurado pero sin conexión
  UPLINK_IDLE,       // WiFi conectado, cola vacía
  UPLINK_OK,         // último POST aceptado (201/200)
  UPLINK_RETRY,      // error de red / 5xx, reintentando
  UPLINK_REJECTED    // el servidor rechazó la lectura (4xx), se descarta
};

bool uplink_enabled();
void uplink_begin();
// Encola la lectura recién recibida (copia). Nunca bloquea; si la cola está llena descarta la más
// antigua. El JSON se arma en cada intento, con la antigüedad que la lectura tenga entonces.
void uplink_enqueue(const CiotReading &reading, int rssi);
UplinkState uplink_state();
int uplink_last_http_code();
int uplink_pending();
bool uplink_wifi_connected();

// Escritura de una línea completa en Serial, protegida con mutex (la usan ambas tareas).
void serial_line(const char *line);
void diag(const char *fmt, ...);
