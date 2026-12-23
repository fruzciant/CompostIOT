// config.h — Configuración del Nodo Emisor CompostIOT.
// Edita este archivo, compila y graba:  pio run -e emisor -t upload
#pragma once

// ===================== Identidad =====================
// Debe coincidir con el "node_id" de la pila en el backend. Solo A-Z, 0-9 y '-'.
#define NODE_ID "NODO-01"

// ===================== Variante de alimentación =====================
// 0 = toma eléctrica: adaptador 12 V -> D2 1N5819 -> buck a 5.2 V -> D1 1N5819 -> pin 5V (PWR='M', batería NA, sin deep sleep)
// 1 = batería interna 2×18650 en paralelo en el conector JST (PWR='B', envía voltaje y usa deep sleep).
// No editar aquí: grabar el entorno `emisor` (red) o `emisor_bateria` (batería), que lo definen.
// NUNCA conectar la batería al JST mientras el reductor alimenta el pin 5V (ver firmware/README.md).
#ifndef POWER_BATTERY
#define POWER_BATTERY 0
#endif

// ===================== Intervalos =====================
#if POWER_BATTERY
#define TX_INTERVAL_S 900        // envío normal con batería: 15 min (la alerta del backend salta a los 60 min)
#else
#define TX_INTERVAL_S 300        // envío normal con red: 5 min
#endif
#define TX_INTERVAL_TEST_S 30    // envío en modo prueba: 30 s

// Modo prueba al compilar (el entorno `emisor_test` lo pone en 1).
#ifndef CIOT_TEST_MODE
#define CIOT_TEST_MODE 0
#endif
// Ventana (ms) durante la pantalla de arranque en la que pulsar BOOT (IO0)
// activa el modo prueba. NO mantener BOOT pulsado al conectar/RESET:
// el ESP32 entraría en modo descarga de firmware.
#define TEST_MODE_WINDOW_MS 3000

// ===================== Pantalla OLED =====================
// 0 = normal (U8G2_R0), 2 = girada 180° (U8G2_R2).
#define OLED_ROTATION 2              // caja emisor: antena hacia abajo

// ===================== Radio =====================
// Potencia de transmisión en dBm (2..20). El resto de parámetros está en include/ciot_radio.h
#define LORA_TX_POWER_DBM 17

// ===================== Temperatura (DS18B20) =====================
#define TEMP_MIN_VALID_C -10.0f
#define TEMP_MAX_VALID_C 110.0f
#define TEMP_READ_RETRIES 3
#define DS18B20_RESOLUTION_BITS 12   // 0.0625 °C, conversión ~750 ms

// ===================== Humedad (higrómetro resistivo YL-69/FC-28 + YL-38) =====================
// Valores ADC crudos de AO (0..4095, atenuación 11 dB). AO ALTO = seco, BAJO = mojado.
// Calibrar con el monitor serial (ver README): RAW_DRY = horquilla al aire,
// RAW_WET = horquilla en un vaso con agua (solo las puntas).
#define HUM_RAW_DRY 4095
#define HUM_RAW_WET 1500
#define HUM_SAMPLES 32
// El VCC del módulo sale de GPIO12 y solo se enciende durante la medición
// (reduce la corrosión electrolítica de la horquilla). Tiempo de estabilización:
#define HUM_POWER_SETTLE_MS 100

// ===================== pH (sonda ComWinTop CWT-Soil-PH-V5, salida 0–5 V) =====================
// 0 = sin sonda de pH (se envía NA). Con batería va en 0: la sonda necesita 10–30 V y en
// esa variante el paso de pH se cierra con el tapón TPU.
#ifndef PH_ENABLED
#if POWER_BATTERY
#define PH_ENABLED 0
#else
#define PH_ENABLED 1
#endif
#endif
// Divisor R2 = 10k (arriba) / R3 = 15k (abajo): V_sensor = V_adc * (10k + 15k) / 15k
#define PH_DIVIDER_RATIO 1.6667f
// Recta de fábrica (manual): pH = ((9 - 3) / (5 - 0)) * V + 3 = 1.2 * V + 3
#define PH_SLOPE_PER_V 1.2f
#define PH_OFFSET 3.0f
// Calibración opcional en campo con dos soluciones buffer (reemplaza la recta de fábrica).
// V = voltaje de SALIDA del sensor (línea "ph_v" del monitor serial) con la sonda en cada buffer.
#define PH_CAL_ENABLED 0
#define PH_CAL_V1 0.84f              // V medido en buffer PH_CAL_PH1
#define PH_CAL_PH1 4.01f
#define PH_CAL_V2 3.22f              // V medido en buffer PH_CAL_PH2
#define PH_CAL_PH2 6.86f
#define PH_SAMPLES 32

// ===================== Batería (solo POWER_BATTERY 1) =====================
#define BATT_DIVIDER_RATIO 2.0f      // divisor 100k/100k integrado en GPIO35
#define BATT_SAMPLES 16
#define BATTERY_OLED_ON_MS 8000      // tras encender o pulsar RST: tiempo que se ve la OLED antes de dormir
                                     // (al despertar por temporizador la OLED no se enciende)
#define BATTERY_CPU_MHZ 80           // 80 MHz: 20–31 mA en vez de 30–68 mA a 240 MHz (hoja ESP32, tabla 4-2)
// Corte por batería baja: tras BATT_CUTOFF_COUNT lecturas seguidas por debajo de BATT_CUTOFF_V
// el nodo envía la última trama y duerme sin temporizador (solo despierta con RST o al
// reconectar la batería). Protege las celdas; la protección 1S es la última barrera.
#define BATT_CUTOFF_V 3.35f
#define BATT_CUTOFF_COUNT 2

// ===================== Registro =====================
#define SD_LOG_ENABLED 1
#define SD_LOG_FILE "/compostiot_emisor.csv"
// Guardar SEQ en flash (NVS) para que no reinicie en 0 tras un corte de luz.
#define SEQ_PERSIST_NVS 1
