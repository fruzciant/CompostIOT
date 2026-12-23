// ciot_board.h — Pines de la LILYGO TTGO LoRa32 V2.1_1.6 (T3 V1.6.1, ESP32-PICO-D4)
// y del cableado de sensores del Nodo Emisor. NO cambiar los pines de sensores:
// están impresos en la guía de ensamble.
#pragma once

// ---- OLED SSD1306 128x64 (I2C) ----
#define PIN_OLED_SDA 21
#define PIN_OLED_SCL 22
#define OLED_I2C_ADDR 0x3C

// ---- LoRa SX1278 433 MHz (bus SPI VSPI) ----
#define PIN_LORA_SCK 5
#define PIN_LORA_MISO 19
#define PIN_LORA_MOSI 27
#define PIN_LORA_CS 18
#define PIN_LORA_RST 23
#define PIN_LORA_DIO0 26
#define PIN_LORA_DIO1 33
#define PIN_LORA_DIO2 32

// ---- microSD (bus SPI separado HSPI) ----
// La ranura también une DAT1 a IO4 y DAT2 a IO12 (esquemático T3_V1.6.1, hoja 1). En modo SPI la
// tarjeta no maneja esas dos líneas, y las pull-up R37/R38 de la placa figuran como NC (sin montar).
#define PIN_SD_CS 13
#define PIN_SD_MOSI 15
#define PIN_SD_MISO 2
#define PIN_SD_SCK 14

// ---- Placa ----
#define PIN_LED 25        // LED verde integrado
#define PIN_BATT_ADC 35   // divisor 100k/100k integrado (V_bat = V_adc x 2)
#define PIN_BOOT_BTN 0    // IO0 / BOOT (solo se lee DESPUÉS de arrancar)

// ---- Sensores del Nodo Emisor ----
#define PIN_DS18B20 4     // IO4: DQ del DS18B20 (1-Wire), pull-up externa 4.7 kOhm a 3V3
#define PIN_SOIL_ADC 36   // IO36 (S_VP / ADC1_CH0): AO del higrómetro resistivo YL-69/FC-28 + YL-38
#define PIN_SOIL_PWR 12   // IO12: VCC del módulo YL-38, en ALTO solo mientras se mide.
                          // Pin de arranque (MTDI): debe estar en BAJO al encender
                          // (BAJO = flash a 3.3 V). Nada externo debe tirarlo a ALTO.
#define PIN_PH_ADC 39     // IO39 (S_VN / ADC1_CH3): nodo del divisor R2 10k (arriba) / R3 15k (abajo)
                          // desde la salida amarilla (0–5 V) del pH CWT-Soil-PH-V5 -> 0–3.0 V
#define PIN_SPARE_ADC 34  // Libre (solo entrada, ADC1_CH6). Reservado para un sensor futuro.
