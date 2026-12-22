// secrets.example.h — Plantilla de credenciales del Nodo Receptor (Gateway).
//
// 1. Copia este archivo como `secrets.h` en la misma carpeta (src/receptor/).
// 2. Completa tus datos. `secrets.h` está en .gitignore: NUNCA lo subas al repositorio.
// 3. Si no existe `secrets.h` (o WIFI_SSID queda vacío) el receptor funciona
//    solo por USB-Serial (usar backend/cmd/serial-bridge en el PC).
#pragma once

#define WIFI_SSID "MiRedWiFi"
#define WIFI_PASSWORD "clave-wifi"

// URL base del backend, sin barra final. Ej.: "http://192.168.1.50:8080"
// (https también funciona, pero sin verificar el certificado).
#define SERVER_URL "http://192.168.1.50:8080"

// Clave del gateway (Ajustes > Gateways en la web). Se envía en la cabecera X-Device-Key.
#define DEVICE_KEY "ciot_demo_gateway_2026"
