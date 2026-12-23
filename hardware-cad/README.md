# CompostIOT — Diseño mecánico (FreeCAD, revisión C)

Cajas paramétricas para dos placas **LILYGO T3 V1.6.1** (TTGO LoRa32 V2.1_1.6, SX1278 433 MHz, CH9102F) y los sensores del Nodo Emisor. Las cotas de la placa salen del modelo STEP oficial de LILYGO (`referencias/lilygo_t3_v1.6.1/`), no de medidas aproximadas, y cada exportación verifica que las piezas no se crucen en su sitio **y que se puedan llevar hasta ahí** (trayectoria de montaje, destornillador, contratuercas, voladizos; ver «Verificaciones»).

La guía completa (materiales, impresión, plantillas 1:1, electrónica, ensamble, instalación y calibración) está en [`docs-typst/pdf/01_guia_completa.pdf`](../docs-typst/pdf/01_guia_completa.pdf).

## Qué cambió en la revisión C (montaje)

La revisión B solo se comprobaba en posición final. Estos defectos aparecieron al simular el montaje:

| Revisión B | Revisión C |
| :--- | :--- |
| Ranuras de pared del receptor invertidas: 7.1 mm afuera, 3.5 mm adentro; no atrapaban el tornillo | Entrada Ø7.2 y ranura de 3.6 mm que atraviesan el fondo; la cabeza queda detrás |
| La TTGO no entraba en el receptor: el SMA sobresale y su agujero era cerrado | Ranura en U abierta hacia la tapa; la tapa trae una lengüeta que la cierra |
| El receptor no cabía en el canal de R3 ni de R5: la cuña crecía al revés y ocupaba 1087 mm³ | Cuña bajo el frente del canal. Sin la ventana ciega de ON/OFF: para usarlo se levanta la caja |
| La tapa del emisor chocaba con las cartelas del alero | Cartelas por fuera de la tapa, 0.4 mm de holgura |
| Los Dupont de la TTGO chocaban con los postes y con el cable H | Postes con cara plana; paso H de x = 34 a x = 47, entre los Dupont de IO12 e IO39 |
| Contratuercas 12V y T no podían girar una junto a la otra | 12V en x = -32 y T en x = -11 (21 mm entre ejes) |
| Empaque macizo: del orden de 1300 N por tornillo (estimado); la tapa se arqueaba | Empaque de labio, canal de 3.2 mm y dos nervios en la tapa: unos 20 N por tornillo (estimado) |
| Tornillos de los módulos tocaban fondo antes de apretar | Pilotos de 5.4 mm; asiento de la cabeza M3 de 1.2 mm |
| Tapón E6 con la brida en el aire al imprimir; capuchón E5 con un puente de 11.6 mm con agujero | E6 con la brida en la cama; techo de E5 a 45° |
| Rótulo ANT cortado por el borde y los demás bajo las bridas | Rótulos reubicados |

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
| `Emisor_Empaque_TPU.stl` | TPU 95A | Base de 0.6 mm y labio inclinado de 0.5 mm de espesor: una sola línea de extrusión. La lengüeta de la tapa lo dobla 1 mm |
| `Emisor_Placa_Modulos.stl` | PETG | Placa perforada 7 × 3 cm, reductor 12→5 V y comparador LM393 |
| `Sonda_Humedad_Capuchon.stl` | ASA / PETG | Cubre los pines de la horquilla; se rellena con silicona |
| `Emisor_Tapon_PG9_TPU.stl` | TPU 95A | Tapón ciego si no se usa el sensor de pH |

**Montaje.** La placa de módulos entra con el canto superior hundido unos 16° y se endereza abajo. La TTGO entra después, con los Dupont ya puestos, inclinada unos 15° y con el conector de antena por delante. La tapa entra recta. La secuencia exacta está en `build/montaje.json`.

Los prensaestopas quedan a 21–23 mm entre ejes: cada uno gira libre, pero no cabe una llave fija entre vecinos. Sujeta la contratuerca con una pinza y gira el cuerpo desde afuera.

El anillo de 0.9 mm alrededor de la antena se cierra con un cuadro de cinta doble faz de espuma de 20 × 20 mm con un agujero de 8 mm, pasado por la antena y pegado a la cara inferior. No lleva pieza impresa porque el diámetro de la antena cambia con el fabricante.

Tornillería: 4 × M3×12 (tapa), 4 × M3×6 (placa de módulos), 1 × M3×6 (LM393, opcional: con las cotas supuestas del YL-38 la cabeza roza el potenciómetro; el módulo queda sujeto por el amarre), 4 × M2×6 (placa perforada), 2 × M2×6 (TTGO).

## Nodo Receptor (`receptor/`)

Caja de 80.8 × 41.6 × 22.5 mm que se usa de pie. Micro-USB y microSD por la ventana lateral derecha, antena por arriba, interruptor ON/OFF y RST por la cara inferior, ventilación y dos ranuras tipo cerradura en el fondo, separadas 24 mm, para tornillos de cabeza Ø ≤ 7 mm y vástago Ø ≤ 3.5 mm que sobresalgan unos 3 mm de la pared.

La TTGO entra recta desde el frente y la tapa R2 cierra por arriba la ranura de la antena.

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

Con FreeCAD instalado como flatpak (no ve `/tmp`):

```bash
flatpak run --env=NODE=emisor --filesystem=home --command=freecadcmd org.freecad.FreeCAD \
  -c "__file__='$PWD/check_build.py'; __name__='__main__'; exec(open(__file__).read())"
```

El código de salida puede ser 0 aunque falle: mira la línea `RESULTADO` o el campo `ok` de `build/<nodo>/report.json`. Cada emisor tarda de 8 a 17 minutos.

### Verificaciones

`scripts/verificaciones.py` contiene la secuencia de montaje y las pruebas; `report.json` guarda las medidas y `fallas`. Si agregas una pieza, agrégala también a `montaje()`.

| Campo | Qué comprueba |
| :--- | :--- |
| `interferences`, `pairs` | Cruces en posición final, con Dupont, cables y prensaestopas incluidos |
| `trayectorias` | Cada pieza recorre sus movimientos, muestreados cada 1 mm o 1°, sin tocar lo ya instalado |
| `referencias` | Módulos, cables y conectores entre sí |
| `tornillos`, `destornillador` | Rosca útil, espacio bajo la punta, material restante y acceso de la herramienta |
| `contratuercas` | Giro completo de cada tuerca y cada brida |
| `voladizos` | Puentes y caras colgantes en la orientación de impresión |
| `cerradura`, `soporte` | Ranuras de pared; el receptor entra en R3 / R5 |
| `empaque`, vuelco de `soporte` | **Estimados** con módulos y masas supuestos, no medidos |
| `avisos` | Lo que no bloquea, con su motivo en el código |

Para comprobar que una prueba detecta el defecto, se corre sobre una geometría anterior sin escribir piezas:

```bash
NODE=receptor CIOT_GEOM=/ruta/a/otra/hardware-cad/scripts CIOT_REPORT=$HOME/viejo.json freecadcmd check_build.py
```

Las ilustraciones de la guía ya no salen de aquí: `bash docs-typst/iso/generar.sh` las dibuja en isométrico desde los BREP de `build/<nodo>/` y `build/montaje.json`, y las comprueba (detalles en `docs-typst/README.md`). `python3 slice_stats.py <prusa-slicer> [E7 E8 R4 R5]` calcula gramos y tiempos de impresión (con códigos, solo esas piezas); copia `build/slice_stats.json` a `docs-typst/assets/guia/impresion.json`.

Las cotas de los módulos comerciales están en `scripts/sensors.py`. Las marcadas `[MEDIR]` varían entre fabricantes; confírmalas con un calibrador antes de imprimir la placa de módulos.
