# Protocolo LoRa 433 MHz y Arquitectura Hardware — CompostIOT

## 1. Hardware Confirmado

- **Placas (×2)**: **LILYGO T3 V1.6.1** (TTGO LoRa32 V2.1_1.6: ESP32-PICO-D4, OLED SSD1306 0.96" I2C, LoRa **SX1278 433 MHz**, USB **CH9102F**, ranura microSD, SMA en ángulo recto y cargador LiPo).
- **Alimentación del Nodo Emisor** (dos variantes, misma trama):
  - **Red** (entorno `emisor`, `PWR=M`): adaptador **12 V DC** desde una toma cercana (cable por prensaestopas PG9). El riel de 12 V alimenta la sonda de pH; un reductor LM2596/MP1584 ajustado a 5.2 V + diodo D1 1N5819 entrega ~4.9 V al pin 5V de la TTGO. Otro 1N5819 (D2) a la entrada protege contra polaridad invertida.
  - **Batería** (entorno `emisor_bateria`, `PWR=B`): **2 × 18650 en paralelo** dentro de la caja (base 18 mm más profunda) → protección 1S → PTC → conector JST de la TTGO; *deep sleep* entre envíos, envío cada **900 s**, voltaje de batería en la trama, **sin pH** (se envía `NA`; la sonda necesitaría un elevador a ≥ 10 V). El firmware se apaga tras 2 lecturas < 3.35 V; el backend avisa con `LOW_BATTERY` (< 3.55 V / < 3.40 V). Análisis: `specs/energia/`.
  - ⚠️ Nunca combinar el reductor en el pin 5V con una batería en el JST (el pin 5V de la T3 V1.6.1 está unido a la batería por Q1 cuando no hay USB). Para red + respaldo, entrar los 5 V por el micro-USB.
- **Alimentación del Nodo Receptor**: USB (PC o adaptador). Opcional `receptor_bateria`: 2 × 18650 en un compartimento bajo el soporte como respaldo ante cortes (días de autonomía, no meses).
- **Sensores**:
  - Temperatura (**obligatorio**): sonda sumergible DS18B20, 1-Wire en GPIO4 con pull-up de 4.7 kΩ *(modelo pendiente de confirmar con la sonda recibida)*.
  - Humedad (**obligatorio**): higrómetro resistivo YL-69/FC-28 + comparador YL-38 (LM393). AO en GPIO36; el módulo se alimenta desde GPIO12 solo durante la lectura para limitar la corrosión de la horquilla.
  - pH (**opcional**): ComWinTop **CWT-Soil-PH-V5**, pH 3–9, salida 0–5 V lineal (pH = 1.2·V + 3), ±0.3 pH. Divisor 10 kΩ/15 kΩ a GPIO39. Si está deshabilitado o sin señal se envía `NA`; también por debajo de pH ≈ 3.3, que el ADC no distingue de una sonda desconectada.

## 2. Parámetros Radio LoRa (SX1278 — 433 MHz)

| Parámetro | Valor inicial | Motivo |
| :--- | :--- | :--- |
| Frecuencia | `433.0 MHz` | Banda ISM soportada por módulo SX1278 |
| Spreading Factor (SF) | `SF9` | Buen equilibrio entre alcance rural (>1 km con línea de vista) y tiempo en aire |
| Bandwidth (BW) | `125 kHz` | Estándar estable con alta sensibilidad |
| Coding Rate (CR) | `4/5` | Corrección de errores ligera |
| Sync Word | `0x12` (red privada Semtech; `0x34` está reservado para LoRaWAN público) | Separa nuestros paquetes de redes LoRaWAN y otros equipos 433 MHz |
| Intervalo de envío | `300 s` con red, `900 s` con batería (configurable; `30 s` en modo prueba) | Suficiente resolución térmica para compostaje; con batería, 15 min mantiene 3 tramas de margen antes de la alerta de nodo inactivo (60 min) |

## 3. Formato de Trama LoRa (Compacto, Legible y Verificable)

Para depuración rápida en entornos educativos (incluso visible por monitor serial) y robustez frente a paquetes corruptos, usamos una trama ASCII compacta con checksum **CRC-16/CCITT**:

```text
CIOT|v1|<NODE_ID>|<SEQ>|<TEMP_C>|<HUM_PCT>|<PH_OR_NA>|<PWR>|<BATT_V_OR_NA>*<CRC16_HEX>
```

### Ejemplo con toma eléctrica y sin sensor de pH:
```text
CIOT|v1|NODO-01|142|58.4|54.2|NA|M|NA*FE52
```

### Ejemplo futuro con batería 18650 y sensor de pH:
```text
CIOT|v1|NODO-01|143|59.1|53.8|7.12|B|3.94*D514
```

### Campos
| Campo | Tipo | Descripción |
| :--- | :--- | :--- |
| `CIOT` | Constante | Prefijo identificador del protocolo CompostIOT |
| `v1` | Constante | Versión de trama |
| `NODE_ID` | String (`A-Z0-9-`) | Identificador único del nodo emisor (ej. `NODO-01`) |
| `SEQ` | Entero `0..65535` | Contador incremental para detectar paquetes perdidos |
| `TEMP_C` | Float (1 dec.) | Temperatura en °C (rango válido: `-10.0` a `110.0`) |
| `HUM_PCT` | Float (1 dec.) | Humedad relativa/sustrato en % (rango válido: `0.0` a `100.0`) |
| `PH_OR_NA` | Float (2 dec.) o `NA` | Valor de pH (`0.00` a `14.00`; con la sonda CWT-Soil-PH-V5, ≈ `3.30`–`9.00`) o `NA` si no hay sonda conectada |
| `PWR` | `M` o `B` | `M` = Toma eléctrica (`mains`), `B` = Batería (`battery`) |
| `BATT_V_OR_NA` | Float (2 dec.) o `NA` | Voltaje de batería 18650 en voltios o `NA` |
| `CRC16_HEX` | 4 hex | Checksum CRC-16 sobre todo el contenido antes del `*` |

## 4. Respaldo y Reenvío en el Gateway (Nodo Receptor)

1. El **Nodo Receptor** valida el prefijo `CIOT|v1` y el `CRC16`.
2. Muestra en su pantalla OLED: `NODE_ID`, `T`, `H`, `pH` (si aplica), `RSSI` y estado del envío (`OK` / `RETRY`).
3. Traduce la trama al JSON de `POST /api/v1/ingest/readings` y la envía por WiFi con cabecera `X-Device-Key`.
4. **Modo Localhost sin WiFi**: también imprime cada trama validada, tal como llegó y con el sufijo ` RSSI=<dBm>`, por el puerto USB Serial (`115200 baud`), permitiendo usar un pequeño puente serial en el PC cuando el laboratorio no disponga de red WiFi.
5. **Respaldo microSD**: ambos nodos pueden registrar un archivo CSV local en la ranura microSD integrada de la TTGO LoRa32 V2.1 como respaldo científico ante cortes de energía o red.
