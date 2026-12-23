# Firmware CompostIOT — TTGO LoRa32 V2.1_1.6 (433 MHz)

Firmware del **Nodo Emisor** (sensores en la pila de compost) y del **Nodo Receptor / Gateway**
(junto al PC o con WiFi) para dos placas **LILYGO TTGO LoRa32 V2.1_1.6** (T3 V1.6.1: ESP32-PICO-D4,
4 MB flash, SX1278 433 MHz, OLED SSD1306 128×64, USB CH9102F, ranura microSD).

Protocolo de radio y trama: [`specs/lora-protocol.md`](../specs/lora-protocol.md).
API de ingesta: [`specs/api-contract.md`](../specs/api-contract.md).

## 1. Estructura

Un **solo proyecto PlatformIO** con varios entornos. Se eligió así (y no dos carpetas con dos
`platformio.ini`) para que emisor y receptor compartan, sin copias, la misma biblioteca de trama,
los mismos pines y los mismos parámetros de radio: es imposible grabar una placa con SF9 y la otra
con SF10 por descuido.

```text
firmware/
├── platformio.ini            entornos: emisor, emisor_test, emisor_bateria, emisor_bateria_test,
│                             receptor, receptor_bateria, native
├── include/
│   ├── ciot_board.h          pines de la placa y de los sensores
│   └── ciot_radio.h          433 MHz, SF9, BW125, CR4/5, preámbulo 8, sync 0x12, CRC
├── lib/
│   ├── ciot_frame/           CRC-16/CCITT-FALSE + armar/validar trama CIOT|v1 (sin Arduino)
│   ├── ciot_calc/            divisor, recta de pH y % de humedad (sin Arduino, probado en PC)
│   └── ciot_json/            JSON para POST /api/v1/ingest/readings (ArduinoJson)
├── src/
│   ├── emisor/               main.cpp, sensors.cpp/.h, config.h  ← configurar aquí
│   └── receptor/             main.cpp, uplink.cpp/.h, config.h, secrets.example.h
└── test/                     pruebas unitarias en el PC (Unity): test_ciot_frame, test_ciot_calc
```

Bibliotecas (versiones fijas en `platformio.ini`): plataforma `espressif32@6.9.0` (Arduino-ESP32
2.0.17), `sandeepmistry/LoRa@0.8.0`, `olikraus/U8g2@2.36.18`, `paulstoffregen/OneWire@2.3.8`,
`milesburton/DallasTemperature@3.11.0`, `bblanchon/ArduinoJson@7.4.3`.

## 2. Conexiones del Nodo Emisor

Alimentación: **adaptador 12 V DC, 1 A → D2 (1N5819) → riel 12V → módulo reductor (buck) LM2596 o MP1584 ajustado a
5.2 V → D1 (1N5819) → pin 5V de la TTGO**. El riel de 12 V alimenta también la sonda de pH. PWR en la trama es `M`.

- **D2** protege el reductor y la sonda de pH si el adaptador se conecta al revés: no pasa corriente y nada enciende.
  Resta 0.2–0.6 V: con un adaptador al 95 % (11.4 V) quedan ≥ 10.8 V, por encima de los 10 V que pide la sonda.
- **D1** evita que los 5 V del USB regresen por el reductor hacia el riel de 12 V cuando el adaptador está
  desconectado. En sentido contrario, el puerto USB ya está protegido por la propia placa (Schottky BAT20J entre
  VBUS y +5V): el pin 5V no alimenta el computador aunque el USB esté en 4.75 V.
- Usar un adaptador de **1 A** con protección de cortocircuito. No lleva fusible aparte: ese adaptador ya limita la
  corriente al valor que soportan los diodos, y un PTC no alcanzaría a disparar con ella.

> ⚠️ **Ajustar la salida del buck a 5.2 V (máx. 5.25 V) con multímetro ANTES de conectar la TTGO.** Ese voltaje se mide en OUT+; después de D1 quedan 4.7–5.1 V con la placa encendida. Estos módulos
> suelen venir de fábrica con una salida mayor (hasta 12 V o más) y quemarían la placa.

| Riel / GPIO | Cable (sugerido) | Se conecta a | Notas |
| :--- | :--- | :--- | :--- |
| **12 V** | café | Adaptador 12 V (+) → D2 (1N5819, banda hacia 12V) → buck **IN+** y pH **marrón** (+V) | En el riel 11.0–12.5 V. La sonda de pH acepta 10–30 V |
| **5 V** | rojo | Buck **OUT+** → D1 (1N5819, banda hacia 5V) → TTGO **5V** | Buck a 5.2 V; en el riel ~4.9 V (sin la TTGO, hasta 5.2 V) |
| **3V3** | naranja | DS18B20 **VDD** + un extremo de la **resistencia 4.7 kΩ** | |
| **GND** | negro | Adaptador (−), buck IN− y OUT−, TTGO GND, DS18B20 GND, YL-38 GND, pH **negro** y **azul**, R3 15 kΩ | GND común para todo |
| **IO4** | amarillo | DS18B20 **DQ** + otro extremo de la 4.7 kΩ | Pull-up obligatoria. *Modelo del sensor de temperatura pendiente de confirmar; el firmware asume DS18B20.* |
| **IO36** (S_VP / VP) | azul | YL-38 **AO** | ADC1_CH0, solo entrada |
| **IO12** | morado | YL-38 **VCC** | Alimenta el higrómetro **solo mientras mide** (ver nota) |
| — | — | YL-38 ↔ horquilla YL-69/FC-28 (2 hilos) | La horquilla va en la pila; el módulo YL-38 queda dentro de la caja. `DO` no se usa |
| **IO39** (S_VN / VN) | verde | Nodo del divisor: pH **amarillo** → **R2 10 kΩ** → IO39 → **R3 15 kΩ** → GND | V_sensor = V_adc × 25/15; 5 V → 3.0 V en IO39 |
| 34 | — | libre | Reserva (solo entrada, ADC1_CH6) |
| JST batería | — | **vacío** en esta versión; 2×18650 (variante con batería) | Solo con el entorno `emisor_bateria` y **sin** el reductor en el pin 5V (ver §11); mide en GPIO35 (divisor ×2 integrado) |

**Sonda de pH ComWinTop CWT-Soil-PH-V5** (salida 0–5 V): marrón = +V (12 V), negro = GND,
amarillo = salida analógica +, azul = salida analógica − (a GND). Rango pH 3–9, recta de fábrica
`pH = 1.2 · V + 3`.

**¿Por qué IO12 alimenta el higrómetro?** Un higrómetro resistivo con corriente continua permanente
se corroe por electrólisis en pocas semanas. El firmware pone IO12 en ALTO, espera
`HUM_POWER_SETTLE_MS` (100 ms), toma `HUM_SAMPLES` lecturas y lo vuelve a BAJO. No hace falta transistor:
con el circuito usual del YL-38 a 3.3 V el consumo calculado es ≈ 5 mA (dos LED con 1 kΩ: 3.0; LM393: ≤ 1.0;
potenciómetro, pull-up de DO y horquilla con 10 kΩ cada uno: 0.33 × 3), y mojar o cortocircuitar la horquilla solo
suma 0.33 mA porque la limita su resistencia de 10 kΩ. IO12 entrega típicamente hasta 40 mA (hoja de datos del
ESP32, tabla 5-3) a la máxima intensidad de salida. *Los valores del módulo varían entre fabricantes: para
confirmarlo, alimentar el YL-38 desde 3V3 con el multímetro en mA en serie; si pasa de 12 mA, no usarlo en IO12.*

IO12 es además un **pin de arranque** del ESP32 (MTDI): debe estar en
BAJO al encender (BAJO = memoria flash a 3.3 V). Por eso el firmware lo deja como salida en BAJO
desde la primera instrucción y **nada externo debe tirarlo a ALTO** (no poner pull-up en IO12).

**microSD en el emisor:** opcional y permitida. La ranura comparte IO12 (DAT2) e IO4 (DAT1), pero en modo SPI la
tarjeta no usa esas líneas y las pull-up de la placa (R37, R38) figuran sin montar en el esquemático. Si con una
tarjeta concreta la placa no arranca, esa tarjeta tira IO12 a ALTO: retirarla. El receptor ya registra lo mismo.

**Interruptor lateral ON/OFF:** solo corta la batería del JST; ni el pin 5V ni el USB pasan por él. Sin batería
va en *OFF*: si alguien enchufa una por error, queda desconectada.

**Primera energización:** los puntos de prueba con el multímetro y su valor esperado están en la guía completa
(parte Electrónica; los datos viven en `docs-typst/diagramas.typ`). Hacerlos antes de conectar los hilos de H1 a la TTGO.

Pines internos de la placa (no cablear): OLED SDA 21 / SCL 22; LoRa SCK 5, MISO 19, MOSI 27,
CS 18, RST 23, DIO0 26, DIO1 33, DIO2 32; microSD CS 13, MOSI 15, MISO 2, SCK 14 (bus HSPI
propio); LED 25; batería GPIO35.

> ⚠️ **Nunca encender una placa sin la antena 433 MHz atornillada**: el SX1278 puede dañarse al transmitir.

El **Nodo Receptor** no lleva sensores: solo antena, cable USB (o adaptador 5 V si usa WiFi) y,
opcionalmente, una microSD.

## 3. Instalar PlatformIO

Opción A (recomendada para aprendices): **VS Code** + extensión **PlatformIO IDE**; abrir la carpeta
`firmware/` y usar los botones de la barra inferior (elegir entorno `emisor` o `receptor`).

Opción B (terminal):

```bash
pipx install platformio          # o:  uv tool install platformio
pio --version
```

La primera compilación descarga el compilador del ESP32 (~300 MB).

**Controlador USB CH9102F**
- **Windows**: instalar el controlador *CH343SER* de WCH (wch-ic.com); aparece como `COMx`.
- **macOS**: versiones recientes lo reconocen; si no, instalar el controlador CH34x de WCH.
- **Linux**: no requiere controlador (aparece como `/dev/ttyACM0` o `/dev/ttyUSB0`). Dar permiso:
  `sudo usermod -aG dialout $USER` y cerrar sesión.
- Usar un cable **micro-USB de datos** (la T3 V1.6.1 trae micro-USB; algunos cables solo cargan).

## 4. Compilar, grabar y ver el monitor serial

```bash
cd firmware
pio run -e emisor -t upload          # Nodo Emisor (envío cada 300 s)
pio run -e emisor_test -t upload     # Nodo Emisor en MODO PRUEBA (cada 30 s)
pio run -e emisor_bateria -t upload       # Emisor con batería 2×18650 (deep sleep, cada 900 s, sin pH)
pio run -e emisor_bateria_test -t upload  # Emisor con batería en MODO PRUEBA (cada 30 s)
pio run -e receptor -t upload        # Nodo Receptor / Gateway
pio run -e receptor_bateria -t upload     # Receptor con respaldo 2×18650 (muestra el voltaje)
pio device monitor -b 115200         # monitor serial (Ctrl+C para salir)
pio test -e native                   # pruebas de la trama en el PC (requiere gcc)
```

Con dos placas conectadas, indicar el puerto: `pio run -e receptor -t upload --upload-port /dev/ttyACM1`.

### Salida serial (115200 baudios)
- **Emisor**: cada envío imprime la trama sola en su línea, p. ej.
  `CIOT|v1|NODO-01|142|58.4|54.2|NA|M|NA*FE52`.
- **Receptor**: cada trama válida, una línea con el sufijo de RSSI:
  `CIOT|v1|NODO-01|142|58.4|54.2|NA|M|NA*FE52 RSSI=-78`.
- En ambos, **todo lo demás empieza por `#`** (diagnóstico); así el `serial-bridge` del backend
  solo procesa las tramas.

## 5. Configuración del Emisor (`src/emisor/config.h`)

| Constante | Por defecto | Qué hace |
| :--- | :--- | :--- |
| `NODE_ID` | `"NODO-01"` | Debe ser igual al `node_id` de la pila en la web (A-Z, 0-9, `-`) |
| `TX_INTERVAL_S` / `TX_INTERVAL_TEST_S` | 300 (900 con batería) / 30 | Intervalo normal / modo prueba |
| `OLED_ROTATION` | 2 | 0 = normal, 2 = girada 180° (caja emisor: antena hacia abajo) |
| `LORA_TX_POWER_DBM` | 17 | Potencia (2..20 dBm) |
| `HUM_RAW_DRY` / `HUM_RAW_WET` | 4095 / 1500 | Calibración del higrómetro resistivo (ver §7) |
| `HUM_POWER_SETTLE_MS` | 100 | Espera tras encender el higrómetro por IO12 |
| `PH_ENABLED` | 1 (0 con batería) | 0 = sin sonda de pH (se envía `NA`) |
| `PH_DIVIDER_RATIO` | 1.6667 | Divisor R2 10 kΩ / R3 15 kΩ |
| `PH_SLOPE_PER_V`, `PH_OFFSET` | 1.2, 3.0 | Recta de fábrica `pH = 1.2 · V + 3` |
| `PH_CAL_ENABLED` | 0 | 1 = usar calibración de campo `PH_CAL_V1/PH_CAL_PH1`, `PH_CAL_V2/PH_CAL_PH2` (ver §7) |
| `POWER_BATTERY` | 0 | Lo fija el entorno: `emisor` = 0 (red), `emisor_bateria` = 1 (PWR=`B`, voltaje, deep sleep) |
| `BATTERY_CPU_MHZ` | 80 | Solo batería: frecuencia de CPU |
| `BATT_CUTOFF_V` / `BATT_CUTOFF_COUNT` | 3.35 / 2 | Solo batería: corte por batería agotada (ver §11) |
| `SD_LOG_ENABLED` | 1 | CSV en microSD si hay tarjeta (si no hay, sigue funcionando) |
| `SEQ_PERSIST_NVS` | 1 | Guarda el contador `SEQ` en flash (no reinicia tras un corte de luz) |

Reglas de envío: si el DS18B20 no da una lectura válida (desconectado = −127 °C, valor de
encendido 85 °C o fuera de −10..110 °C tras 3 intentos) **no se transmite** (la temperatura es
obligatoria para el backend) y la OLED muestra `T ERROR` / `SIN TX:T`. La humedad se recorta a
0..100 %. El pH se envía `NA` si está deshabilitado, si el voltaje del sensor es menor que 0.05 V
(sensor desconectado o sin 12 V: 0 V equivaldría a pH 3; el ADC no distingue por debajo de ~0.14 V, así que un crudo
menor que 10 se toma como 0 V y un pH real menor que ~3.3 también sale `NA`) o si el resultado sale de 2.5..9.5; entre
2.5–3.0 y 9.0–9.5 se recorta a 3.0 / 9.0 (rango del sensor).

### Qué muestra la OLED del Emisor
- Arranque (3 s): `CompostIOT · Emisor`, el `NODE_ID`, `LoRa 433 MHz SF9` y la cuenta regresiva
  `BOOT=modo prueba Ns`.
- Funcionamiento: `NODO-01 #142` + recuadro **TX** mientras transmite; `T 58.4 °C`, `H 54.2 %`,
  `pH 6.8` (un decimal; la trama lleva dos) o `pH --`, `Red 5V` (o `Bat 3.94V`); abajo el estado del último envío
  (`TX OK`, `TX FALLO`, `SIN TX:T`, `LoRa ERR`) y el tiempo al próximo (`prox 245s` o `PRUEBA 25s`).
- El LED verde (GPIO25) se enciende durante cada transmisión.

## 6. Modo prueba (envío cada 30 s)

Tres formas, de la más simple a la más rápida:
1. **Grabar el entorno `emisor_test`** (`pio run -e emisor_test -t upload`). Recomendado para la guía.
2. **Pulsar BOOT (IO0) durante la pantalla de arranque** (los 3 s con la cuenta regresiva), si la
   placa tiene ese botón accesible. **No** mantenerlo pulsado al conectar o al presionar RESET: el
   ESP32 entraría en modo de descarga de firmware y no arrancaría el programa.
3. Escribir **`t`** en el monitor serial (alterna modo prueba sin reiniciar).

En modo prueba la OLED muestra `PRUEBA Ns` y el serial imprime cada 2 s una línea
`# CAL hum_raw=... ph_v=... V` útil para calibrar. Otros comandos serial: `e` = enviar ahora,
`c` = una lectura de calibración, `?` = ayuda. El modo prueba se pierde al reiniciar (salvo en el
entorno `emisor_test`).

## 7. Calibración

Hacerla con el emisor en modo prueba y el monitor serial abierto (`pio device monitor -b 115200`).

### Humedad (higrómetro resistivo YL-69/FC-28 + YL-38)
AO es **alto en seco y bajo en mojado**, por eso `HUM_RAW_DRY` > `HUM_RAW_WET`.
1. Horquilla limpia y seca **al aire**: anotar `hum_raw` estable → `HUM_RAW_DRY` (típico ≈ 4095).
2. Meter **solo las puntas de la horquilla** en un vaso con agua (el módulo YL-38 queda dentro de
   la caja, nunca se moja): anotar `hum_raw` → `HUM_RAW_WET` (típico ≈ 1500).
3. Editar `config.h` y regrabar. Es un indicador relativo de humedad entre esos extremos; para mayor
   exactitud se puede usar como "100 %" una muestra de compost a capacidad de campo.
4. La horquilla es un **consumible**: en el compost se corroe aunque solo se alimente al medir.
   Revisarla cada mes y cambiarla si las pistas están oscuras o comidas.

### pH (sonda ComWinTop CWT-Soil-PH-V5)
**No necesita ajuste**: no tiene trimmers y el firmware usa la recta de fábrica `pH = 1.2 · V + 3`
(0–5 V = pH 3–9; precisión ±0.3, resolución 0.1).
- **Comprobación opcional a dos puntos** con soluciones buffer 4.01 y 6.86: sumergir la sonda en
  cada buffer, esperar a que `ph_v` (voltaje de salida del sensor, en el serial) se estabilice y
  anotarlo. Si el pH calculado difiere más de ±0.3, poner esos voltajes en `PH_CAL_V1`
  (buffer `PH_CAL_PH1` = 4.01) y `PH_CAL_V2` (`PH_CAL_PH2` = 6.86), `PH_CAL_ENABLED 1` y regrabar.
  Al arrancar, el serial muestra la recta en uso (`# pH: pH = ... * V + ... [fabrica]`).
- Insertar la sonda **completa** en el compost, sin piedras alrededor, con el sustrato húmedo
  (20–30 % o más). Necesita **~5 min** en el suelo para estabilizarse (respuesta ≤ 10 s en buffer).
- Según el fabricante, las lecturas por encima de **60 °C** (fase termófila) son menos confiables;
  el límite de operación es 80 °C.
- Vida útil aproximada de **1 año** en medios ácidos/alcalinos.

## 8. Receptor / Gateway

Sin configuración extra funciona en **modo USB-Serial**: en el PC ejecutar el puente del backend:

```bash
cd backend
go run ./cmd/serial-bridge -port /dev/ttyACM0 -url http://localhost:8080 -key <X-Device-Key>
```

**WiFi (opcional)**: copiar `src/receptor/secrets.example.h` como `src/receptor/secrets.h`
(está en `.gitignore`), completar `WIFI_SSID`, `WIFI_PASSWORD`, `SERVER_URL` (sin barra final) y
`DEVICE_KEY`, y regrabar el receptor. Cada trama válida se envía como
`POST <SERVER_URL>/api/v1/ingest/readings` con cabecera `X-Device-Key` y el JSON del contrato
(`node_id`, `temperature_c`, `humidity_pct`, `ph`, `power_source`, `battery_v`, `rssi`, `seq`)
y `age_s`, los segundos que la lectura lleva esperando: así conserva su hora real tras un corte de WiFi.
El envío corre en una tarea aparte (no frena la radio), con cola de 16 lecturas y hasta 5 reintentos
ante errores de red/5xx; los errores 4xx (clave inválida, nodo sin pila activa) no se reintentan.
El servidor descarta las repetidas (reintentos, o WiFi y `serial-bridge` a la vez).

OLED del receptor: `NODO-01 #142` + `OK` (o `CRC!` en recuadro si el último paquete fue inválido),
`T 58.4 °C`, `H 54.2%  pH 7.12`, `RSSI -78  SNR 9.5` y abajo el estado del servidor
(`Solo USB`, `WiFi --`, `WiFi OK`, `Srv OK`, `RETRY q3`, `Srv 404`) con la antigüedad (`hace 12s`).

## 9. Registro en microSD

Tarjeta FAT32 (≤ 32 GB). Si no hay tarjeta el firmware sigue funcionando y la reintenta en cada envío.
- Emisor: `/compostiot_emisor.csv` → `uptime_s,seq,temp_c,hum_pct,ph,pwr,batt_v,hum_raw,ph_v,tx_ok,trama`
  (el emisor no tiene reloj: usar `seq`/`uptime_s` para ordenar).
- Receptor: `/compostiot_receptor.csv` → `fecha_hora,uptime_s,node_id,seq,temp_c,hum_pct,ph,pwr,batt_v,rssi,snr,trama`
  (`fecha_hora` solo si hubo WiFi para sincronizar la hora por NTP).

## 10. Solución de problemas

| Síntoma | Causa probable / solución |
| :--- | :--- |
| Texto de la OLED de cabeza | Cambia `OLED_ROTATION` entre 0 y 2 en `config.h` (emisor: 2 por defecto, caja con antena hacia abajo; receptor: 0). |
| OLED negra | Mensaje `# OLED no detectada` en serial: revisar que sea la placa V2.1_1.6 (SDA 21/SCL 22, 0x3C). El firmware sigue funcionando sin pantalla. |
| `LoRa ERROR` / `LoRa no inicia` | Antena no conectada o placa distinta (revisar pines CS 18, RST 23, DIO0 26). Reinicia con la antena puesta. |
| El receptor no recibe | Ambas placas deben tener el mismo firmware de radio (433 MHz, SF9, BW125, sync 0x12). Probar con las placas a 2–3 m y ambas antenas puestas. |
| `T ERROR`, `-127 °C` en serial | DS18B20 desconectado o **falta la resistencia de 4.7 kΩ entre DATA (GPIO4) y 3V3**. Revisar colores: rojo VDD, negro GND, amarillo DATA. |
| Lectura fija de 85 °C | El sensor no completó la conversión: revisar alimentación 3V3 y pull-up. |
| Humedad siempre 0 % | Horquilla desconectada del YL-38 (AO queda en alto) o seca; revisar sus dos hilos y recalibrar `HUM_RAW_DRY/WET`. |
| Humedad siempre 100 % | Si `hum_raw` ≈ 0 el serial avisa `ADVERTENCIA humedad`: cable IO12 → VCC del YL-38 suelto (debe tener ~3.3 V solo durante la medición), AO → IO36 suelto o puntas en corto. |
| Humedad subiendo sin regar | Horquilla corroída o en cortocircuito: limpiarla o reemplazarla (consumible). |
| La placa no arranca o se reinicia en bucle con el higrómetro conectado | Algo tira IO12 a ALTO al encender (pin de arranque): quitar cualquier pull-up en IO12, revisar el cableado del YL-38 y probar sin la microSD (comparte IO12). |
| `pH --` con la sonda puesta | `ph_v` < 0.05 V: falta la alimentación de 12 V (cable marrón), el azul no está a GND o el divisor R2/R3 está mal. Si `ph_v` es normal pero el pH sale de 2.5..9.5, revisar la calibración `PH_CAL_*`. |
| Nada enciende con los 12 V | Adaptador al revés (D2 bloquea) o D2 mal puesto: debe haber 11.0–12.5 V en el riel 12V. |
| La TTGO no enciende o se calentó | Revisar que el buck entregue **5.2 V** y que D1 no esté al revés (en el riel 5V ~4.9 V) antes de reconectar. El interruptor lateral no influye con 12 V o USB. |
| `Srv 401` | `DEVICE_KEY` incorrecta en `secrets.h`. |
| `Srv 404` | El `NODE_ID` no está asignado a una pila **activa** en la web. |
| No aparece el puerto | Controlador CH9102 (Windows), cable de datos, permisos `dialout` (Linux). |
| No sube el firmware | Cerrar el monitor serial antes de grabar; si persiste, mantener BOOT, pulsar RESET y soltar BOOT. |
| Con batería no hay pantalla | Normal: la OLED solo se enciende 8 s al conectar la batería o pulsar RST; al despertar por temporizador no se enciende. |
| Con batería dejó de transmitir | Si el serial mostró `BATERIA AGOTADA`, el nodo se apagó para proteger las celdas: cargarlas y pulsar RST. |

## 11. Variantes con batería 2×18650

Montaje, piezas impresas y lista de compras: parte 7 de la guía completa
(`docs-typst/pdf/01_guia_completa.pdf`). Análisis energético: `specs/energia/`.

**Conexión:** dos portapilas individuales 1×18650 **en paralelo** → módulo de protección 1S
(DW01A + FS8205A) → fusible PTC 1.1 A → conector JST de batería de la TTGO (P2). La placa no
trae BMS (lo advierte LilyGO), por eso la protección externa es obligatoria. **Polaridad del JST** (no hay
estándar): en el esquemático P2 pin 1 = GND y pin 2 = batería +. Comprobarla con el cable enchufado a la TTGO y sin
celdas: el hilo negro debe pitar en continuidad con el pin GND, y el rojo no.

> ⚠️ **Nunca conectar la batería al JST mientras el reductor alimenta el pin 5V.** En la T3 V1.6.1
> el pin 5V es la red +5V, que el transistor Q1 (Si2307) une con la batería cuando no hay USB:
> los ~4.9 V del reductor cargarían la celda sin control. En la variante con batería el hilo 5V
> de H1 queda sin conectar. Para red + respaldo, alimentar 5 V por el micro-USB (VBUS): así Q1
> se abre y el cargador TP4054 carga la batería a 500 mA.

**Emisor (`emisor_bateria`):**
- Mide y transmite cada 900 s; entre envíos el ESP32 duerme (deep sleep) y la radio queda en sleep.
- CPU a 80 MHz; la conversión del DS18B20 (12 bit, hasta 750 ms) se espera en light-sleep, con
  los mismos 3 reintentos y validaciones.
- OLED: solo en el arranque en frío (conectar la batería o RST), 8 s; luego se apaga.
- microSD: se detecta al arrancar en frío; si no había tarjeta no se reintenta en cada envío.
- pH deshabilitado (`PH_ENABLED 0`, se envía `NA`): la sonda necesita 10–30 V.
- Corte: tras 2 lecturas seguidas por debajo de 3.35 V envía la última trama y duerme sin
  temporizador (solo despierta con RST o al reconectar la batería). El backend avisa antes con
  la alerta `LOW_BATTERY` (< 3.55 V aviso, < 3.40 V crítica).

**Receptor (`receptor_bateria`):** el receptor escucha la radio todo el tiempo, así que con batería
dura días (≈ 40 h con WiFi; ≈ 4 días sin WiFi, estimado por hoja de datos). Uso previsto: respaldo
ante cortes con el adaptador USB conectado (la placa conmuta sola a la batería) y pruebas de
alcance. Muestra `Bat x.xxV` alternando con el estado del servidor, imprime
`# bateria receptor x.xx V` cada 5 min y aplica el mismo corte de 3.35 V.
