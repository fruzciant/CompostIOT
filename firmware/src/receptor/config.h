// config.h — Configuración del Nodo Receptor (Gateway) CompostIOT.
#pragma once

// Credenciales WiFi / servidor: src/receptor/secrets.h (copiar de secrets.example.h).
#if __has_include("secrets.h")
#include "secrets.h"
#endif

#ifndef WIFI_SSID
#define WIFI_SSID ""          // vacío = sin WiFi (solo USB-Serial + microSD)
#endif
#ifndef WIFI_PASSWORD
#define WIFI_PASSWORD ""
#endif
#ifndef SERVER_URL
#define SERVER_URL "http://192.168.1.50:8080"
#endif
#ifndef DEVICE_KEY
#define DEVICE_KEY ""
#endif

// ===================== Pantalla OLED =====================
// 0 = normal (U8G2_R0), 2 = girada 180° (U8G2_R2).
#define OLED_ROTATION 0              // receptor vertical, antena hacia arriba

#define INGEST_PATH "/api/v1/ingest/readings"

// ===================== Envío HTTP =====================
#define UPLINK_QUEUE_LEN 16          // lecturas en espera si no hay red (se descarta la más antigua)
#define UPLINK_MAX_ATTEMPTS 5        // reintentos por lectura con WiFi conectado (error de red o HTTP 5xx)
#define HTTP_TIMEOUT_MS 5000

// ===================== Hora (NTP, solo con WiFi) =====================
#define NTP_TZ "<-05>5"              // Colombia, UTC-5 sin horario de verano
#define NTP_SERVER_1 "pool.ntp.org"
#define NTP_SERVER_2 "time.google.com"

// ===================== Registro =====================
#define SD_LOG_ENABLED 1
#define SD_LOG_FILE "/compostiot_receptor.csv"

// ===================== Batería 2×18650 (opcional, entorno `receptor_bateria`) =====================
// El receptor escucha la radio todo el tiempo: con batería dura DÍAS, no meses. Uso previsto:
// respaldo ante cortes (adaptador USB conectado + batería en el JST: la placa conmuta sola)
// y pruebas de alcance en campo. No editar aquí: grabar el entorno `receptor_bateria`.
#ifndef RECEPTOR_BATTERY
#define RECEPTOR_BATTERY 0
#endif
#define RX_BATT_CPU_MHZ 80           // el WiFi funciona a 80 MHz; ahorra frente a 240 MHz
#define RX_BATT_DIVIDER_RATIO 2.0f   // divisor 100k/100k integrado en GPIO35
#define RX_BATT_SAMPLES 16
#define RX_BATT_READ_MS 60000UL      // lectura de batería cada 60 s
#define RX_BATT_LOG_MS 300000UL      // línea "# bateria receptor" cada 5 min
#define RX_BATT_CUTOFF_V 3.35f       // 2 lecturas seguidas por debajo -> deep sleep sin temporizador
#define RX_BATT_CUTOFF_COUNT 2
