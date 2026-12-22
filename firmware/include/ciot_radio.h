// ciot_radio.h — Parámetros LoRa comunes a emisor y receptor (specs/lora-protocol.md).
// Si cambias uno de estos valores, debes regrabar AMBAS placas.
#pragma once

#include <LoRa.h>
#include <SPI.h>

#include "ciot_board.h"

#define LORA_FREQUENCY_HZ 433E6     // 433.0 MHz
#define LORA_SPREADING_FACTOR 9     // SF9
#define LORA_BANDWIDTH_HZ 125E3     // 125 kHz
#define LORA_CODING_RATE_DEN 5      // CR 4/5
#define LORA_PREAMBLE_LEN 8         // símbolos
#define LORA_SYNC_WORD 0x12         // privado Semtech (0x34 es LoRaWAN público)

#ifndef LORA_TX_POWER_DBM
#define LORA_TX_POWER_DBM 17        // 2..20 dBm (PA_BOOST)
#endif

// Inicializa el SX1278 con los parámetros del proyecto. Devuelve false si no responde.
inline bool ciot_radio_begin() {
  SPI.begin(PIN_LORA_SCK, PIN_LORA_MISO, PIN_LORA_MOSI, PIN_LORA_CS);
  LoRa.setSPI(SPI);
  LoRa.setPins(PIN_LORA_CS, PIN_LORA_RST, PIN_LORA_DIO0);
  if (!LoRa.begin(LORA_FREQUENCY_HZ)) return false;
  LoRa.setSpreadingFactor(LORA_SPREADING_FACTOR);
  LoRa.setSignalBandwidth(LORA_BANDWIDTH_HZ);
  LoRa.setCodingRate4(LORA_CODING_RATE_DEN);
  LoRa.setPreambleLength(LORA_PREAMBLE_LEN);
  LoRa.setSyncWord(LORA_SYNC_WORD);
  LoRa.enableCrc();
  LoRa.setTxPower(LORA_TX_POWER_DBM);
  return true;
}
