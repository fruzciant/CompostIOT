# CompostIOT — Diseño mecánico (FreeCAD, revisión B)

Cajas paramétricas para dos placas **LILYGO T3 V1.6.1** (TTGO LoRa32 V2.1_1.6, SX1278 433 MHz, CH9102F) y los sensores del Nodo Emisor. Las cotas de la placa salen del modelo STEP oficial de LILYGO (`referencias/lilygo_t3_v1.6.1/`), no de medidas aproximadas, y cada exportación verifica por intersección booleana que ninguna pieza impresa choca con la placa, los módulos ni los prensaestopas.

La guía completa (materiales, impresión, plantillas 1:1, electrónica, ensamble, instalación y calibración) está en [`docs-typst/pdf/01_guia_completa.pdf`](../docs-typst/pdf/01_guia_completa.pdf).

## Qué cambió respecto a la revisión A

| Revisión A | Problema | Revisión B |
| :--- | :--- | :--- |
| 4 postes M2 en las esquinas de la placa | La T3 V1.6.1 tiene **solo 2 agujeros Ø2.0**, en el extremo opuesto al USB | 2 postes con tornillo + 2 apoyos en el extremo USB |
| Agujero SMA a 24 mm de altura, placa a 30 mm | El SMA es de ángulo recto, por la cara trasera, con su eje 7.5 mm detrás de la cara del OLED: la antena no llegaba al agujero | Agujero calculado desde el eje real del SMA; la tuerca de la antena entra en un agujero de 11 mm |
| Antena por la cara superior | Única perforación expuesta a la lluvia | Antena por la cara inferior; la cara superior es ciega y tiene alero |
| Pinhole de RST en la tapa | El RST y el interruptor ON/OFF son **laterales** | Receptor con acceso lateral a RST y ON/OFF |
| Receptor acostado | Antena horizontal frente a la vertical del emisor: hasta 20 dB de pérdida por polarización | Receptor de pie con soporte inclinado y ranuras de pared |
| Visera y lengüeta en caras opuestas de la tapa | La tapa no se podía imprimir sin soportes | Tapa plana con lengüeta solo por dentro: se imprime con la cara exterior en la cama |
| Rutas absolutas `/home/fruzciant/...` | Los scripts no corrían en otro equipo | Rutas relativas al repositorio |

## Nodo Emisor (`emisor/`)

Caja de 156 × 100 × 39.5 mm (sin alero ni orejas) para montaje vertical en estaca. Todas las perforaciones están en la cara inferior; de izquierda a derecha, mirando la tapa:

| Paso | Agujero | Uso |
| :--- | :--- | :--- |
| `pH` | Ø15.4 (PG9) | Sensor de pH ComWinTop CWT-Soil-PH-V5, cable de 4 hilos |
| `12V` | Ø15.4 (PG9) | Adaptador 12 V DC |
| `T` | Ø12.7 (PG7) | Sonda DS18B20 |
| `ANT` | Ø11 | Antena SMA 433 MHz (sale de la placa, apunta al suelo) |
| `H` | Ø12.7 (PG7) | Cable de 2 hilos a la horquilla del higrómetro resistivo |

Los agujeros horizontales tienen techo a 45° truncado a 0.6 mm sobre el radio, para imprimirse sin soporte sin salirse del sello del prensaestopas.

| Archivo | Material | Notas |
| :--- | :--- | :--- |
| `Emisor_Base.stl` | ASA / PETG | Postes de la TTGO, torretas de la placa de módulos, canal de empaque y alero |
| `Emisor_Tapa.stl` | ASA / PETG | Ventana OLED con rebaje para acrílico 30 × 19 × 2 mm; se imprime con el grabado en la cama |
| `Emisor_Empaque_TPU.stl` | TPU 95A | Comprime 0.6 mm (30 %) con la lengüeta de la tapa |
| `Emisor_Placa_Modulos.stl` | PETG | Placa perforada 7 × 3 cm, reductor 12→5 V y comparador LM393 |
| `Sonda_Humedad_Capuchon.stl` | ASA / PETG | Cubre los pines de la horquilla; se rellena con silicona |
| `Emisor_Tapon_PG9_TPU.stl` | TPU 95A | Tapón ciego si no se usa el sensor de pH |

Tornillería: 4 × M3×12 (tapa), 4 × M3×6 (placa de módulos), 1 × M3×6 (LM393), 4 × M2×6 (placa perforada), 2 × M2×6 (TTGO).

## Nodo Receptor (`receptor/`)

Caja de 80.8 × 41.6 × 22.5 mm que se usa de pie. Micro-USB y microSD por la ventana lateral derecha, antena por arriba, interruptor ON/OFF y RST por la cara inferior, ventilación y dos ranuras tipo cerradura (separadas 24 mm) en el fondo.

| Archivo | Material |
| :--- | :--- |
| `Receptor_Base.stl`, `Receptor_Tapa.stl` | PLA+ / PETG |
| `Receptor_Soporte.stl` | PLA+ / PETG, inclinación de 12° |

Tornillería: 3 × M3×10 (tapa) y 2 × M2×6 (TTGO).

## Variantes con batería 18650

Las dos variantes salen de los mismos scripts (`VARIANT = "bateria"`). La versión con red no
cambia: `NODE=emisor` y `NODE=receptor` producen exactamente las mismas piezas que antes.
Lista de compras, cableado y montaje: parte 7 de la guía completa.

### Emisor con batería interna (`emisor_bateria/`)

Caja de 156 × 100 × **57.5** mm: la base es 18 mm más profunda (`BAY_H` = alto del portapilas
+ 1 mm) y en el fondo lleva topes, divisor y puentes de amarre para **dos portapilas individuales
1×18650 en paralelo**, más un recuadro para el módulo de protección 1S. La placa de módulos
sube sobre cuatro columnas de 21 mm y no tiene marco para el reductor. Los pasos de pH y 12V se
cierran con dos tapones `Emisor_Tapon_PG9_TPU`.

| Archivo | Material | Notas |
| :--- | :--- | :--- |
| `EmisorBat_Base.stl` | ASA / PETG | Reemplaza a `Emisor_Base.stl` |
| `EmisorBat_Placa_Modulos.stl` | PETG | Reemplaza a `Emisor_Placa_Modulos.stl` (sin reductor) |

Tapa, empaque, capuchón y tapones son los de `emisor/`. Tornillería: la misma del emisor de red
(sin cambios).

### Receptor con batería (`receptor_bateria/`)

La caja del receptor no cambia. Se reemplaza el soporte por un compartimento para dos
portapilas 1×18650 + protección, cuya tapa lleva el mismo canal inclinado a 12°; el cable JST
sale por el agujero del extremo derecho y entra al receptor por su ventana lateral USB/SD.

| Archivo | Material | Notas |
| :--- | :--- | :--- |
| `Receptor_Bateria_Caja.stl` | PLA+ / PETG | Compartimento abierto arriba |
| `Receptor_Bateria_Tapa_Soporte.stl` | PLA+ / PETG | Reemplaza a `Receptor_Soporte.stl`; 4 × M3×10 |

Las medidas del portapilas (`HOLDER18650_L/W/H` en `scripts/sensors.py`, 78 × 21 × 20 mm) están
marcadas `[MEDIR]`: confírmalas con tu portapilas antes de imprimir y regenera.

## Regenerar las piezas

Los scripts están en `scripts/`. `check_build.py` construye sin GUI, verifica interferencias, exporta STL (ya orientados para imprimir), STEP y FCStd, y deja BREP en `build/` para los renders:

```bash
cd hardware-cad/scripts
NODE=emisor freecadcmd check_build.py      # o NODE=receptor
NODE=emisor_bateria freecadcmd check_build.py   # o NODE=receptor_bateria
```

Con FreeCAD instalado como flatpak: `flatpak run --command=freecadcmd org.freecad.FreeCAD -c "exec(open('check_build.py').read())"`
(con `NODE=...` en el entorno y `__file__` apuntando al script).

Con la GUI de FreeCAD abierta, `render_guia.run()` genera las ilustraciones de la guía en `docs-typst/assets/guia/` (`render_guia.run(which=("baterias",))` solo las de las variantes con batería) y `python3 trim_renders.py` recorta los márgenes. `python3 slice_stats.py <prusa-slicer> [E7 E8 R4 R5]` calcula gramos y tiempos de impresión (con códigos, solo esas piezas); copia `build/slice_stats.json` a `docs-typst/assets/guia/impresion.json`.

Las cotas de los módulos comerciales están en `scripts/sensors.py`. Las marcadas `[MEDIR]` varían entre fabricantes; confírmalas con un calibrador antes de imprimir la placa de módulos.
