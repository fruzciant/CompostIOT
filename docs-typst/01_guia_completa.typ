#import "guia.typ": *
#import "escala.typ": tornillo, barra-control, rosca, plantilla-acrilico, plantilla-perfboard, plantilla-ttgo, plantilla-modulo
#import "diagramas.typ": pinmap, esquema, esquema_bateria, instalacion, pruebas-sin-energia, pruebas-con-energia, placa-conexiones, c12v, c5v, c3v, cgnd, cdq, chum, cph, csw

#let A(name) = "assets/iso/" + name + ".svg"
#let medidas = json("assets/iso/medidas.json")
// Las figuras van a tamaño natural (1 unidad del SVG = 1 pt): así trazo y letra miden igual en todas
#let fig(name, caption) = figure(image(A(name)), caption: caption)
#let imp = json("assets/guia/impresion.json")
#let dims(code) = medidas.at(code).map(x => str(calc.round(x))).join(" × ") + " mm"
#let horas(s) = {
  let h = calc.floor(s / 3600)
  let m = calc.round(calc.rem(s, 3600) / 60)
  if h > 0 [#h h #m min] else [#m min]
}
#let gramos(codes) = calc.round(codes.map(c => imp.at(c).g).sum())
#let segundos(codes) = codes.map(c => imp.at(c).s).sum()
// Piezas de la versión con red (las variantes con batería se suman aparte, en su parte)
#let base-codes = ("E1", "E2", "E3", "E4", "E5", "E6", "R1", "R2", "R3")
#let sw(c) = box(width: 7pt, height: 7pt, fill: c, baseline: 0.5pt, radius: 1pt)

#show: guia.with(title: "CompostIOT — Guía completa")

// ===========================================================================
// PORTADA
// ===========================================================================
#page(margin: (x: 0.85in, top: 0.75in, bottom: 0.75in), background: none, header: none, footer: none)[
  #set text(top-edge: "ascender", bottom-edge: "descender")
  #set par(leading: 0.5em, spacing: 0.6em, justify: false)
  #line(length: 100%, stroke: 2.2pt + ink)
  #v(5pt)
  #grid(columns: (1fr, auto),
    text(font: mono, size: 7pt, tracking: 0.6pt, fill: ink-soft)[MONITOREO DE COMPOSTAJE · LORA 433 MHz · IMPRESIÓN 3D],
    text(font: mono, size: 7pt, tracking: 0.6pt, fill: ink-soft)[REVISIÓN C])
  #v(0.65cm)
  #text(font: sans, size: 46pt, weight: "black", tracking: -1pt)[CompostIOT]
  #v(4pt)
  #text(font: sans, size: 20pt, weight: "light")[Guía completa]
  #v(6pt)
  #text(font: sans, size: 10pt, fill: ink-soft)[Materiales · impresión 3D · electrónica · ensamble · instalación · calibración]
  #v(10pt)
  #block(width: 78%)[
    #set text(size: 10pt)
    #set par(leading: 0.58em, justify: false)
    Dos cajas para imprimir en 3D y armar con tornillos de ferretería: un Nodo Emisor que se clava junto a la pila de compost y mide temperatura, humedad y pH, y un Nodo Receptor que recibe las lecturas por radio a 433 MHz y las pasa al computador. Las dos usan la placa LILYGO T3 V1.6.1.
  ]
  #v(1fr)
  // Ilustración técnica isométrica a proporciones reales (1 unidad = 1 mm)
  #align(center, image(A("portada_iso")))
  #v(1fr)
  #line(length: 100%, stroke: 0.6pt + ink)
  #v(6pt)
  #grid(columns: (1fr, 1fr, 1fr, 1fr), column-gutter: 10pt,
    cifra("Nodos", [Emisor y receptor], sub: [2 × T3 V1.6.1, 433 MHz]),
    cifra("Tamaño", [156 × 100 × 40 mm], sub: [receptor 81 × 42 × 23 mm]),
    cifra("Impresión", [#gramos(base-codes) g, 9 piezas], sub: [4 placas, PETG · PLA+ · TPU]),
    cifra("Ensamble", [19 tornillos], sub: [M3 y M2, de ferretería]),
  )
]

// ===========================================================================
// SOBRE / CÓMO LEER / CONTENIDO
// ===========================================================================
#heading(level: 2, numbering: none, outlined: false)[Sobre este proyecto]

CompostIOT mide la temperatura, la humedad y el pH de una pila de compost cada cinco minutos y muestra en una plataforma web en qué fase va el proceso. Esta guía explica cómo construir el hardware desde cero: qué comprar, cómo imprimir cada pieza, cómo soldar la placa de conexiones, cómo armar las dos cajas, cómo instalarlas en campo y cómo calibrar los sensores.

El Nodo Emisor está pensado para la intemperie. Todas sus perforaciones están en la cara inferior y la superior es ciega, con un alero que la protege. La antena apunta al suelo y sale por un agujero que no recibe lluvia. El Nodo Receptor va en interiores, de pie para que su antena quede vertical como la del emisor.

Las piezas se diseñaron en FreeCAD sobre el modelo 3D oficial de la placa, y un script verifica que ninguna pieza impresa choque con la electrónica, ni en su sitio ni mientras se monta. Es una comprobación en el computador: esta revisión todavía no se ha impreso ni armado. Todos los archivos son abiertos bajo licencia MIT.

#v(10pt)
#grid(columns: (1fr, 1fr, 1fr, 1fr), column-gutter: 10pt,
  cifra("Impresora", [220 mm], sub: [cama de 220 × 220 mm; la base mide 192 × 103]),
  cifra("Filamento", [#gramos(("E1", "E2", "E4", "E5")) g PETG], sub: [+ #gramos(("R1", "R2", "R3")) g PLA+ y #gramos(("E3", "E6")) g TPU]),
  cifra("Impresión", [≈ #calc.round(segundos(base-codes) / 3600) h], sub: [en 4 placas]),
  cifra("Ensamble", [≈ 3 h], sub: [con la soldadura de la placa de conexiones]),
)

#pagebreak()
#heading(level: 2, numbering: none, outlined: false)[Cómo leer la guía]

Cada paso indica en la columna izquierda qué piezas y tornillos usa. Las ilustraciones salen de los mismos modelos 3D que se imprimen, y las líneas punteadas siguen el recorrido que la pieza hace al entrar:

#tabla(
  columns: (auto, 1fr),
  headers: ("Tono en la figura", "Significado"),
  rows: (
    (box(width: 24pt, height: 8pt, fill: rgb("#F6F7F6"), stroke: 0.7pt + rgb("#A5A9A7"), baseline: 1pt), [Piezas ya montadas o de referencia, en línea neutra con sombreado suave por orientación de cara.]),
    (box(width: 24pt, height: 8pt, fill: rgb("#E9F1EC"), stroke: 0.8pt + accent, baseline: 1pt), [Pieza, módulo, cable o tornillería que se instala en ese paso (único color de acento).]),
    (box(width: 24pt, height: 6pt, baseline: 1pt, align(horizon, line(length: 100%, stroke: (paint: accent, thickness: 0.9pt, dash: "dashed")))), [Recorrido de la pieza o del tornillo hasta su sitio.]),
  ),
)

Los códigos de las piezas impresas identifican cada archivo STL a lo largo del manual:

#tabla(
  columns: (auto, 1fr, auto),
  headers: ("Código", "Pieza", "Material"),
  rows: (
    ([#val[E1]], [Base del emisor, con alero y orejas], [PETG / ASA]),
    ([#val[E2 · R2]], [Tapas con ventana para el OLED], [PETG / PLA+]),
    ([#val[E3]], [Empaque perimetral], [TPU 95A]),
    ([#val[E4]], [Placa de módulos (versión con red)], [PETG / ASA]),
    ([#val[E5]], [Capuchón de la horquilla de humedad], [PETG / ASA]),
    ([#val[E6]], [Tapón ciego de paso PG9], [TPU 95A]),
    ([#val[R1]], [Base del receptor], [PLA+ / PETG]),
    ([#val[R3]], [Soporte de escritorio inclinado 12°], [PLA+ / PETG]),
    ([#val[E7 · E8]], [Variante con batería 18650: base profunda y placa sin reductor], [PETG / ASA]),
    ([#val[R4 · R5]], [Variante con batería 18650: compartimento y tapa-soporte del receptor], [PLA+ / PETG]),
  ),
)

Junto a algunos pasos hay notas al margen: #text(font: sans, weight: "bold", fill: accent)[CONTROL] es algo que debes comprobar antes de seguir, #text(font: sans, weight: "bold", fill: rgb("#B42318"))[CUIDADO] es un error que puede dañar una pieza y #text(font: sans, weight: "bold", fill: rgb("#6D28D9"))[POR QUÉ] explica una decisión del diseño.

#nota[Las páginas con dibujos a escala 1:1 (tornillería y plantillas) solo sirven si se imprimen al 100 %, sin «ajustar a la página». Cada una trae una barra de control de 50 mm para comprobarlo con una regla.]

#pagebreak()
#heading(level: 2, numbering: none, outlined: false)[Contenido]
#{
  show outline.entry.where(level: 1): it => {
    v(8pt)
    text(font: sans, size: 8.6pt, weight: "bold")[#it]
  }
  show outline.entry.where(level: 2): it => text(font: sans, size: 7.6pt)[#it]
  set par(leading: 0.55em, spacing: 0.45em)
  set text(top-edge: "ascender", bottom-edge: "descender")
  columns(2, gutter: 18pt, outline(title: none, depth: 2, indent: 1.1em))
}

// ===========================================================================
= Materiales

== Lista de compras

Esto es lo que hay que tener a mano antes de imprimir. Los tornillos son de ferretería y ninguno se imprime; las tiendas de electrónica venden los módulos y los sensores.

#tabla(
  columns: (1fr, auto, auto),
  headers: ("Componente", "Cant.", "Nodo"),
  rows: (
    (text(font: mono, size: 6pt, fill: ink-soft)[ELECTRÓNICA], [], []),
    ([LILYGO T3 V1.6.1 (TTGO LoRa32 V2.1_1.6) 433 MHz, CH9102F, con antena y tira de pines], [2], [Ambos]),
    ([Placa perforada 3 × 7 cm (o media de 5 × 7 cortada a 30 mm)], [1], [Emisor]),
    ([Módulo reductor LM2596 (43 × 21 mm) o MP1584 (22 × 17 mm)], [1], [Emisor]),
    ([Diodo Schottky 1N5819], [2], [Emisor]),
    ([Resistencias de 1/4 W: 4.7 kΩ, 10 kΩ y 15 kΩ], [1 c/u], [Emisor]),
    ([Borneras KF301 paso 5 mm: una de 4 polos, una de 2 y una de 3], [3], [Emisor]),
    ([Cables Dupont hembra-hembra de 10–20 cm y tira de pines macho de 2.54 mm], [12], [Emisor]),
    ([Cable micro-USB de datos], [1], [Ambos]),
    (text(font: mono, size: 6pt, fill: ink-soft)[SENSORES], [], []),
    ([Sonda de temperatura DS18B20 sumergible, tubo inoxidable Ø6 mm. Confirma el modelo antes de armar: el firmware solo lee DS18B20], [1], [Emisor]),
    ([Higrómetro resistivo: horquilla YL-69/FC-28 + comparador YL-38 (LM393)], [1], [Emisor]),
    ([Sensor de pH de suelo ComWinTop CWT-Soil-PH-V5 (pH 3–9, salida 0–5 V)], [1], [Emisor]),
    ([Cable de 2 hilos 22 AWG para la horquilla], [1–3 m], [Emisor]),
    (text(font: mono, size: 6pt, fill: ink-soft)[ALIMENTACIÓN Y CAJA], [], []),
    ([Adaptador 12 V DC 1 A con protección de cortocircuito y cable de 2 hilos], [1], [Emisor]),
    ([Prensaestopas de nylon IP68: PG9 (cable 4–8 mm)], [2], [Emisor]),
    ([Prensaestopas de nylon IP68: PG7 (cable 3–6.5 mm)], [2], [Emisor]),
    ([Lámina de acrílico o policarbonato transparente de 2 mm, 30 × 19 mm], [1], [Emisor]),
    ([Abrazaderas metálicas o amarres de 4.5 mm para la estaca], [2–4], [Emisor]),
    (text(font: mono, size: 6pt, fill: ink-soft)[CONSUMIBLES], [], []),
    ([Silicona neutra (no acética: corroe el cobre)], [1 tubo], [Emisor]),
    ([Hilo de cobre desnudo (estañado, 0.5–0.6 mm) para las pistas y cable 22 AWG de colores], [1 m], [Emisor]),
    ([Cinta doble faz de espuma, termoencogible de 3 y 6 mm, estaño], [—], [Emisor]),
    ([Gel de sílice en sobres], [2], [Emisor]),
    ([Amarres plásticos de 2.5 mm], [3], [Emisor]),
  ),
)

Herramientas: cautín, multímetro, calibrador, pinza de corte, pinza de punta, pelacables, destornilladores de precisión y Phillips n.º 1, llaves fijas de 15 y 19 mm (para las tapas de los prensaestopas). Para revisar el sensor de pH, opcional: soluciones tampón de pH 4.01 y 6.86.

== Los archivos del proyecto

#tabla(
  columns: (auto, 1fr),
  headers: ("Carpeta o archivo", "Contenido"),
  rows: (
    ([`hardware-cad/emisor/`], [Las 6 piezas del emisor en STL, ya orientadas para imprimir, más STEP y FCStd.]),
    ([`hardware-cad/receptor/`], [Las 3 piezas del receptor en STL, STEP y FCStd.]),
    ([`hardware-cad/emisor_bateria/`], [Base y placa de módulos del emisor con batería 2 × 18650 (parte 7). Tapa, empaque y tapones se toman de `emisor/`.]),
    ([`hardware-cad/receptor_bateria/`], [Compartimento de baterías y tapa-soporte del receptor con respaldo (parte 7).]),
    ([`hardware-cad/scripts/`], [Scripts paramétricos de FreeCAD: geometría, cotas de los sensores (`sensors.py`), verificación de choques y de montaje, y la geometría (BREP) de la que salen los dibujos.]),
    ([`hardware-cad/referencias/`], [Modelo STEP oficial de LILYGO para la T3 V1.6.1.]),
    ([`firmware/`], [Proyecto PlatformIO para el emisor y el receptor.]),
    ([`docs-typst/`], [Esta guía y las demás, en Typst, sus fuentes y el generador de ilustraciones técnicas isométricas (`iso/`).]),
    ([`specs/`], [Protocolo de radio y contrato de la API.]),
  ),
)

#pagebreak()
== Piezas impresas

Son 9 piezas. Las medidas son las de cada pieza en la orientación de impresión (largo × ancho × alto sobre la cama).

#grid(columns: (1fr, 1fr, 1fr), column-gutter: 12pt, row-gutter: 12pt,
  pieza(A("pieza_E1"), [Base del emisor], 1, code: "E1", dims: dims("E1"), use: [Alero, orejas y postes]),
  pieza(A("pieza_E2"), [Tapa del emisor], 1, code: "E2", dims: dims("E2"), use: [Ventana del OLED]),
  pieza(A("pieza_E3"), [Empaque], 1, code: "E3", dims: dims("E3"), use: [TPU 95A]),
  pieza(A("pieza_E4"), [Placa de módulos], 1, code: "E4", dims: dims("E4"), use: [Dentro del emisor]),
  pieza(A("pieza_E5"), [Capuchón], 1, code: "E5", dims: dims("E5"), use: [Cabeza de la horquilla]),
  pieza(A("pieza_E6"), [Tapón ciego], 1, code: "E6", dims: dims("E6"), use: [Solo si no hay pH]),
  pieza(A("pieza_R1"), [Base del receptor], 1, code: "R1", dims: dims("R1"), use: [USB y microSD a la derecha]),
  pieza(A("pieza_R2"), [Tapa del receptor], 1, code: "R2", dims: dims("R2"), use: [3 tornillos]),
  pieza(A("pieza_R3"), [Soporte], 1, code: "R3", dims: dims("R3"), use: [Inclinación de 12°]),
)

#pagebreak()
== Componentes

#grid(columns: (1fr, 1fr, 1fr), column-gutter: 12pt, row-gutter: 12pt,
  pieza(A("comp_ttgo"), [TTGO LoRa32 V2.1_1.6], 2, dims: [64.5 × 27.1 mm], use: [Una por caja]),
  pieza(A("comp_antena"), [Antena 433 MHz], 2, dims: [SMA · ≈ 50 mm], use: [Viene con la placa]),
  pieza(A("comp_perfboard"), [Placa de conexiones], 1, dims: [70 × 30 mm], use: [Se suelda en la parte 4]),
  pieza(A("comp_reductor"), [Reductor 12 → 5 V], 1, dims: [LM2596 · 43 × 21 mm], use: [Ajustado a 5.2 V]),
  pieza(A("comp_lm393"), [Comparador YL-38], 1, dims: [LM393 · 32 × 14 mm], use: [Del higrómetro]),
  pieza(A("comp_horquilla"), [Horquilla YL-69], 1, dims: [60 × 20 mm], use: [Va en la pila]),
  pieza(A("comp_ds18b20"), [Sonda DS18B20], 1, dims: [Ø6 × 50 mm], use: [Va en el núcleo]),
  pieza(A("comp_pg9"), [Prensaestopas PG9], 2, dims: [rosca 15.2 mm], use: [pH y 12 V]),
  pieza(A("comp_pg7"), [Prensaestopas PG7], 2, dims: [rosca 12.5 mm], use: [Temperatura y humedad]),
)

El sensor de pH CWT-Soil-PH-V5 es una sonda sellada de 45 × 15 × 123 mm con dos puntas metálicas y 2 m de cable; dentro de la caja solo entra su cable.

#pagebreak()
== Tornillería a escala 1:1

Todo es métrico. Los dibujos están a escala 1:1: si imprimes esta página al 100 % (sin «ajustar a la página»), puedes apoyar el tornillo sobre el dibujo para comprobar el largo. La barra de control debe medir exactamente 50 mm.

#v(8pt)
#let fila-tornillo(dib, titulo, sub) = grid(
  columns: (3.2cm, 1fr), column-gutter: 10pt, align: (left + horizon, left + horizon),
  dib,
  {
    set par(leading: 0.45em, spacing: 0.3em, justify: false)
    set text(top-edge: "ascender", bottom-edge: "descender")
    text(font: sans, size: 8.6pt, weight: "bold")[#titulo]
    linebreak()
    text(size: 8pt, fill: ink-soft)[#sub]
  },
)
#fila-tornillo(tornillo(3, 12), [M3 × 12 cabeza redonda Phillips · ×4], [Tapa del emisor. ISO 7045, acero inoxidable.])
#v(10pt)
#fila-tornillo(tornillo(3, 10), [M3 × 10 cabeza redonda Phillips · ×3], [Tapa del receptor.])
#v(10pt)
#fila-tornillo(tornillo(3, 6), [M3 × 6 cabeza redonda Phillips · ×5], [Placa de módulos al fondo (4) y comparador LM393 (1, opcional).])
#v(10pt)
#fila-tornillo(tornillo(2, 6, dk: 3.8, kh: 1.6), [M2 × 6 cabeza redonda · ×8], [Placa perforada (4) y TTGO (2 por caja). Tiendas de electrónica o de repuestos de celular.])
#v(14pt)
#grid(columns: (auto, auto, 1fr), column-gutter: 16pt, align: horizon,
  rosca(12.5, "PG7 · Ø12.5"), rosca(15.2, "PG9 · Ø15.2"),
  text(size: 8pt, fill: ink-soft)[Pon la rosca del prensaestopas sobre el círculo para distinguir el PG7 del PG9. El agujero de la caja es 0.2 mm mayor.])
#v(14pt)
#barra-control()

#porque[Las piezas traen agujeros lisos de 2.6 mm para M3 y de 1.6 mm para M2. El tornillo metálico hace su propia rosca en el plástico al entrar, así que no hacen falta tuercas ni insertos. Aprieta hasta que la cabeza asiente y para: pasarse barre la rosca.]

// ===========================================================================
= Imprimir las piezas

== Qué filamento usar

El emisor pasa el día al sol, recibe lluvia y su capuchón queda sobre una pila que en fase termófila llega a 60–70 °C. El PLA se ablanda por encima de 55 °C; para el emisor no sirve.

#tabla(
  columns: (auto, auto, 1fr),
  headers: ("Material", "¿Sirve?", "Comentario"),
  rows: (
    ([*ASA*], [Recomendado], [Resiste rayos UV y calor. Necesita cama caliente y, de preferencia, impresora cerrada.]),
    ([*PETG*], [Sí], [Buena opción si no tienes ASA. Al sol pierde color con los años.]),
    ([*PLA+*], [Solo receptor], [Fácil de imprimir; el receptor va en interiores.]),
    ([*TPU 95A*], [Empaque y tapón], [Flexible. Imprime lento, sin retracciones largas.]),
  ),
)

== Ajustes generales

#tabla(
  columns: (auto, auto, 1fr),
  headers: ("Ajuste", "Valor", "Por qué"),
  rows: (
    ([Boquilla], [0.4 mm], [La estándar.]),
    ([Altura de capa], [0.20 mm], [0.16 mm en las tapas si quieres el grabado más nítido.]),
    ([Capas superiores / inferiores], [5 / 4], [Caras estancas en la base y la tapa.]),
    ([Soportes], [Ninguno], [Todas las piezas están diseñadas para imprimirse sin soporte.]),
    ([Primera capa], [compensación de pata de elefante 0.15 mm], [El grabado de las tapas queda en la primera capa.]),
  ),
)

== Ajustes de cada pieza

Los gramos y tiempos son los que calcula PrusaSlicer 2.8 con un perfil genérico de 0.4 mm; tu impresora puede tardar distinto.

#tabla(
  columns: (auto, auto, auto, auto, auto, auto),
  headers: ("Pieza", "Material", "Perímetros", "Relleno", "Gramos", "Tiempo"),
  rows: ("E1", "E2", "E3", "E4", "E5", "E6", "R1", "R2", "R3").map(c => {
    let v = imp.at(c)
    ([#c], [#v.material], [#v.perimetros], [#v.relleno %], [#calc.round(v.g, digits: 1) g], horas(v.s))
  }),
)

== Orientación

Los STL vienen ya orientados: la base apoya sobre su fondo, las tapas sobre su cara exterior (el grabado queda contra la cama) y el capuchón con la boquilla hacia arriba. Los agujeros horizontales de la base tienen el techo en punta para no necesitar soporte.

#fig("orientacion")[Piezas del emisor en su orientación de impresión.]

== Las placas

Las 9 piezas caben en 4 placas de 220 × 220 mm, agrupadas por material. Cada cuadro es de 10 mm.

#let placa(n, codes, titulo) = {
  set par(leading: 0.45em, spacing: 0.3em, justify: false)
  set text(top-edge: "ascender", bottom-edge: "descender")
  block(breakable: false)[
    #image(A("placa_" + str(n)))
    #v(4pt)
    #text(font: mono, size: 6pt, fill: ink-soft)[PLACA #n]\
    #text(font: sans, size: 8pt, weight: "bold")[#titulo]\
    #text(font: mono, size: 6pt, fill: ink-soft)[#codes.join(" · ") · #gramos(codes) g · #horas(segundos(codes))]
  ]
}
#grid(columns: (1fr, 1fr), column-gutter: 16pt, row-gutter: 18pt,
  placa(1, ("E1",), [Base del emisor · PETG o ASA]),
  placa(2, ("E2", "E4", "E5"), [Tapa, placa de módulos y capuchón · PETG o ASA]),
  placa(3, ("R1", "R2", "R3"), [Receptor completo · PLA+ o PETG]),
  placa(4, ("E3", "E6"), [Empaque y tapón · TPU 95A]),
)

#nota[La placa 1 es la más larga: unas #horas(imp.E1.s). Déjala de noche. Si una pieza falla, no hace falta repetir toda la placa: los STL sueltos están en `hardware-cad/`.]

== En qué orden imprimir

Imprime por etapas: así un error de medida te cuesta una pieza y no un kilo de filamento.

+ *Receptor (R1, R2, R3).* Son las piezas más baratas y rápidas. Prueba en ellas la TTGO, los tornillos y el ajuste de tu impresora.
+ *E1, E2 y E3.* Con las tres, prueba el empaque y el cierre de la tapa antes de seguir.
+ *Mide con calibrador* la placa perforada, el reductor, el comparador y la horquilla. Compara con las plantillas de la parte 3.
+ *E4, E5 y E6.* Imprímelas cuando las medidas coincidan. Si no coinciden, cambia las cotas en `sensors.py` y regenera (parte 12).
+ *E7, E8, R4 y R5*, solo para la variante con batería, y después de medir tus portapilas.

== Después de imprimir

#paso([Limpiar y revisar], items: ("todas las piezas",))[
  Quita los restos de la primera capa y revisa que los agujeros de los tornillos no se hayan cerrado. Pasa una broca de 2.5 mm a mano por los pilotos de M3 si un tornillo no entra, y una de 1.5 mm por los de M2.
]
#paso([Probar el empaque], items: ("E1 · E3",))[
  El empaque tiene una base ancha y un labio delgado; el labio mira hacia la tapa. Se imprime como una sola línea: recórrelo con el dedo y comprueba que no esté cortado en ningún punto. Mételo en el canal de E1, con la base ancha hacia el fondo. Sin el empaque, la tapa E2 asienta plana; con él, los cuatro tornillos la llevan hasta el borde sin forzar.
]

// ===========================================================================
= Plantillas a escala 1:1

Estas plantillas sirven para cortar, perforar y comprobar piezas compradas. Imprime esta parte al 100 % y confirma con la barra de control antes de usarlas.

#barra-control()

== Ventana de acrílico

Pega la plantilla sobre la lámina de acrílico de 2 mm con cinta, raya el contorno con un bisturí varias veces y quiebra la lámina sobre el borde de una mesa. Lija los cantos.

#align(center, plantilla-acrilico())

== Placa de conexiones

Los separadores de la placa de módulos esperan estos cuatro agujeros. Si los de tu placa perforada no coinciden, pon la plantilla encima y perfora con broca de 2 mm en las cruces.

#align(center, plantilla-perfboard(((-33, -13), (33, -13), (-33, 13), (33, 13))))

== TTGO LoRa32 V2.1_1.6

Vista por detrás, del lado del módulo LoRa. Si tu placa no coincide con el dibujo (sobre todo los dos agujeros de Ø2 y la posición del conector de antena), no es la T3 V1.6.1 y la caja no le sirve.

#align(center, plantilla-ttgo())

== Módulos de la placa E4

Contornos de los módulos que espera la placa de módulos. Si tu reductor o tu comparador son más grandes, no caben en sus marcos.

#grid(columns: (1fr, 1fr), column-gutter: 12pt,
  align(center, plantilla-modulo(43.5, 21.2, label: "Reductor LM2596")),
  align(center, plantilla-modulo(32, 14, hole: (4.5, 7, 3), label: "Comparador YL-38")),
)

// ===========================================================================
= Electrónica

El emisor se alimenta con un adaptador de 12 V porque el sensor de pH necesita más de 10 V. Un reductor baja esos 12 V a 5 V para la TTGO, y la TTGO entrega 3.3 V a los sensores de temperatura y humedad.

== El reductor

#paso([Ajustar a 5.2 V], items: ("1 × reductor", "adaptador 12 V", "multímetro"))[
  Conecta el adaptador de 12 V a IN+ e IN− del reductor. Mide entre OUT+ y OUT− y gira el tornillo del potenciómetro azul hasta leer 5.2 V. En los LM2596 hacen falta muchas vueltas antes de que el voltaje empiece a bajar.
]
#cuidado[Hazlo antes de conectar nada. Un reductor de fábrica puede entregar 12 V en la salida y quemar la TTGO. No lo subas de 5.25 V.]
#porque[Los 0.2 V de más se pierden en el diodo D1. D1 impide que los 5 V del USB regresen por el reductor cuando el adaptador está desconectado. Puedes tener conectados a la vez el USB y los 12 V: la TTGO trae su propio diodo y no le empuja corriente al computador.]

== Placa de conexiones

#paso([Soldar la placa], items: ("1 × placa 7 × 3 cm", "R1 4.7 kΩ · R2 10 kΩ · R3 15 kΩ", "D1 y D2 1N5819", "J1 4 polos · J2 2 · J3 3", "H1 7 pines · H2 3 pines", "hilo desnudo · 4 cables de 10 cm"))[
  Cada componente va en los agujeros que marca la cuadrícula: la letra es la fila y el número, la columna. Suelda de lo más bajo a lo más alto, así la placa se sostiene sola al voltearla. Si la tuya no tiene 24 × 10 agujeros, conserva las conexiones y acomoda las distancias.
]

#figure(placa-conexiones(), caption: [Cara de los componentes. Las borneras quedan hacia los prensaestopas, con la boca de los cables hacia abajo.])

+ *Puente* de hilo aislado entre B13 y G13.
+ *Resistencias*, sin polaridad: R1 (4.7 kΩ) en G16–G20, R2 (10 kΩ) en D6–D10 y R3 (15 kΩ) en C14–G14.
+ *Diodos*, con la banda hacia A12 en D1 y hacia C11 en D2.
+ *Pines* H1 en A24–G24 y H2 en C19–C21, con el lado largo hacia arriba.
+ *Borneras* J1, J2 y J3 en la fila I.
+ *Pistas*: voltea la placa y une los puntos con hilo desnudo como en la figura siguiente. Dos pistas de distinto color nunca se tocan.
+ *Reductor*: suelda cuatro cables de unos 10 cm en A2, A4, A6 y A8, y su otro extremo en IN+, IN−, OUT− y OUT+ del reductor ya ajustado.

#figure(placa-conexiones(cara: "soldadura"), caption: [Cara de soldadura: la misma placa volteada de izquierda a derecha. Los colores son los de los cables sugeridos.])

#figure(esquema(), caption: [Esquema eléctrico de la misma placa, en cuatro bloques. Los puntos 12V van unidos entre sí, y los GND también.])

Qué hace cada componente:

- D2 no deja pasar corriente si conectas el adaptador al revés; D1 separa el reductor de los 5 V del USB.
- R2 y R3 bajan la señal del pH de 0–5 V a 0–3 V, que es lo que admite la entrada IO39.
- R1 mantiene en alto la línea DQ. Sin ella el DS18B20 lee −127 °C.
- H2 alimenta el comparador desde IO12 solo 0.1 s antes de cada medida: con corriente permanente, la horquilla se corroe en pocas semanas.

#control[Haz las pruebas de la tabla con todo desenchufado, antes de conectar el adaptador, los sensores y la TTGO.]
#tabla(columns: (1fr, auto, 1fr), headers: ("Dónde", "Multímetro en", "Debe dar"), rows: pruebas-sin-energia)

== Primera energización

#paso([Probar sin la TTGO], items: ("placa de conexiones", "adaptador 12 V", "multímetro"))[
  Primero graba la TTGO sola, por USB y con la antena puesta (parte 8). Luego, sin ella, sigue la tabla en orden: punta negra en GND y multímetro en voltios DC. Quita los 12 V antes de mover cualquier cable. Si un valor no coincide, no sigas.
]
#tabla(columns: (1fr, 1fr, auto), headers: ("Estado", "Punta roja en", "Debe dar"), rows: pruebas-con-energia)
#cuidado[Ningún hilo que vaya a IO4, IO12, IO36, IO39 o 3V3 puede marcar más de 3.3 V. La TTGO se quema con 5 V o 12 V en esos pines.]

== Cableado de la TTGO

#paso([Soldar pines y cablear], items: ("1 × TTGO", "7 × Dupont H-H"))[
  Suelda las dos tiras de pines que trae la placa con los pines saliendo por la cara trasera (la del módulo LoRa), no por la del OLED. Dentro de la caja la TTGO queda de cabeza, con el conector de antena abajo, y los pines miran al fondo. Conecta los cables según la tabla; lo que manda es la etiqueta impresa junto a cada agujero.
]

#grid(columns: (auto, 1fr), column-gutter: 18pt, align: top,
  pinmap(),
  tabla(columns: (auto, auto, 1fr), headers: ("Pin TTGO", "Cable", "H1"), rows: (
    ([5V], [#sw(c5v) rojo], [5V]),
    ([3.3V], [#sw(c3v) naranja], [3V3]),
    ([GND], [#sw(cgnd) negro], [GND]),
    ([4], [#sw(cdq) amarillo], [IO4 · temperatura]),
    ([12], [#sw(csw) morado], [IO12 · enciende higrómetro]),
    ([S_VP (36)], [#sw(chum) azul], [IO36 · humedad]),
    ([S_VN (39)], [#sw(cph) verde], [IO39 · pH]),
  )),
)
#nota[El cable JST de batería que trae la placa no se usa con el adaptador de 12 V. Guárdalo para la variante con batería 18650 (parte 7). Nunca conectes una batería al JST en esta versión: los 5 V del reductor llegarían directo a la celda. Tapa el conector JST de la TTGO con cinta y deja el interruptor lateral en OFF.]

== Sondas

#block(breakable: false)[
  #paso([Capuchón de la horquilla], items: ("1 × horquilla YL-69", "1 × E5", "cable de 2 hilos", "silicona neutra"))[
    La horquilla va en la pila y el comparador LM393 se queda dentro de la caja, seco; solo viaja un cable de dos hilos. Pasa el cable por la boquilla del capuchón *antes* de soldar. Suelda cada hilo a uno de los dos pines de la horquilla (no tienen polaridad) y cubre con termoencogible. Baja el capuchón hasta tapar la cabeza y, con la horquilla boca abajo, rellénalo de silicona hasta que asome por los dos agujeros laterales, que dejan salir el aire. Deja curar 24 h.
  ]
  #fig("paso_capuchon")[El capuchón E5 baja por el cable hasta cubrir los pines de la horquilla.]
]

#paso([Temperatura y pH], items: ("1 × DS18B20", "1 × CWT-Soil-PH-V5"))[
  *Confirma que tu sonda de temperatura es una DS18B20*: la guía lo supone y el firmware no lee otro modelo. Ella y el sensor de pH se usan tal como vienen. El sensor de pH viene sellado (IP68) con su cable de 2 m; protege sus dos puntas hasta la instalación.
]
#cuidado[Si el cable de la DS18B20 es de PVC, no la dejes en el punto más caliente de la pila: el PVC se ablanda cerca de 70 °C. La versión con cable de silicona no tiene ese límite.]

// ===========================================================================
= Armar el Nodo Emisor

#fig("despiece_emisor")[Despiece isométrico del emisor. De abajo hacia arriba: base E1 con prensaestopas y antena, placa de módulos E4, TTGO, empaque E3, ventana de acrílico y tapa E2.]

Con la caja en la mano y la tapa hacia ti, la cara inferior tiene grabados, de izquierda a derecha: #val[pH], #val[12V], #val[T], #val[ANT] y #val[H].

== La tapa

#block(breakable: false)[
  #paso([Pegar la ventana], items: ("1 × E2", "1 × acrílico 30 × 19 × 2", "silicona neutra"))[
    Pon la tapa boca abajo. Limpia el rebaje rectangular alrededor de la ventana y el acrílico con alcohol. Pasa un cordón fino de silicona por el borde del rebaje, asienta la lámina y presiona 30 s. Deja curar 30 min.
  ]
  #fig("paso_e1_ventana")[Tapa vista por dentro: la lámina entra en el rebaje de 31 × 20 mm.]
]

== La base

#block(breakable: false)[
  #paso([Prensaestopas], items: ("1 × E1", "2 × PG9", "2 × PG7"))[
    Desenrosca la contratuerca de cada prensaestopas y deja puesto su anillo exterior. Mete los PG9 por #val[pH] y #val[12V], y los PG7 por #val[T] y #val[H], siempre desde afuera. No cabe una llave entre vecinos: sujeta la contratuerca por dentro con una pinza y gira el cuerpo desde afuera. Las tapas abovedadas se aprietan después, con los cables puestos.
  ]
  #fig("paso_e2_prensaestopas")[Los cuatro prensaestopas entran por la cara inferior. El agujero #val[ANT] queda libre.]
]
#nota[Si no vas a usar el sensor de pH, pon el tapón E6 en el agujero #val[pH] en lugar del prensaestopas.]

#block(breakable: false)[
  #paso([Armar la placa de módulos], items: ("1 × E4", "1 × placa de conexiones", "1 × reductor · 1 × LM393", "4 × M2×6 · 3 × Dupont", "2 × amarre 2.5 mm"))[
    Atornilla la placa de conexiones con 4 M2 × 6 en los separadores redondos. Pega el reductor con cinta doble faz dentro de su marco y asegúralo con un amarre que pasa por la ranura de abajo y la muesca del canto superior. Pon el comparador sobre sus dos apoyos, con sus 4 pines hacia la derecha, y sujétalo con el otro amarre. El tornillo M3 × 6 del comparador es opcional: ponlo solo si la cabeza cabe junto al potenciómetro. Con tres Dupont, une VCC, GND y AO del comparador a los pines del mismo nombre en H2; DO queda libre.
  ]
  #fig("paso_e3_placa")[Placa de módulos E4 con la placa de conexiones, el reductor y el comparador.]
]

#block(breakable: false)[
  #paso([Placa de módulos en la base], items: ("E4 armada", "4 × M3×6"))[
    La placa no entra recta. Con el reductor arriba a la izquierda, inclínala unos 16° y hunde primero el canto superior bajo el borde de la caja; luego baja el otro lado hasta que apoye en las cuatro torretas.
  ]
  #fig("paso_e4_placa_base")[La placa entra inclinada, con el canto superior por delante. La línea punteada es su recorrido.]
]
#block(breakable: false)[
  #fig("paso_e4_tornillos")[Ya apoyada en las torretas de 3 mm, se fija con cuatro tornillos M3 × 6.]
]

== La TTGO y la antena

#block(breakable: false)[
  #paso([TTGO], items: ("1 × TTGO cableada", "2 × M2×6"))[
    Deja el interruptor lateral en *OFF*: solo conecta la batería, que esta versión no usa. La placa enciende igual con 12 V o con USB. Conecta los Dupont a la TTGO y a H1 antes de meterla. Con el OLED hacia ti, inclínala unos 15° y lleva primero el conector de antena hacia el agujero #val[ANT]; después acuéstala: el extremo de los dos agujeros va sobre los postes de la derecha y el extremo USB sobre los dos apoyos de la izquierda.
  ]
  #fig("paso_e5_ttgo")[La TTGO entra inclinada, con el conector de antena por delante.]
]
#block(breakable: false)[
  #fig("paso_e5_tornillos")[Los dos M2 × 6 entran en los postes de 27 mm. Apriétalos solo hasta que asienten. El OLED queda a 1.5 mm de la tapa.]
]
#control[El conector de antena dorado queda centrado frente al agujero #val[ANT].]

#block(breakable: false)[
  #paso([Antena], items: ("1 × antena 433 MHz",))[
    Mete la antena por el agujero #val[ANT] desde abajo y enróscala con la mano hasta el tope. Alrededor queda un anillo de casi 1 mm: tápalo con un cuadro de cinta de espuma de 20 × 20 mm, con un agujero de 8 mm, pegado en la cara inferior. Así no entran insectos.
  ]
  #fig("paso_e6_antena")[La tuerca de la antena entra en el agujero de 11 mm.]
]
#cuidado[Nunca conectes una placa a USB o a 12 V sin la antena puesta. El transmisor puede dañarse en la primera transmisión.]
#porque[La antena trabaja igual apuntando al suelo que al cielo. Apuntando abajo, su agujero no recibe lluvia.]

== Cables y sondas

#block(breakable: false)[
  #paso([Entrar los cables], items: ("sensor de pH", "adaptador 12 V", "DS18B20 · horquilla"))[
    Afloja la tapa de cada prensaestopas y entra los cables desde afuera. El cable de la horquilla pasa por debajo de la TTGO, entre los Dupont de IO12 e IO39, y sigue entre la placa de conexiones y el comparador. Conéctalos según la tabla, tira de cada hilo para confirmar que quedó agarrado y aprieta las tapas abovedadas con la mano y luego un cuarto de vuelta con la llave.
  ]
  #fig("paso_e7_cables")[Cada cable entra por su prensaestopas: pH, 12 V, temperatura y humedad.]
]
#tabla(columns: (auto, 1fr, auto), headers: ("Sensor", "Hilo", "Bornera"), rows: (
  ([pH CWT], [café +V · negro GND · amarillo señal + · azul señal −], [J1]),
  ([Adaptador 12 V], [positivo · negativo], [J2]),
  ([DS18B20], [rojo VDD · amarillo DQ · negro GND], [J3]),
  ([Horquilla], [los dos hilos, sin polaridad], [entrada del LM393]),
))
#control[Ningún cable se desliza al tirarlo suavemente y todos tienen unos 5 cm de holgura adentro.]

== Primera prueba

#paso([Probar con la caja abierta], items: ("PC con PlatformIO", "cable micro-USB"))[
  Con la antena puesta, conecta el adaptador de 12 V y luego el USB al computador. Graba el firmware de prueba (#val[pio run -e emisor_test -t upload]), que envía cada 30 s, y abre el monitor serial (#val[pio device monitor -b 115200]). Cuando todo funcione, graba el firmware normal (#val[pio run -e emisor -t upload]).
]
#control[La pantalla muestra #val[T], #val[H] y #val[pH] con valores razonables y la línea inferior dice #val[TX OK] cada 30 s.]

== Cerrar la caja

#block(breakable: false)[
  #paso([Empaque], items: ("1 × E3", "2 × gel de sílice"))[
    Mete el empaque en el canal del borde empezando por una esquina, con el labio delgado hacia la tapa. Pon los sobres de gel de sílice en el espacio libre a la derecha de la placa de conexiones.
  ]
  #fig("paso_e8_empaque")[El empaque E3 entra en el canal del borde, con el labio hacia la tapa.]
]

#block(breakable: false)[
  #paso([Tapa], items: ("1 × E2", "4 × M3×12"))[
    Presenta la tapa con la ventana abajo a la derecha, frente al OLED, y bájala recta: las cartelas del alero quedan por fuera. Pon los cuatro M3 × 12 y apriétalos en cruz, media vuelta cada vez, hasta que la tapa toque el borde.
  ]
  #fig("paso_e9_tapa")[La tapa entra recta. Su lengüeta dobla el labio del empaque 1 mm.]
]

#figure(grid(columns: (1fr, 1fr), column-gutter: 12pt, align: bottom, image(A("paso_e10_frente")), image(A("paso_e10_abajo"))),
  caption: [Nodo emisor terminado, de frente y desde abajo.])

// ===========================================================================
= Armar el Nodo Receptor

El receptor va en interiores, junto al computador o a un enchufe. Se usa de pie para que su antena quede vertical, igual que la del emisor: acostado sobre la mesa, la diferencia de polarización puede costar hasta 20 dB de señal.

#fig("despiece_receptor")[Despiece isométrico del receptor: base R1, antena, TTGO, tapa R2 y 3 tornillos M3 × 10.]

#block(breakable: false)[
  #paso([TTGO], items: ("1 × R1", "1 × TTGO", "2 × M2×6"))[
    Esta placa no lleva pines soldados. Deja el interruptor lateral en *OFF*: solo conecta la batería, que esta versión no usa. La placa enciende igual con USB. Con el OLED hacia ti, el conector de antena arriba y el extremo USB a la derecha, bájala recta: el conector entra en la ranura en U de la pared superior. Atornilla los dos M2 × 6.
  ]
  #fig("paso_r1_ttgo")[El micro-USB y la microSD quedan a ras de la ventana lateral.]
]

#block(breakable: false)[
  #paso([Antena], items: ("1 × antena",))[
    Enrosca la antena con la mano hasta el tope. Puedes ponerla antes o después de la tapa.
  ]
  #fig("paso_r2_antena")[Antena del receptor, vertical.]
]

#block(breakable: false)[
  #paso([Tapa], items: ("1 × R2", "3 × M3×10"))[
    Presenta la tapa con la ventana frente al OLED; su lengüeta cierra la ranura de la antena. Pon los tres M3 × 10. La esquina superior derecha no lleva tornillo porque ahí está la placa. El RST se alcanza con un clip por el agujero inferior.
  ]
  #fig("paso_r3_tapa")[Tres tornillos cierran la tapa.]
]

#block(breakable: false)[
  #paso([Soporte o pared], items: ("1 × R3",))[
    Para escritorio, encaja el borde inferior de la caja en el canal del soporte; para usar ON/OFF o RST, levántala del canal. Para pared, usa las dos ranuras tipo cerradura del fondo con dos tornillos de vástago de hasta 3.5 mm y cabeza de hasta 7 mm, separados 24 mm y con la cabeza a unos 3 mm de la pared.
  ]
  #figure(grid(columns: (1fr, 1fr), column-gutter: 12pt, align: bottom, image(A("paso_r4_soporte")), image(A("paso_r5_terminado"))),
    caption: [El soporte inclina el receptor 12° hacia atrás.])
]

// ===========================================================================
= Variantes con batería 18650

El emisor también se puede armar sin toma eléctrica: dos baterías 18650 en paralelo van dentro de la misma caja, en una base 18 mm más profunda. Mide temperatura y humedad cada 15 minutos y duerme entre envíos. El receptor puede llevar las mismas dos baterías en un compartimento bajo su soporte, como respaldo ante cortes de luz.

#v(6pt)
#grid(columns: (1fr, 1fr, 1fr, 1fr), column-gutter: 10pt,
  cifra("Emisor", [156 × 100 × 57.5 mm], sub: [2 × 18650 en paralelo, sin pH]),
  cifra("Autonomía estimada", [≈ 18 meses], sub: [≈ 7 meses en condiciones desfavorables]),
  cifra("Carga", [≈ 14 h], sub: [micro-USB de la TTGO, 500 mA]),
  cifra("Receptor", [respaldo de días], sub: [≈ 40 h con WiFi, ≈ 4 días sin WiFi]),
)
#nota[La autonomía sale del modelo de `specs/energia/` con celdas Panasonic NCR18650B y envío cada 15 min; falta medir el consumo real de la placa dormida. Celdas de mala calidad o la caja al sol la reducen.]

== Qué cambia frente a la versión con red

#tabla(columns: (auto, 1fr, 1fr), headers: ("", "Con red (partes 4–6)", "Con batería"), rows: (
  ([Energía], [Adaptador 12 V → reductor 5.2 V → D1 → pin 5V], [2 × 18650 → protección 1S → PTC → conector JST de la TTGO]),
  ([Base], [E1, 156 × 100 × 39.5 mm], [E7, 18 mm más profunda, con topes para dos portapilas en el fondo]),
  ([Placa de módulos], [E4, con marco para el reductor], [E8, sin marco: el reductor no tiene dónde montarse]),
  ([Pasos inferiores], [pH y 12V con prensaestopas PG9], [pH y 12V cerrados con dos tapones E6]),
  ([pH], [Sí (necesita 10–30 V)], [No por ahora: se envía #val[NA]]),
  ([Envío], [Cada 5 min, siempre despierto], [Cada 15 min; duerme entre envíos]),
  ([Pantalla], [Siempre encendida], [8 s al encender o al pulsar RST; luego apagada]),
  ([Firmware], [#val[emisor]], [#val[emisor_bateria]]),
))
Tapa E2, empaque E3, capuchón E5, tapones E6, prensaestopas PG7, TTGO, antena, sondas de temperatura y humedad, y la placa de conexiones son los mismos de la versión con red.

== Seguridad

#cuidado[Nunca conectes la batería al JST si el reductor alimenta el pin 5V de la TTGO. Sin USB, la placa une su riel de 5V con la batería y los 4.9 V del reductor cargarían la celda sin control. En la versión con batería el cable 5V de H1 queda sin conectar.]
#cuidado[Usa el cable JST que viene con la TTGO: su rojo es el positivo. Si usas otro, compara la posición de sus hilos con la del cable original antes de conectarlo: los que se venden sueltos no siempre traen el rojo en el mismo pin. Al revés, la placa se daña.]
#cuidado[Las dos celdas deben ser del mismo modelo y lote, y tener el mismo voltaje (diferencia menor a 0.05 V) antes de unirlas en paralelo. Cárgalas por separado hasta llenas antes del primer montaje.]
#porque[La batería admite como máximo 50 °C guardada y se carga solo entre 0 y 45 °C (hoja de datos de la NCR18650B). Por eso la caja va a la sombra, el alero no se quita y la carga se hace en interiores.]

== Qué comprar

#tabla(columns: (1fr, auto, auto), headers: ("Componente", "Cant.", "Nodo"), rows: (
  ([Celda 18650 de marca, punta plana, *sin* protección: Panasonic NCR18650B (3200 mAh) o Samsung 25R (2500 mAh). Evita las de «6800/9800 mAh»: son falsas.], [2], [Cada uno]),
  ([Portapilas *individual* 1 × 18650 (≈ 78 × 21 × 20 mm). No uses uno doble: casi todos vienen en serie.], [2], [Cada uno]),
  ([Módulo de protección 1S DW01A + FS8205A, de 3 A o más], [1], [Cada uno]),
  ([Fusible rearmable PTC radial de 1.1 A], [1], [Cada uno]),
  ([Cable con conector JST PH 2.0 de 2 polos: usa el que trae la TTGO], [1], [Cada uno]),
  ([Amarres plásticos de 2.5 mm, 20 cm], [2], [Cada uno]),
  ([Cable 22 AWG rojo y negro, termoencogible, cinta doble faz], [—], [Cada uno]),
  ([Tornillos M3 × 10], [4], [Receptor]),
  ([Cargador de 5 V y 1 A con cable micro-USB], [1], [Para cargar]),
))

== Piezas impresas

#grid(columns: (1fr, 1fr), column-gutter: 12pt, row-gutter: 14pt,
  pieza(A("pieza_E7"), [Base con batería], 1, code: "E7", dims: dims("E7"), use: [Reemplaza a E1]),
  pieza(A("pieza_E8"), [Placa sin reductor], 1, code: "E8", dims: dims("E8"), use: [Reemplaza a E4]),
  pieza(A("pieza_R4"), [Compartimento], 1, code: "R4", dims: dims("R4"), use: [Receptor]),
  pieza(A("pieza_R5"), [Tapa-soporte], 1, code: "R5", dims: dims("R5"), use: [Reemplaza a R3]),
)

#tabla(
  columns: (auto, auto, auto, auto, auto, auto),
  headers: ("Pieza", "Material", "Perímetros", "Relleno", "Gramos", "Tiempo"),
  rows: ("E7", "E8", "R4", "R5").map(c => {
    let v = imp.at(c)
    ([#c], [#v.material], [#v.perimetros], [#v.relleno %], [#calc.round(v.g, digits: 1) g], horas(v.s))
  }),
)
Se imprimen tal como vienen los STL, sin soportes y con los mismos ajustes de la parte 2. Del emisor de red se reutilizan E2, E3, E5 y dos E6. E7 tarda unas #horas(imp.E7.s): déjala de noche.

#cuidado[Las medidas de los portapilas cambian entre fabricantes. Antes de imprimir E7 o R4, mide el tuyo y, si difiere, ajusta `HOLDER18650_L/W/H` en `sensors.py` y regenera las piezas (parte 12).]

== Cableado de la batería

#figure(esquema_bateria(), caption: [Las dos celdas van en paralelo; la protección y el fusible quedan entre ellas y el JST.])

#paso([Preparar el paquete], items: ("2 × portapilas", "1 × protección 1S", "1 × PTC", "1 × cable JST", "multímetro"))[
  Une los dos portapilas en paralelo: rojo con rojo y negro con negro. El positivo común va a B+ de la protección y el negativo común a B−. De P+ sale el PTC hacia el hilo positivo del JST; P− va al negativo. Cubre cada unión con termoencogible. Pon las celdas y mide entre los dos pines del JST: entre 3.0 y 4.2 V.
]
#control[Con el cable JST enchufado a la TTGO y sin celdas, el hilo negro pita con el pin GND y el rojo no. Solo entonces únelo al paquete: rojo a P+ (por el PTC), negro a P−.]

== Armar el emisor con batería

#fig("despiece_emisor_bateria")[Despiece isométrico del emisor con batería. De abajo hacia arriba: base E7, portapilas 2 × 18650 y protección 1S, placa de módulos E8, TTGO, empaque E3 y tapa E2.]

#block(breakable: false)[
  #paso([Portapilas en la base], items: ("1 × E7", "paquete de baterías", "2 × amarre 2.5 mm", "cinta doble faz"))[
    Asienta los dos portapilas entre los topes del fondo, con los cables hacia la derecha. Pega la protección con cinta doble faz en el recuadro marcado a la derecha. Pasa cada amarre por los dos puentes que quedan a lado y lado y ciérralo por encima de las celdas: sujeta los portapilas y las celdas a la vez.
  ]
  #fig("paso_b1_portapilas")[Los portapilas van en el fondo; los dos amarres pasan por encima.]
]

#block(breakable: false)[
  #paso([Tapones y PG7], items: ("2 × PG7 · 2 × E6",))[
    Pon los PG7 por #val[T] y #val[H] como en la versión con red, y cierra los agujeros #val[pH] y #val[12V] con los tapones de TPU.
  ]
  #fig("paso_b3_tapones")[Sin pH ni adaptador, sus dos pasos se cierran con tapones E6.]
]

#block(breakable: false)[
  #paso([Placa de módulos], items: ("1 × E8", "placa de conexiones", "1 × LM393", "4 × M2×6 · 4 × M3×6"))[
    Arma E8 como E4 (parte 5), pero sin reductor, D1 ni D2. La placa de conexiones es la misma: J1 y J2 quedan libres. Pasa por la ventana grande de la placa el cable JST y el de la horquilla. Mete E8 inclinada, como E4, y atorníllala sobre las cuatro columnas con 4 M3 × 6.
  ]
  #fig("paso_b2_placa")[La placa de módulos E8 también entra inclinada y queda sobre columnas de 21 mm, encima de las baterías.]
]
#cuidado[En H1 conecta solo 3V3, GND, IO4, IO12, IO36 e IO39. El cable 5V no se usa con batería.]

#paso([TTGO, antena, prueba y cierre], items: ("TTGO · antena", "PC con PlatformIO", "E3 · E2 · 4 × M3×12"))[
  Monta la TTGO y la antena como en la parte 5, con el interruptor lateral en *OFF*. Conecta el JST y pasa el interruptor a *ON*. Graba #val[pio run -e emisor_bateria_test -t upload]: envía cada 30 s. Cuando todo funcione, graba #val[pio run -e emisor_bateria -t upload], pon el empaque y cierra la tapa como en la parte 5.
]
#control[Al encender, la pantalla muestra #val[Bat 3.xxV] y #val[TX OK], y se apaga a los 8 s. En la plataforma, las lecturas llegan con fuente #val[battery] y su voltaje.]

== Cargar las baterías

#paso([Carga], items: ("cargador 5 V · 1 A", "cable micro-USB"))[
  Lleva el nodo a interiores y abre la tapa. Conecta el micro-USB de la TTGO al cargador: el LED azul de carga se enciende y se apaga cuando la batería está llena, en unas 14 h. También puedes sacar las celdas y cargarlas en un cargador externo, las dos juntas.
]
#nota[La plataforma avisa con #val[LOW_BATTERY] cuando el voltaje baja de 3.55 V (aviso) y de 3.40 V (crítico). Por debajo de 3.35 V, dos veces seguidas, el emisor se apaga solo para proteger las celdas; después de cargarlas, pulsa RST.]

== Receptor con batería

El receptor escucha la radio todo el tiempo, así que con batería dura días, no meses. Su uso es como respaldo: con el adaptador USB y la batería conectados a la vez, la placa se alimenta del USB y carga la batería; si se va la luz, pasa sola a la batería.

#block(breakable: false)[
  #paso([Compartimento], items: ("1 × R4", "paquete de baterías", "2 × amarre 2.5 mm"))[
    Arma un paquete igual al del emisor. Asienta los portapilas en R4, pega la protección en el recuadro de la derecha y cierra los dos amarres por encima. Saca el cable JST por el agujero de la tapa-soporte R5 y atornilla R5 con 4 M3 × 10.
  ]
  #fig("paso_rb1_compartimento")[Compartimento R4 con los dos portapilas, la protección 1S y la tapa-soporte R5.]
]

#block(breakable: false)[
  #paso([Receptor sobre el soporte], items: ("receptor armado", "1 × R5"))[
    Graba #val[pio run -e receptor_bateria -t upload]. Entra el cable JST por la ventana lateral USB/SD del receptor, conéctalo a la TTGO y apoya el receptor en el canal de R5. Para usar el interruptor ON/OFF, levanta el receptor del canal.
  ]
  #fig("paso_rb2_terminado")[Receptor sobre el compartimento de baterías; el cable sube por la ventana lateral.]
]
#control[La última línea de la pantalla alterna entre el estado del servidor y #val[Bat x.xxV].]

// ===========================================================================
= Puesta en marcha

== Grabar el firmware

El firmware está en `firmware/`, un único proyecto PlatformIO. Los dos nodos comparten la misma definición de radio (433 MHz, SF9, BW 125 kHz, CR 4/5, sincronía #val[0x12]).

#tabla(columns: (auto, 1fr), headers: ("Comando (desde firmware/)", "Uso"), rows: (
  ([`pio run -e emisor_test -t upload`], [Emisor en modo prueba: envía cada 30 s.]),
  ([`pio run -e emisor -t upload`], [Emisor normal: envía cada 300 s.]),
  ([`pio run -e emisor_bateria -t upload`], [Emisor con batería 18650: duerme entre envíos y envía cada 900 s (parte 7).]),
  ([`pio run -e receptor -t upload`], [Receptor.]),
  ([`pio run -e receptor_bateria -t upload`], [Receptor con respaldo 18650: muestra el voltaje de la batería.]),
  ([`pio device monitor -b 115200`], [Monitor serial. En el emisor: #k[t] modo prueba, #k[e] enviar ya, #k[c] lectura de calibración.]),
))

Antes de grabar el emisor, revisa en `src/emisor/config.h` que `NODE_ID` sea el identificador de la pila en la plataforma web. Si el texto del OLED sale de cabeza, cambia `OLED_ROTATION` entre 0 y 2.

== Conectar el receptor

Sin WiFi, el receptor entrega cada lectura por el puerto serie y el puente del backend la sube: #val[go run ./cmd/serial-bridge -port /dev/ttyACM0 -key CLAVE]. La clave del gateway se crea en la plataforma, en Ajustes. Con WiFi, el receptor envía solo: escribe la red, la dirección del servidor y esa misma clave en `secrets.h`. Si se cae la red, guarda hasta 16 lecturas y las envía después con su hora real.

// ===========================================================================
= Instalación en campo

#figure(instalacion(), caption: [Ubicación de la caja y de las sondas. Sin escala.])

#paso([Estaca y caja], items: ("estaca o tubo de 1\"", "abrazaderas o amarres"))[
  Clava la estaca a 30–50 cm del borde de la pila, del lado donde menos se trabaja con la pala. Fija la caja por las orejas a 40–60 cm del suelo. Forma en cada cable una curva en U debajo de la caja: el agua gotea en el punto más bajo y no llega al prensaestopas.
]
#paso([Sondas], items: ("DS18B20 · horquilla · pH", "varilla de 6–8 mm"))[
  Abre camino con la varilla y mete la DS18B20 en el núcleo, a media altura y a 40 cm o más del borde. Clava la horquilla vertical hasta la base de las puntas, con el capuchón fuera del compost. El sensor de pH va en la capa exterior, a 15–20 cm de la superficie, inserto hasta el fondo y sin piedras; espera 5 min antes de leer.
]
#porque[El fabricante del sensor de pH garantiza lecturas fiables hasta 60 °C, y el núcleo pasa de ahí en fase termófila: por eso va en la capa exterior. La caja va a la sombra porque al sol pasa de 50 °C.]
#control[La caja está vertical, con el alero arriba y la antena abajo, y todos los cables bajan antes de subir hacia la pila.]

// ===========================================================================
= Calibración

== Humedad

El higrómetro mide la resistencia entre las dos puntas: alta en compost seco, baja en compost húmedo. El valor depende de la sal del material, así que conviene calibrarlo con el compost de tu pila.

#paso([Seco y mojado], items: ("emisor en modo prueba", "vaso con agua"))[
  Con el monitor serial abierto, deja la horquilla al aire y anota #val[hum_raw] cuando deje de cambiar: es `HUM_RAW_DRY`. Métela en agua solo hasta la base de las puntas y anota #val[hum_raw]: es `HUM_RAW_WET`. Escribe los dos en `config.h` y vuelve a grabar.
]
#nota[Para que 100 % signifique compost a capacidad de campo, usa una muestra de tu compost saturada y escurrida en lugar del vaso de agua. Revisa la horquilla cada mes y cámbiala cuando las puntas se vean negras o comidas.]

== pH

El CWT-Soil-PH-V5 sale calibrado de fábrica: entrega 0 V a pH 3 y 5 V a pH 9, en línea recta (pH = 1.2 × V + 3), con exactitud de ±0.3. El firmware ya trae esa recta. Por debajo de pH 3.3, aproximadamente, la placa no distingue la señal de un sensor desconectado y muestra #val[NA].

#paso([Verificar con tampones], items: ("tampón 6.86 y 4.01", "agua destilada"))[
  Sumerge las puntas en el tampón 6.86, espera 2 minutos y compara con la pantalla. Enjuaga con agua destilada y repite con el 4.01. Si alguna lectura se desvía más de 0.3, activa la calibración a dos puntos (`PH_CAL_ENABLED`) en `config.h` con los voltajes que imprime el monitor.
]

// ===========================================================================
= Problemas frecuentes

== Al imprimir

#tabla(columns: (auto, auto, 1fr), headers: ("Síntoma", "Causa probable", "Qué hacer"), rows: (
  ([Las letras de la tapa se cierran], [Primera capa muy aplastada], [Compensación de pata de elefante o subir 0.05 mm el primer Z.]),
  ([La base se despega en las esquinas], [Pieza grande en PETG o ASA], [Cama más caliente, borde (brim) de 5 mm, impresora cerrada para ASA.]),
  ([Un tornillo no entra], [Piloto cerrado], [Repasar con broca de 2.5 mm (M3) o 1.5 mm (M2) a mano.]),
))

== Al armar y encender

#tabla(columns: (auto, 1fr), headers: ("Síntoma", "Qué revisar"), rows: (
  ([Pantalla negra], [Cable USB de datos; en el monitor aparece #val[\# OLED no detectada].]),
  ([La TTGO no enciende con 12 V], [Adaptador al revés (D2 bloquea), D1 o D2 al revés, o reductor sin ajustar. Riel 12V: 11.0–12.5 V. Riel 5V: unos 4.9 V.]),
  ([#val[T ERROR] o −127 °C], [Falta R1 (4.7 kΩ entre DQ y 3V3) o el cable amarillo no está en IO4.]),
  ([Humedad fija en 0 %], [Horquilla sin conectar al YL-38 o seca.]),
  ([Humedad fija en 100 %], [Cable morado (IO12) o azul (IO36) suelto, o puntas en corto; el monitor avisa #val[ADVERTENCIA humedad].]),
  ([#val[pH --]], [Sin 12 V, hilo amarillo fuera de J1 o divisor R2/R3 mal soldado, o pH menor de 3.3.]),
  ([No arranca con una microSD puesta], [Saca la tarjeta: comparte el pin IO12.]),
  ([El receptor no recibe], [Antenas puestas; ambos con el firmware de esta versión; prueba primero con las cajas a 2–3 m.]),
  ([Con batería: no enciende], [Interruptor lateral en OFF, polaridad del JST invertida, BMS en protección (se rearma conectando el USB) o celdas descargadas.]),
  ([Con batería: la OLED se apaga], [Es normal: solo se enciende 8 s al pulsar RST o al conectar la batería; luego el nodo duerme.]),
  ([Con batería: dejó de enviar], [Si el último voltaje fue menor de 3.35 V, el nodo se apagó para proteger las celdas: cárgalas y pulsa RST.]),
))

== En campo

#tabla(columns: (auto, 1fr), headers: ("Síntoma", "Qué revisar"), rows: (
  ([Agua dentro de la caja], [Prensaestopas flojo, tapa apretada en desorden o empaque fuera del canal. Seca y cambia el gel de sílice.]),
  ([Hormigas dentro], [Falta o se despegó el cuadro de cinta de espuma alrededor de la antena.]),
  ([Lecturas de pH que saltan], [El sensor quedó en tierra seca o con piedras, o la pila pasó de 60 °C. Muévelo a la capa exterior.]),
))

// ===========================================================================
= Modificar y compartir

== Parámetros del diseño

Todas las piezas salen de scripts paramétricos de FreeCAD. Estos son los parámetros que más se ajustan:

#tabla(columns: (auto, auto, 1fr), headers: ("Parámetro", "Valor", "Qué cambia"), rows: (
  ([`L`, `W`, `H`], [156, 100, 36], [Medidas exteriores de la base del emisor (`build_emisor.py`).]),
  ([`WALL`, `FLOOR`], [3.0], [Espesor de paredes y fondo.]),
  ([`PORTS`], [—], [Posición y diámetro de cada paso de la cara inferior.]),
  ([`GLASS_TO_LID`], [1.5], [Distancia del cristal del OLED a la tapa.]),
  ([`BOSS_INSERT`], [False], [True cambia los pilotos M3 por alojamientos para insertos de latón.]),
  ([`PH_CABLE_D`, `FORK_*`, `BUCK_*`, `LM393_*`], [—], [Medidas de los módulos y sensores (`sensors.py`).]),
  ([`HOLDER18650_L/W/H`], [78, 21, 20], [Portapilas de las variantes con batería. Mide el tuyo antes de imprimir.]),
  ([`VARIANT`], [red · bateria], [Variante de la caja. `build_emisor_bateria.py` y `build_receptor_bateria.py` fijan "bateria".]),
))

== Regenerar los archivos

#block(fill: tint, inset: 8pt, width: 100%, breakable: false)[
  #set text(font: mono, size: 7.4pt, top-edge: "ascender", bottom-edge: "descender")
  #set par(leading: 0.55em, justify: false)
  cd hardware-cad/scripts\
  NODE=emisor freecadcmd check_build.py \# STL, STEP, FCStd y verificación\
  NODE=receptor freecadcmd check_build.py\
  NODE=emisor_bateria freecadcmd check_build.py \# variantes con batería\
  NODE=receptor_bateria freecadcmd check_build.py\
  python3 slice_stats.py /ruta/a/prusa-slicer \# gramos y tiempos\
  cd ../../docs-typst\
  python3 placa_check.py \# placa de conexiones contra el esquema\
  bash iso/generar.sh \# dibujos SVG desde los BREP, y su comprobación\
  bash build-all.sh
]

== Licencia

El código, los modelos y esta guía se distribuyen bajo licencia MIT (archivo `LICENSE`): puedes usarlos, modificarlos y compartirlos, también con fines comerciales, conservando el aviso de copyright. El modelo de la placa en `hardware-cad/referencias/` es de LILYGO.
