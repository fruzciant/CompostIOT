# Análisis de alimentación autónoma con 18650 — Nodo Emisor CompostIOT

Fecha: 2026-12-11 · Alcance: **Nodo Emisor** (el receptor/gateway escucha LoRa de forma continua y usa WiFi, así que debe seguir con alimentación de red).

Cálculos reproducibles: [`presupuesto_energetico.py`](presupuesto_energetico.py) (Python 3, sin dependencias) y su salida [`presupuesto_energetico_salida.txt`](presupuesto_energetico_salida.txt).
Cada número lleva su origen: **[DS]** = hoja de datos, **[SCH]** = esquemático LilyGO, **[FW]** = firmware del repo, **[CALC]** = calculado, **[SUP]** = supuesto de diseño declarado, **[MEDIR]** = dato desconocido que hay que medir.

> **Decisión adoptada (2026-12-14).** Se implementó una variante del emisor con batería **interna**, en lugar de la caja externa recomendada en §10:
> - **Emisor con batería (`emisor_bateria`):** 2 × 18650 en paralelo (1S2P), protección 1S, PTC de 1.1 A y conector JST de la TTGO, dentro de una base 18 mm más profunda (156 × 100 × 57.5 mm, `hardware-cad/emisor_bateria/`). Va **sin pH** y transmite cada 15 min. El firmware incluye todas las optimizaciones de §6.1 (perfil B) y el corte a 3.35 V.
> - **Emisor de red:** sigue igual.
> - **Receptor:** la versión de red sigue sin cambios. Se agregó una variante con respaldo de 2 × 18650 en un compartimento bajo el soporte (`receptor_bateria`), que dura días.
> - **Backend:** alerta `LOW_BATTERY`.
> - **Pendiente:** el elevador conmutado para pH y el TPL5110.
> - **Precaución:** la celda va dentro de la caja de electrónica, así que la caja **debe** quedar a la sombra (el almacenamiento de la NCR18650B está limitado a 50 °C).

---

## 0. Fuentes consultadas

| Documento | Versión | Uso |
| :--- | :--- | :--- |
| LilyGO `schematic/T3_V1.6.1.pdf` (repo Xinyuan-LilyGO/LilyGo-LoRa-Series) | rótulo interno "T3_V1.6", 2021-01-06 | Arquitectura de potencia de la placa |
| LilyGO `docs/en/t3_v161_sx1276/t3_v161_sx1276_hw.md` | repo actual | "This version does not have BMS", carga 500 mA |
| Espressif *ESP32 Series Datasheet* | v5.3 | Tabla 4-2, consumo por modo |
| Espressif *ESP32-PICO Series Datasheet* | v1.5 | Tabla 17: 3.0–3.6 V, ≥ 0.5 A |
| Semtech *SX1276/77/78/79* | Rev. 4, marzo 2015 | Tablas 6 y 10, fórmula de tiempo en aire |
| Maxim *DS18B20* | 19-7487 Rev 6 | Corrientes, escrituras EEPROM |
| TI *LM393* (SLCS005), *LM2596* (SNVS124), *TPL5110* (SNAS650A), *TPS61040*, *TPS63802*, *TPS7A02*, *TPS2113A* | sitio TI | Reguladores y temporizador |
| Solomon Systech *SSD1306* | Rev 1.1 | Corriente en sleep |
| Microchip *MCP1700*, Vishay *1N5817-19*, AOS *AO3401A*, NanJing Top Power *TP4056* | — | Componentes propuestos |
| Panasonic *NCR18650B* (v13.11), Samsung *INR18650-25R* (informe de especificación) | — | Capacidad, temperaturas, almacenamiento a 60 °C |

**No se pudieron recuperar** (descarga fallida o sin URL primaria conocida): ME6211 (LDO U8 de la placa), TP4054 (cargador U11), Si2307 (Q1), CH9102F, DW01A/FS8205A, MP1584, MAX17048, CN3791, Samsung 35E, LG MJ1 y **el manual de la sonda ComWinTop CWT-Soil-PH-V5**. Sus valores se tratan como **[MEDIR]** y no se usan como verdad.

---

## 1. Auditoría de la configuración actual

### 1.1 Componentes (del repositorio, sin cambios)

| Bloque | Componente exacto | Fuente en el repo |
| :--- | :--- | :--- |
| MCU | **ESP32-PICO-D4** (SiP, 4 MB flash) en **LILYGO T3 V1.6.1 / TTGO LoRa32 V2.1_1.6** | `specs/lora-protocol.md`, `platformio.ini` (`ttgo-lora32-v21`) |
| Radio | **SX1278 433 MHz**, PA_BOOST, +17 dBm, SF9 / BW125 / CR4-5, preámbulo 8, CRC, sync 0x12 | `include/ciot_radio.h`, `config.h` |
| Pantalla | OLED SSD1306 128×64 I²C (0x3C) integrada | `ciot_board.h` |
| Almacenamiento | Ranura microSD integrada (HSPI), registro CSV activo (`SD_LOG_ENABLED 1`) | `config.h` |
| USB-UART | CH9102F | `firmware/README.md` |
| Temperatura (obligatoria) | DS18B20 sumergible (modelo **pendiente de confirmar** según la propia documentación), 1-Wire en IO4, pull-up 4.7 kΩ a 3V3 | `ciot_board.h` |
| Humedad (obligatoria) | Horquilla YL-69/FC-28 + módulo YL-38 (LM393), AO→IO36, **VCC desde IO12 solo al medir** | `sensors.cpp` |
| pH (opcional) | ComWinTop **CWT-Soil-PH-V5**, alimentación 10–30 V, salida 0–5 V, divisor 10 k/15 k → IO39 | `config.h`, README |
| Alimentación | Adaptador 12 V 1 A → riel 12 V (pH) + reductor LM2596 o MP1584 a 5.2 V → 1N5819 → pin **5V** | README §2, guía |
| Previsión batería | 18650 en JST + `POWER_BATTERY 1` (deep sleep, envío de `batt_v` por GPIO35) | `config.h`, `main.cpp` |
| Ciclo | Medición + TX cada **300 s** (30 s en modo prueba) | `config.h` |

### 1.2 Arquitectura de potencia interna de la T3 V1.6.1 (esquemático, hoja 4 "POWER")

```
 VBUS (micro-USB) ──►|── D1 BAT20J ──┬──────────────► +5V ──► U8 ME6211 (EN=+5V por R57 10k) ──► +3V3
                                     │                 ▲
 JST P2 "PH-2" ─ VBAT ─ SW SK-12D02 ─ V_BAT ── Q1 Si2307 (P-MOS, G a VBUS con R18 10k a GND)
           │
           ├── U11 TP4054 (VCC = VBUS, PROG R23 = 2 kΩ → 500 mA, LED de carga desde VBUS)
           └── R42 100 k ─┬─ R43 100 k ─ GND      (nodo → R19 0 Ω → IO35)
```

Hechos verificados en el esquemático:

* Pin **5V** del conector JP1 = red **+5V** (hoja 3, JP1 pin 1).
* **LED rojo** de encendido (R22 10 k) va a **VBUS**: no consume con batería. LED verde = IO25 (R20 2 k).
* El puente USB del esquemático publicado (CP2104) toma alimentación de **VBUS** a través de 1N4148: no consume con batería. **El esquemático publicado muestra CP2104, pero la placa real lleva CH9102F → [MEDIR] que tampoco consuma desde batería.**
* El **divisor R42/R43 está del lado de la celda, antes del interruptor**: drena 3.7 V/200 kΩ = **18.5 µA siempre**, incluso con el interruptor en OFF.
* TP4054 solo se alimenta de VBUS; **no tiene entrada de NTC**.
* LilyGO: *"This version does not have BMS, please use a lithium-ion battery with battery protection function"*. Carga: 500 mA.

### 1.3 Qué debe permanecer encendido y qué puede desconectarse

| Elemento | Hoy | ¿Puede desconectarse entre ciclos? |
| :--- | :--- | :--- |
| ESP32 | Siempre activo (red) / deep sleep (batería) | Sí: deep sleep o corte total (TPL5110) |
| SX1278 | Standby 1.6 mA desde `LoRa.begin()` hasta `goToSleep()` | Sí: sleep 0.2 µA hasta el instante de TX |
| OLED | Encendida 8 s por ciclo en modo batería | Sí: solo en arranque en frío |
| DS18B20 | 3V3 permanente | Ya consume < 1 µA en standby (≤ 70 °C); no requiere conmutación en la T3 |
| YL-38 | Solo durante la lectura (IO12) | Ya optimizado |
| **Sonda de pH** | **12 V permanente** | **Debe conmutarse** (ver §6.3) |
| microSD | 3V3 permanente, sin interruptor en la placa | Solo retirando la tarjeta (la placa no permite cortarla) |
| Divisor R42/R43, ME6211, TP4054 | Permanentes (en placa) | Solo cortando toda la placa (TPL5110) o con rediseño |

### 1.4 Hallazgos críticos

1. **Riesgo de seguridad — no conectar una 18650 con la alimentación actual de 12 V.** El reductor entrega ~4.9 V al pin 5V (= red +5V). Sin VBUS, la compuerta de Q1 queda a 0 V (R18) y Q1 conduce: los 4.9 V quedarían aplicados **directamente a la celda**, sin control CC/CV ni límite de 4.2 V (sobrecarga de Li-ion). Si se quiere red + respaldo por batería, los 5 V deben entrar por **VBUS** (micro-USB), no por el pin 5V: así Q1 se abre y el TP4054 carga correctamente.
2. **La sonda de pH no puede alimentarse de una 18650 sin elevador** (10–30 V) y, alimentada de forma permanente, dominaría todo el presupuesto (§4.4). Su consumo y su tiempo de estabilización tras el encendido **no están documentados en el repositorio** y no se pudo obtener el manual.
3. **El modo `POWER_BATTERY 1` actual mantiene la OLED 8 s y la radio en standby en cada ciclo:** el 78 % de la carga activa del ciclo se gasta en esa espera (§4.2).
4. **El piso en deep sleep lo fija la placa, no el ESP32:** de ~99 µA estimados, el ESP32 aporta 10 µA; el resto son el divisor de batería, el LDO y la OLED en sleep.
5. Descartado: `DallasTemperature::setResolution()` solo escribe la EEPROM del DS18B20 si la configuración cambia (`DallasTemperature.cpp` l. 316), así que no hay desgaste por despertar (límite de la hoja: 50 k escrituras).

---

## 2. Consumo individual de componentes

| Componente | Alimentado desde | Operación | Transmisión | Recepción | Reposo | Fuente |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| ESP32-PICO-D4 (chip) | +3V3 | 30–68 mA @240 MHz; 27–44 @160; 20–31 @80 MHz (WiFi/BT apagados) | igual (CPU espera) | — | Light-sleep 0.8 mA; Deep-sleep 10 µA; Hibernación 5 µA | [DS] ESP32 T4-2 |
| SX1278 | +3V3 | Standby 1.6 (máx 1.8) mA | 90 mA @+17 dBm PA_BOOST (banda 433); 120 mA @+20 dBm | 11.5 mA (BW125, bandas 2/3) — el emisor nunca recibe | Sleep 0.2 µA (máx 1 µA) | [DS] SX127x T6, T10 |
| SSD1306 (módulo) | +3V3 | **[MEDIR]** (bomba de carga interna; la hoja solo da ICC con VCC externo: 430/780 µA) | — | — | ≤ 10 µA + ≤ 10 µA (solo máximos) | [DS] SSD1306 |
| DS18B20 | +3V3 permanente | 1 mA típ / 1.5 mA máx durante la conversión (≤ 750 ms a 12 bit) | — | — | 750 nA típ / 1 µA máx hasta 70 °C; ~3 µA a 125 °C; + IDQ 5 µA con DQ en alto | [DS] DS18B20 |
| YL-38 (LM393 + LED + resistencias) + horquilla | IO12, solo ~107 ms/ciclo | ≈ 5 mA según el README (sin hoja de datos del módulo) **[MEDIR]**; el LM393 aporta 0.45–0.8 mA típ, 1 mA máx a 5 V | — | — | 0 (IO12 en bajo) | [DS] LM393 + README |
| CWT-Soil-PH-V5 | Riel 12 V permanente | **[MEDIR] — desconocido** | — | — | No tiene reposo | — |
| Divisor pH R2/R3 (25 kΩ) | Salida del sensor | ≤ 0.2 mA con 5 V | — | — | 0 si la sonda está apagada | [CALC] |
| LED verde IO25 | GPIO | ≈ 0.65 mA (2 kΩ; Vf ≈ 2 V [SUP]) | se enciende en TX | — | 0 | [SCH] + [CALC] |
| LED rojo / LED de carga / USB-UART | VBUS | 0 con batería | — | — | 0 (CH9102F **[MEDIR]**) | [SCH] |
| Divisor batería R42/R43 | VBAT, siempre | 18.5 µA @3.7 V; 21 µA @4.2 V | — | — | igual | [SCH] + [CALC] |
| ME6211 (U8) | +5V | Iq **[MEDIR]** (marcador 40 µA, sin hoja) | — | — | igual | — |
| TP4054 (U11) | VBUS | Fuga desde BAT sin VBUS **[MEDIR]** | — | — | — | — |
| microSD | +3V3, sin interruptor | Escritura **[MEDIR]** (depende de la tarjeta) | — | — | Inactiva **[MEDIR]** | — |
| LM2596 (solo versión red) | 12 V | Iq 5 mA típ / 10 mA máx | — | — | igual | [DS] LM2596 |
| 1N5819 (solo versión red) | — | Vf máx 0.60 V @1 A | — | — | IR máx 1 mA @25 °C | [DS] Vishay |

**Microcontrolador vs placa completa.** El ESP32 aislado duerme con 10 µA; la placa T3 completa por JST suma (estimación) 98.5 µA nominal / 131 µA desfavorable:

| Contribuyente en deep sleep | Nominal | Desfavorable |
| :--- | ---: | ---: |
| ESP32 deep sleep [DS] | 10.0 µA | 10.0 µA |
| SX1278 sleep [DS] | 0.2 | 1.0 |
| SSD1306 sleep (máximo de hoja) [DS] | 20.0 | 20.0 |
| DS18B20 standby + IDQ [DS] | 5.8 | 8.0 |
| Divisor R42/R43 [SCH] | 18.5 | 21.0 |
| ME6211 Iq **[MEDIR]** | 40.0 | 60.0 |
| TP4054 fuga **[MEDIR]** | 1.0 | 5.0 |
| Protección de celda **[MEDIR]** | 3.0 | 6.0 |
| microSD inactiva **[MEDIR]** | 0 (sin tarjeta) | 0 (ver sensibilidad) |
| **Total** | **98.5 µA** | **131 µA** |

> El 40–60 % del piso depende de valores **[MEDIR]**. Es el número que más condiciona la autonomía y el primero que hay que medir (§11).

**Pérdidas del regulador.** Con un LDO, la corriente de la celda ≈ corriente de carga + Iq: las pérdidas no aumentan los mAh, aparecen como la tensión que no se aprovecha (eficiencia energética 3.3/3.7 ≈ 89 %). Un buck-boost al 90 % tomaría de la celda I·3.3/(Vbat·0.9) = 0.99·I a 3.7 V y 0.87·I a 4.2 V: el beneficio real es menor (~7 % de media) y viene sobre todo de aprovechar la celda por debajo de ~3.4 V y de un Iq menor, no de la eficiencia.

---

## 3. Dimensionamiento de baterías

### 3.1 Celdas evaluadas

| Celda | Capacidad | Tensiones | Temperatura | Fuente |
| :--- | :--- | :--- | :--- | :--- |
| Panasonic NCR18650B | 3200 mAh mín. (20 °C), 3350 típ. | 3.6 V nom., carga 4.20 V, corte 2.50 V | Carga 0–45 °C; descarga −20–60 °C; **almacenamiento −20–50 °C** | [DS] |
| Samsung INR18650-25R | 2500 mAh (0.2C) | 3.6 V nom., 4.2 V, corte 2.5 V | 60 °C, 50 días: retención 81.7 %, **recuperación 92.1 %** | [DS] |
| Samsung 35E / LG MJ1 | 3500 mAh (valor comercial) | — | — | **No verificado** en esta sesión |

> Advertencia de compra: no existen 18650 de "6800/9800 mAh"; las de mercado genérico suelen tener una fracción de lo que dicen. Hay que comprar marcas con hoja de datos y **verificar la capacidad de cada celda** con un cargador-analizador antes de armar el paquete.

### 3.2 Serie vs paralelo

| Config. | Tensión (nom./rango) | Energía (NCR18650B) | ¿Encaja en la arquitectura? |
| :--- | :--- | :--- | :--- |
| **1S1P / 1S2P / 1S3P / 1S4P** | 3.6 V (3.0–4.2 V) | 11.5 / 23.0 / 34.6 / 46.1 Wh | **Sí.** Va directo al JST P2: usa Q1, el ME6211, el cargador TP4054 y la medición en GPIO35 que ya están en la placa y en el firmware. Celdas iguales, del mismo lote, igualadas a ±0.05 V antes de unirlas; una protección 1S para el paquete |
| 2S1P | 7.2 V (6.0–8.4 V) | 23.0 Wh | No aporta nada: igual necesita elevador para el pH, otro regulador hacia la T3, BMS con balanceo y cargador 2S; el JST queda sin uso y la medición de batería tiene que rehacerse |
| 3S1P | 10.8 V (9.0–12.6 V) | 34.6 Wh | Alimentaría el pH sin elevador solo por encima de 10 V (≈ 3.33 V/celda), así que el sensor se cae al final de la descarga. Exige BMS 3S, balanceo y un reductor |
| 4S1P | 14.4 V (12.0–16.8 V) | 46.1 Wh | Conserva el "riel de 12 V" actual, pero el **LM2596 consume 5 mA en vacío** [DS]: 3200 mAh × 0.72 / 5 mA ≈ **19 días**. Habría que cambiar el reductor, conmutar el pH a 16.8 V (supera el VGS ±12 V del AO3401A) y usar cargador/BMS 4S. No es apto para aprendices ni para trabajo de campo |

A igual número de celdas, la energía es la misma; lo que cambia es el consumo en vacío de los convertidores y la complejidad. **1S·NP es la opción correcta** y es la que el proyecto ya había previsto ("batería 18650 en el conector JST").

### 3.3 Capacidad útil (fórmula del script)

`C_útil = N · C_celda · k_corte · k_envejec · k_reserva` y la autodescarga se suma como corriente equivalente `N · C_celda · r_mes / 730 h`.

| Factor | Nominal | Desfavorable | Justificación |
| :--- | ---: | ---: | :--- |
| k_corte (no se baja de ~3.4 V por la caída del ME6211 + Q1) | 0.90 | 0.85 | [SUP] forma típica de la curva de descarga; ajustar tras medir el riel de 3V3 con la batería baja |
| k_envejec | 1.00 | 0.80 | [SUP] |
| k_reserva (no llegar a la protección) | 0.80 | 0.80 | [SUP] margen de diseño del 20 % |
| Autodescarga | 2 %/mes | 5 %/mes | [SUP]. Referencia real [DS 25R]: a 60 °C durante 50 días se pierde el 18.3 % (10.4 % reversible + 7.9 % permanente) |

### 3.4 Implicación ambiental

En el compostaje el límite es la **temperatura**: la hoja de la NCR18650B limita el almacenamiento a 50 °C y la carga a 0–45 °C, y la guía del proyecto ya advierte que la caja al sol supera los 50 °C. El dato de la 25R a 60 °C muestra que el calor degrada la celda de forma permanente. La batería debe ir **a la sombra, lejos de la pila y fuera de la caja de electrónica** (recomendado: una caja IP65 propia, más abajo en la estaca) y **nunca debe cargarse en campo caliente** con el TP4054, que no tiene NTC.

---

## 4. Presupuesto energético

### 4.1 Tiempo en aire (fórmula SX1276 §4.1.1.7)

SF9, BW125, CR4/5, preámbulo 8, cabecera explícita, CRC: trama típica de 46 B → **308 ms**; trama máxima de 51 B → 329 ms. (SF8: 164 ms; SF10: 576 ms.) El comentario de `main.cpp` (~0.4 s) es conservador.

### 4.2 Ciclo con el firmware actual en `POWER_BATTERY 1` (cada 300 s, nominal)

| Fase | t | I | Carga |
| :--- | ---: | ---: | ---: |
| Arranque tras deep sleep **[MEDIR]** | 300 ms | 50.0 mA | 15.0 mA·s |
| setup (delay 50, OLED, LoRa.begin, SD.begin) | 120 ms | 54.6 | 6.6 |
| DS18B20 12 bit, espera activa | 750 ms | 55.6 | 41.7 |
| Higrómetro (100 ms + 32 muestras) | 107 ms | 59.6 | 6.4 |
| ADC pH + batería | 12 ms | 54.6 | 0.7 |
| TX +17 dBm | 308 ms | 143.7 | 44.3 |
| microSD **[MEDIR]** | 100 ms | 94.6 | 9.5 |
| **OLED visible 8 s (`BATTERY_OLED_ON_MS`)** | **8000 ms** | 54.6 | **436.8** |
| **Total activo** | 9.7 s | | **560.8 mA·s** (peor: 823) |

### 4.3 Ciclo con firmware optimizado, sin cambiar hardware (perfil B)

| Fase | t | I | Carga |
| :--- | ---: | ---: | ---: |
| Arranque **[MEDIR]** | 300 ms | 50.0 mA | 15.0 mA·s |
| setup mínimo, `LoRa.sleep()` inmediato, CPU a 80 MHz | 50 ms | 25.0 | 1.3 |
| DS18B20 con el ESP32 en light-sleep | 750 ms | 1.8 | 1.4 |
| Higrómetro | 107 ms | 30.0 | 3.2 |
| ADC | 12 ms | 25.0 | 0.3 |
| TX +17 dBm | 313 ms | 115.0 | 36.0 |
| **Total activo** | 1.53 s | | **57.1 mA·s** (peor: 78.8) |

A 15 min el reposo aporta 98.5 µA × 898 s = 88.5 mA·s: **el 61 % del ciclo es el piso de reposo de la placa**.

### 4.4 Corriente media sin pH (mA) frente al intervalo de envío

| Perfil | Caso | 5 min | 10 min | **15 min** | 20 min | 30 min |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| A — firmware actual | nom / peor | 1.965 / 2.871 | 1.032 / 1.501 | 0.721 / 1.044 | 0.565 / 0.816 | 0.409 / 0.588 |
| B — firmware optimizado, sin SD | nom / peor | 0.288 / 0.393 | 0.193 / 0.262 | **0.162 / 0.218** | 0.146 / 0.196 | 0.130 / 0.175 |
| C — optimizado con SD (escritura, sin idle) | nom / peor | 0.310 / 0.437 | 0.204 / 0.284 | 0.169 / 0.233 | 0.151 / 0.207 | 0.134 / 0.182 |
| D — TPL5110 + optimizado | nom / peor | 0.194 / 0.270 | 0.098 / 0.138 | **0.067 / 0.095** | 0.051 / 0.073 | 0.035 / 0.051 |

Sensibilidad a la microSD inactiva (perfil C, 15 min): 50 µA → 0.219 mA; 200 µA → 0.369; 500 µA → 0.668; 1 mA → 1.167 mA. Una tarjeta con mucho consumo en reposo puede **duplicar o septuplicar** la corriente media.

### 4.5 Sonda de pH: corriente media extra en la celda (elevador a 12 V, η = 0.85 [SUP])

`I_bat = 12 V · I_12 / (η · 3.7 V)` aplicada durante t_on cada T. Como el consumo de la sonda es desconocido, se tabula:

| I a 12 V | t_on | cada 15 min | cada 60 min | cada 180 min |
| ---: | ---: | ---: | ---: | ---: |
| 5 mA | 30 s | 0.64 mA | 0.16 mA | 0.05 mA |
| 10 mA | 10 s | 0.42 | 0.11 | 0.04 |
| 10 mA | 30 s | 1.27 | **0.32** | 0.11 |
| 10 mA | 60 s | 2.54 | 0.64 | 0.21 |
| 10 mA | 300 s | 12.7 | 3.18 | 1.06 |
| 20 mA | 300 s | 25.4 | 6.36 | 2.12 |

Encendida de forma permanente (10 mA a 12 V → ~38 mA en la celda), la sonda agotaría una 18650 en ~3 días. **Con cualquier precalentamiento de más de unos 30 s, el pH supera a todo el resto del nodo junto.**

---

## 5. Autonomía con diferentes cantidades de 18650 (NCR18650B, días)

| Escenario | Caso | I media | 1P | **2P** | 3P | 4P |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| A firmware actual, 5 min, sin pH | nom | 1.965 mA | 47 | 90 | 129 | 166 |
| | peor | 2.871 | 23 | 44 | 62 | 77 |
| **B optimizado, 15 min, sin pH** | nom | 0.162 | 385 | **569** | 678 | 749 |
| | peor | 0.218 | 166 | **221** | 248 | 265 |
| B + pH 10 mA·30 s cada 60 min | nom | 0.480 | 169 | 293 | 388 | 462 |
| | peor | 0.616 | 87 | 138 | 171 | 194 |
| B + pH 10 mA·60 s cada 15 min | nom | 2.706 | 34 | 67 | 97 | 126 |
| B + pH 20 mA·300 s cada 60 min | nom | 6.522 | 15 | 29 | 42 | 56 |
| **D TPL5110, 15 min, sin pH** | nom | 0.067 | 622 | 793 | 873 | 920 |
| | peor | 0.095 | 231 | 272 | 289 | 299 |
| D + pH 10 mA·30 s cada 60 min | nom | 0.385 | 203 | 343 | 445 | 522 |
| | peor | 0.492 | 102 | 156 | 189 | 212 |

(25R y celdas de 3500 mAh en la salida del script.) Observaciones:

* En el caso desfavorable, con 3P o más **domina la autodescarga supuesta (5 %/mes)**: agregar celdas rinde cada vez menos. El rendimiento real de 3P/4P depende de la calidad de las celdas y de la temperatura.
* **Sin pH**, la meta de 6–12 meses se cumple con **1S2P + firmware optimizado** (7.3 meses en el peor caso, 18 meses en el nominal).
* **Con pH**, el resultado depende de dos datos que no tenemos. Con 10 mA·30 s por hora, 6 meses en el peor caso exigen 4P (perfil B) o 3P + TPL5110 (perfil D). Con 60 s o más de estabilización, solo es viable con **panel solar**.

---

## 6. Optimización energética

### 6.1 Firmware (sin tocar hardware) — impacto estimado de 1.97 mA a 0.16 mA

1. **Sin OLED en despertares por temporizador**: inicializarla y mostrarla solo en arranque en frío (RESET o encendido), como ya ocurre con la ventana de 3 s. Ahorra el 78 % de la carga activa. No usar IO0/BOOT para despertar: es un pin de arranque y, pulsado durante el despertar, puede dejar el ESP32 en modo descarga.
2. `LoRa.sleep()` justo después de `ciot_radio_begin()`; `beginPacket()` ya pasa a standby. La radio deja de estar 9.5 s en standby (1.6 mA).
3. `setCpuFrequencyMhz(80)` al inicio de `setup()` (20–31 mA en vez de 30–68 mA).
4. Conversión del DS18B20 sin bloquear (`setWaitForConversion(false)`) con el ESP32 en **light-sleep 750 ms** (0.8 mA). Se conservan la resolución de 12 bit y los 3 reintentos: no se sacrifica confiabilidad.
5. **Intervalo de 15 min** (`TX_INTERVAL_S 900`). Es compatible con el backend: la alerta `STALE_NODE` salta a los 60 min (tolera 3 tramas perdidas) y la regla de fases (media móvil de 3 lecturas, 2 lecturas ≥ 45 °C) sigue cubriendo 45 min, muy por debajo de la dinámica térmica de una pila. De 15 a 30 min solo se gana un 20 %, porque domina el piso de reposo.
6. Grabar en NVS solo en arranque en frío o cada N ciclos: la RTC RAM ya conserva `seq` durante el deep sleep.
7. **Umbrales de batería** (medida en reposo, antes de transmitir): < 3.50 V → omitir pH y pasar a 60 min; < 3.35 V → enviar una última trama y hacer `esp_deep_sleep_start()` sin temporizador. Los umbrales se ajustan midiendo el riel de 3V3 con la batería baja (ESP32 y DS18B20 requieren ≥ 3.0 V).
8. Opcional y **solo con datos de enlace**: bajar de +17 dBm o pasar a SF8 (ahorro de ~12 % del total a 15 min). El receptor ya muestra RSSI/SNR; obliga a regrabar ambas placas. La hoja no tabula la corriente PA_BOOST por debajo de +17 dBm: hay que medirla. **No** se recomienda una trama binaria: rompe la trama legible, que es una decisión educativa del proyecto.

### 6.2 Componentes con consumo innecesario

| Elemento | Consumo | Acción |
| :--- | :--- | :--- |
| OLED 8 s/ciclo | 437 mA·s/ciclo | Firmware (6.1-1) |
| Radio en standby durante la medición | 1.6 mA × 9.5 s | Firmware (6.1-2) |
| Sonda de pH en 12 V permanente | [MEDIR], ~decenas de mA | Conmutarla (6.3) |
| microSD inactiva | [MEDIR] | Medir; si supera ~50 µA, retirar la tarjeta en la versión de batería (el receptor ya registra CSV y el backend guarda todo) |
| Divisor R42/R43 | 18.5 µA permanentes | Solo con TPL5110 o rediseño (se necesita para medir la batería) |
| LM2596 (solo versión red) | 5 mA en vacío | Irrelevante en red; **no** usarlo con batería |
| LED del YL-38 | ~107 ms por ciclo | Despreciable; no vale la pena intervenir |

### 6.3 Conmutación con MOSFET

* **pH**: interruptor del lado alto en la entrada del elevador (AO3401A, P-MOS, VGS(th) −0.5 a −1.3 V, RDS(on) < 85 mΩ a −2.5 V [DS]) excitado por un N-MOS (AO3400 o 2N7000) desde un GPIO: con un P-MOS directo al GPIO de 3.3 V la compuerta quedaría a −0.9 V con la batería a 4.2 V y no cerraría del todo. Mientras la sonda se estabiliza, el ESP32 queda en deep sleep con `gpio_hold_en()` sobre el pin de habilitación (≈ 10 µA en vez de 25 mA). El firmware ya envía `NA` si `ph_v` < 0.05 V, así que una sonda apagada o averiada no genera lecturas falsas.
* **GPIO para habilitar el pH**: no quedan salidas libres. Si la versión de batería no lleva microSD, **IO13** (CS de la SD) queda libre y no es pin de arranque. Si se conserva la SD, **IO25** (LED verde, que se encendería con el pH). Hay que decidirlo, porque los pines de sensores están impresos en la guía.
* **Frecuencia del pH**: medirlo cada 60 min y repetir el último valor en las tramas intermedias (con vencimiento: `NA` si tiene más de 2 periodos). Es un cambio de semántica de la trama que el equipo debe aprobar y documentar en `lora-protocol.md`.
* **Corte total de la placa (TPL5110)**: ver §7. Elimina el piso de 99 µA (ME6211, divisor, OLED, DS18B20 y SD quedan sin alimentación). El firmware ya lo admite, porque `SEQ_PERSIST_NVS 1` conserva la secuencia sin RTC RAM.

---

## 7. Arquitectura de alimentación propuesta

### 7.1 Diagrama de bloques

```mermaid
flowchart LR
  subgraph PACK["Caja de batería IP65 (sombra)"]
    C["2× 18650 en paralelo (1S2P)<br/>misma marca y lote"] --> BMS["Protección 1S<br/>DW01A + FS8205A"]
    BMS --> F["Fusible 2 A"]
  end
  F -->|"cable 2 hilos por PG9 '12V'"| J2["J2 placa de conexiones<br/>(ahora VBAT)"]
  J2 --> TPL["(Fase 2) TPL5110 + AO3401A<br/>corte total cada 15 min"]
  TPL --> JST["JST PH 2.0 (P2) T3 V1.6.1"]
  J2 --> SWPH["AO3401A + AO3400<br/>(GPIO pH_EN)"] --> BOOST["Elevador → 12.0 V<br/>MT3608 o TPS61040"] --> PH["CWT-Soil-PH-V5<br/>10–30 V"]
  JST --> Q1["Q1 Si2307"] --> LDO["ME6211 3V3"]
  LDO --> ESP["ESP32-PICO-D4"] & SX["SX1278"] & OLED["SSD1306"] & DS["DS18B20"]
  ESP -->|"IO12 solo al medir"| YL["YL-38 + horquilla"]
  JST --> DIV["R42/R43 → IO35<br/>medición Vbat"]
  USB["micro-USB 5 V (taller)"] -.->|"VBUS: TP4054 500 mA"| JST
  SOLAR["(Futuro) Panel 6 V 1–2 W<br/>+ cargador con NTC"] -.-> C
```

### 7.2 Esquema eléctrico propuesto (fase inmediata + módulo pH; TPL5110 opcional)

```
                      CAJA DE BATERÍA                                       CAJA EMISOR
  ┌──────────────────────────────────────────┐
  │ BT1 18650 ─┬─ BT2 18650   (1S2P)          │
  │  (+)───────┴──────── B+  ┌──────────┐ P+ ─┼── F1 2 A ──┬───────────────────────────────┐
  │                          │ BMS 1S   │     │            │                               │
  │  (−)───────┬──────── B−  │ DW01A +  │ P− ─┼─────────┐  │                               │
  │  (−)───────┘             │ FS8205A  │     │         │  │                               │
  └──────────────────────────┴──────────┴─────┘         │  │                               │
                                                        │  │  (Fase 2, opcional)            │
             GND común ◄────────────────────────────────┘  │   TPL5110: VDD=P+, GND          │
                                                           │   DELAY/M_DRV ─ REXT 68.1 kΩ 1 % (+330 Ω) → 900 s
                                                           │   DRV ──► G  Q4 AO3401A  S ◄─ P+  (100 kΩ G-S)
                                                           │                         D ──► VBAT_T3
                                                           │   DONE ◄── IO13/IO25 tras la TX (100 kΩ a GND)
                                                           │   (sin Fase 2: VBAT_T3 = P+)
                                                           ▼
                                               JST PH 2.0 → P2 de la T3 (pin 2 = VCC, pin 1 = GND según [SCH];
                                               verificar la polaridad del cable con el multímetro antes de conectar)

  Módulo pH (en la placa de módulos, en lugar del reductor 12→5 V):
     P+ ──┬── 100 kΩ ──┐
          │            │
          S  Q2 AO3401A G ◄────── D  Q3 AO3400/2N7000   S ── GND
          D            │            G ◄─ 1 kΩ ◄─ GPIO pH_EN (IO13 sin SD | IO25 con SD)
          │            └ (G de Q2)  G ── 100 kΩ ── GND (apagado durante el arranque)
          ▼
     VIN+ elevador (MT3608 o TPS61040) — VOUT ajustado a 12.0 V con multímetro ANTES de conectar
          VOUT+ ── pH marrón (+V) ;  VOUT− = GND ── pH negro y azul
     pH amarillo ── R2 10 kΩ ── IO39 ── R3 15 kΩ ── GND        (sin cambios)
     C 100 µF/25 V en la salida del elevador (arranque de la sonda) [verificar con la corriente medida]

  Sin cambios: DS18B20 en 3V3 + R1 4.7 kΩ en IO4; YL-38 VCC en IO12, AO en IO36; medición de batería en GPIO35 (divisor de la placa).
  PROHIBIDO en la versión de batería: reductor LM2596/MP1584 → D1 → pin 5V. Para red + respaldo, alimentar 5 V por VBUS (micro-USB).
```

### 7.3 Reguladores

| Necesidad real | Opción | Veredicto |
| :--- | :--- | :--- |
| 3.3 V para la T3 | LDO ME6211 integrado | **Se mantiene** (no se puede reemplazar sin modificar la placa). Inyectar 3.3 V externos en el pin 3V3 no es seguro sin conocer el comportamiento inverso del ME6211 (hoja no recuperada) |
| 3.3 V en una placa propia | TPS63802 buck-boost (1.3–5.5 V, Iq 11 µA) o TPS7A02 LDO (Iq 25 nA, caída máx. 270 mV) | Para el rediseño |
| 12 V para el pH | Boost: TPS61040 (1.8–6 V, hasta 28 V, Iq 28 µA) o módulo MT3608 (hoja no recuperada) | **Necesario**, siempre conmutado en la entrada |
| Buck | LM2596 Iq 5 mA | **No apto** para batería |

### 7.4 Protección, carga y monitoreo

* **Protección**: módulo 1S DW01A + FS8205A (sobrecarga, sobredescarga y cortocircuito) más fusible de 2 A en P+. Celdas en paralelo, iguales y equilibradas antes de unirlas. Umbrales del DW01A **[MEDIR/confirmar con la hoja del proveedor]**.
* **Sobredescarga**: corte por firmware a 3.35 V como primera barrera y el BMS como última.
* **Carga**: en taller y a temperatura ambiente. Opción A: micro-USB de la T3 (TP4054, 500 mA: ~14 h para 6.4 Ah). Opción B: módulo TP4056 con protección conectado al paquete (1 A con R_PROG = 1.2 kΩ [DS]). Con TPL5110, solo la opción B: el P-MOS de corte impide cargar por el JST.
* **Monitoreo**: ya existe (GPIO35 → `batt_v` en la trama → backend). Agregar una alerta `LOW_BATTERY` en `backend/internal/compost/phases.go` (cambio pequeño y opcional). Se puede sumar un **segundo DS18B20 dentro de la caja de batería, en el mismo bus 1-Wire de IO4** (sin pines nuevos), para registrar la temperatura del paquete.

### 7.5 Panel solar (versión futura)

Con el perfil B + pH (0.48 mA × 3.7 V ≈ 43 mWh/día), un panel de 6 V y 1 W con 4 h equivalentes de sol y un rendimiento global del 50 % [SUP] produce ~2 Wh/día: **unas 45 veces el consumo**. El nodo pasa a ser energéticamente positivo y basta con 1S1P–1S2P como reserva para periodos nublados (sin sol, 1S2P cubre 9 meses en el caso nominal con pH). Requisitos: un cargador **con NTC** que corte por debajo de 0 °C y por encima de 45 °C (el TP4054 no lo tiene), panel sin sombra y limpieza periódica, y la entrada por el lado del paquete. CN3791 (MPPT) es un candidato habitual, pero su hoja no se pudo verificar en esta sesión.

---

## 8. Componentes adicionales

| # | Componente | Cant. | Fase | Nota |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Celda 18650 de marca con hoja de datos (NCR18650B, 25R o equivalente ≥ 2500 mAh) | 2 | Inmediata | Del mismo lote; verificar su capacidad |
| 2 | Portapilas 2×18650 en paralelo (o soldadura por puntos con fleje de níquel) | 1 | Inmediata | Se prefiere fleje soldado por las vibraciones |
| 3 | Módulo de protección 1S DW01A + FS8205A (≥ 3 A) | 1 | Inmediata | |
| 4 | Portafusible + fusible de 2 A | 1 | Inmediata | |
| 5 | Cable con conector JST PH 2.0 mm de 2 polos | 1 | Inmediata | P2 = "PH-2" [SCH]; **verificar polaridad** |
| 6 | Caja IP65 pequeña para la batería + prensaestopas PG7 + gel de sílice | 1 | Inmediata | Va a la sombra, en la estaca |
| 7 | Módulo cargador TP4056 con protección (micro-USB/USB-C) | 1 | Inmediata | Para cargar en taller |
| 8 | Elevador MT3608 (o TPS61040 en placa propia), ajustado a 12.0 V | 1 | Con pH | |
| 9 | AO3401A (P-MOS, SOT-23) + AO3400 o 2N7000 + resistencias 100 kΩ (×2) y 1 kΩ | 1 juego | Con pH | |
| 10 | Condensador electrolítico 100 µF/25 V | 1 | Con pH | |
| 11 | TPL5110 (o breakout) + AO3401A + REXT 68.1 kΩ 1 % (+330 Ω) + 100 kΩ | 1 juego | Fase 2 | |
| 12 | DS18B20 adicional (temperatura del paquete) | 1 | Recomendado | Mismo bus en IO4 |
| 13 | Medidor INA219 o multímetro con rango de µA | 1 | Medición | Imprescindible para cerrar los [MEDIR] |
| 14 | Panel 6 V 1–2 W + cargador solar con NTC | 1 | Futura | |

Todos son de catálogo y no hay ninguno a medida. Cotizar en las tiendas locales habituales (Electronilab, Vistronica, Sigma Electrónica, Didácticas Electrónicas, entre otras). **No se incluyen precios**: no se verificaron en esta sesión.

---

## 9. Autonomía: condiciones normales y desfavorables (configuración recomendada 1S2P)

| Configuración | Normal | Desfavorable |
| :--- | ---: | ---: |
| Firmware actual (`POWER_BATTERY 1`), 5 min, sin pH | 90 días (3 meses) | 44 días |
| **Firmware optimizado, 15 min, sin pH** | **569 días (18.7 meses)** | **221 días (7.3 meses)** |
| + pH 10 mA·30 s por hora [supuesto] | 293 días (9.6 meses) | 138 días (4.5 meses) |
| + TPL5110, sin pH | 793 días | 272 días (8.9 meses) |
| + TPL5110 + pH 10 mA·30 s por hora | 343 días (11.3 meses) | 156 días (5.1 meses) |
| + panel solar 1 W | Limitado por la vida útil de la celda y de las sondas (la de pH dura ~1 año según el README), no por la energía | |

Condición desfavorable = máximos de hoja de datos, CPU al máximo de su rango, ME6211/TP4054/BMS con valores altos, 20 % de envejecimiento, 5 %/mes de autodescarga y reserva del 20 %.

---

## 10. Recomendación técnica

**Configuración**: **1S2P** con celdas de marca, protección 1S y fusible, en una caja de batería a la sombra, conectada al **JST de la T3**. El paquete reemplaza al adaptador de 12 V en la versión de campo. Se mantienen la placa, los sensores, los pines, la trama v1 y el backend.

**Justificación**: es la única topología que usa la ruta de batería, la medición en GPIO35 y el `POWER_BATTERY` que el proyecto ya tenía previstos. Con 2 celdas se cumplen 6 meses en el peor caso y 12 en el nominal para T + H. Una tercera o cuarta celda rinde poco por la autodescarga y solo se justifica si el pH resulta caro y no se instala panel.

**Relación con decisiones previas**: la revisión A del CAD (commit `36cea20`, `build_soporte_modular_18650()`) preveía una bandeja interna para **una** 18650 dentro de la caja del emisor, y la revisión B la reemplazó por la placa de módulos. Esta propuesta cambia esa previsión por dos motivos cuantificados: (1) con 1P el peor caso da 166 días (< 6 meses) incluso con el firmware optimizado; (2) la caja del emisor puede superar los 50 °C al sol (guía, §instalación), por encima del límite de almacenamiento de la NCR18650B, y la celda compartiría espacio con la electrónica en un ambiente húmedo. Si se prefiere mantener la batería dentro de la caja, hay que verificar en el modelo FreeCAD que quepa un portapilas 2×18650 (~77 × 41 × 21 mm) en lugar del reductor y asegurar que la caja quede a la sombra.

### Implementable de inmediato (firmware y cableado, sin rediseño)

1. Cambios de firmware de §6.1 (OLED, radio en sleep, 80 MHz, light-sleep en la conversión, 900 s, umbrales de batería, NVS). Pasar de 1.97 mA a 0.16 mA alarga ~12 veces la autonomía.
2. Paquete 1S2P protegido al JST, `POWER_BATTERY 1`, sin reductor ni adaptador de 12 V en la versión de batería. **Agregar a la guía la advertencia del §1.4-1.**
3. `PH_ENABLED 0` en la versión de batería hasta medir la sonda; el pH sigue disponible en la versión de red.
4. Decidir sobre la microSD del emisor después de medir su consumo en reposo.
5. Campaña de medición (§11).

### Modificación moderada (placa auxiliar; la T3 y la caja se conservan)

6. Módulo de pH conmutado (AO3401A + elevador a 12 V), con la frecuencia y el precalentamiento definidos por la medición.
7. TPL5110 para cortar la placa entre ciclos: pasa de 99 µA a ~3 µA de reposo.
8. DS18B20 de temperatura del paquete en el mismo bus.

### Requiere rediseño

9. PCB propia con ESP32 y SX1278 en módulos, regulador de bajo Iq (TPS63802/TPS7A02), divisor de batería conmutado, riel de sensores conmutado, cargador con NTC/MPPT solar y medidor de carga (fuel gauge): reposo ~10–15 µA sin el TPL5110.
10. Panel solar integrado (imprescindible si el pH necesita más de ~30 s encendido por medición).
11. Revisión mecánica: alojamiento térmico de la batería y paso de cables (la caja actual está diseñada para un adaptador de 12 V).

**Viabilidad de la meta**: **6–12 meses es viable con 2×18650 para temperatura y humedad** con solo cambios de firmware. **Con pH, 6 meses en el peor caso no está garantizado sin medir la sonda**: con un consumo ≤ 10 mA y ≤ 30 s de estabilización hacen falta TPL5110 y 3 celdas; con más tiempo, la solución es el panel solar.

---

## 11. Datos que faltan y cómo obtenerlos

| # | Dato | Por qué importa | Cómo obtenerlo |
| :--- | :--- | :--- | :--- |
| 1 | **Manual de la CWT-Soil-PH-V5**: corriente a 12 V, tensión mínima real, **tiempo de estabilización tras encenderla** | Decide si el pH cabe en el presupuesto | Enviar el PDF del fabricante, o medir: alimentarla con 12 V a través de un amperímetro y registrar `ph_v` a 1 Hz durante 10 min desde frío, en buffer 6.86 y en compost (5 repeticiones). t_estab = tiempo hasta quedar a ±42 mV (±0.05 pH) del valor con alimentación continua |
| 2 | Corriente de la placa en deep sleep (incluye ME6211 y TP4054) | Representa el 60 % del ciclo | Multímetro en µA en serie con el JST y un interruptor que lo puentee durante el despertar; o INA219 |
| 3 | Perfil del despertar (duración y corriente del arranque) | Fase "Arranque [MEDIR]" | Shunt de 1 Ω + osciloscopio, o INA219 a alta velocidad |
| 4 | Consumo del CH9102F con batería | El esquemático publicado muestra CP2104 | Incluido en la medición 2 (con y sin USB) |
| 5 | microSD: corriente en reposo y en escritura | Puede dominar el reposo | Medición 2 con y sin tarjeta |
| 6 | YL-38: corriente real | 5 mA es una estimación del README | Amperímetro en el cable de IO12 en modo prueba |
| 7 | OLED encendida | Solo cuenta en el arranque en frío | Medición 2 con la pantalla activa |
| 8 | Capacidad real de las celdas compradas | Riesgo de celdas falsas | Cargador-analizador a 0.2C |
| 9 | Modelo y umbrales del BMS comprado | Sobredescarga | Hoja del proveedor |
| 10 | Margen del enlace (RSSI/SNR en el receptor) | Decide la potencia y el SF | Ya se registra en el receptor (OLED y CSV) |
| 11 | Temperatura dentro de las cajas | Vida de la celda | Segundo DS18B20 o termómetro con registro, durante una semana |
| 12 | Espacio para el portapilas 2×18650 en la caja del emisor, si no se usa caja aparte | Mecánica | Modelo FreeCAD `hardware-cad/emisor` |

Con los datos 1 y 2 basta con reemplazar los valores `[MEDIR]` en `P = {...}` del script y volver a ejecutarlo para obtener la autonomía definitiva.
