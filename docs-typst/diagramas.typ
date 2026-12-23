// Diagramas vectoriales del manual (CeTZ). Colores = colores de cable sugeridos.
#import "@preview/cetz:0.4.2": canvas, draw
#import "common.typ": ink, ink-soft, rule-color, accent

#let c12v = rgb("#6D4C41")
#let c5v = rgb("#C62828")
#let c3v = rgb("#EF6C00")
#let cgnd = rgb("#212121")
#let cdq = rgb("#F9A825")
#let chum = rgb("#1565C0")
#let cph = rgb("#2E7D32")
#let csw = rgb("#7B1FA2")

#let lbl(x, size: 6.5pt, fill: ink, weight: "regular") = text(font: "Inter", size: size, fill: fill, weight: weight)[#x]
#let mono(x, size: 6.3pt, fill: ink) = text(font: "IBM Plex Mono", size: size, fill: fill)[#x]

// ---------------------------------------------------------------------------
// Mapa de pines de la TTGO vista por DETRÁS (lado del módulo LoRa)
// ---------------------------------------------------------------------------
#let pinmap() = canvas(length: 1cm, {
  import draw: *
  // placa 64.47 × 27.13 mm a escala 1:4.3 aprox. (largo vertical)
  let W = 4.6
  let Hh = 10.9
  rect((0, 0), (W, Hh), stroke: 0.8pt + ink, fill: rgb("#F5F5F3"), radius: 0.12)
  // SMA a la izquierda (lado del conector), USB abajo
  rect((-0.75, 2.45), (0.05, 3.55), stroke: 0.6pt + ink, fill: rgb("#E8D9A8"))
  content((-0.4, 3.85), lbl("SMA", size: 5.8pt))
  rect((2.6, -0.18), (3.9, 0.35), stroke: 0.6pt + ink, fill: rgb("#DADADA"))
  content((3.25, -0.48), lbl("micro-USB", size: 5.8pt))
  circle((0.58, 10.45), radius: 0.17, stroke: 0.6pt + ink)
  circle((4.33, 10.45), radius: 0.17, stroke: 0.6pt + ink)
  content((W / 2, 10.45), lbl("agujeros Ø2", size: 5.6pt, fill: ink-soft))
  rect((1.2, 4.6), (3.4, 7.3), stroke: 0.5pt + ink-soft, fill: white)
  content((2.3, 5.95), lbl("módulo\nLoRa", size: 5.6pt, fill: ink-soft))

  let left = ("S_VP·36", "S_VN·39", "RST", "34", "35", "14", "12", "13", "15", "2", "0", "4", "25")
  let right = ("21", "TXD", "RXD", "22", "23", "19", "LoRa2", "LoRa1", "26", "GND", "3.3V", "GND", "5V")
  let used = (
    "S_VP·36": chum, "S_VN·39": cph, "4": cdq, "12": csw,
    "GND": cgnd, "3.3V": c3v, "5V": c5v,
  )
  // escala real: cabeceras entre y_s = 25.8 y -4.7 mm (0.169 cm/mm)
  let y0 = 9.81
  let dy = 0.43
  for (i, name) in left.enumerate() {
    let y = y0 - i * dy
    let c = used.at(name, default: none)
    circle((0.38, y), radius: 0.1, fill: if c != none { c } else { white }, stroke: 0.5pt + ink)
    content((-0.18, y), anchor: "east", lbl(name, size: 6.2pt, weight: if c != none { "bold" } else { "regular" },
      fill: if c != none { ink } else { ink-soft }))
  }
  for (i, name) in right.enumerate() {
    let y = y0 - i * dy
    let c = if i >= 9 { used.at(name, default: none) } else { none }
    circle((W - 0.38, y), radius: 0.1, fill: if c != none { c } else { white }, stroke: 0.5pt + ink)
    content((W + 0.18, y), anchor: "west", lbl(name, size: 6.2pt, weight: if c != none { "bold" } else { "regular" },
      fill: if c != none { ink } else { ink-soft }))
  }
  content((W / 2, -1.05), lbl("Vista trasera (lado del módulo LoRa), como en la serigrafía", size: 6pt, fill: ink-soft))
})

// ---------------------------------------------------------------------------
// Esquema de la placa de conexiones 7×3 cm, en cuatro bloques independientes.
// Regla del dibujo: ningún cable se cruza con otro. Los puntos con el mismo nombre
// (12V, GND) van unidos en la placa; las banderas grises son los 7 hilos de H1.
// ---------------------------------------------------------------------------
#let esquema() = canvas(length: 1cm, {
  import draw: *
  let wire(pts, c) = line(..pts, stroke: 1.1pt + c)
  let dot(p, c) = circle(p, radius: 0.075, fill: c, stroke: none)
  let gnd(x, y) = {
    line((x - 0.2, y), (x + 0.2, y), stroke: 1.1pt + cgnd)
    line((x - 0.13, y - 0.08), (x + 0.13, y - 0.08), stroke: 1.1pt + cgnd)
    line((x - 0.06, y - 0.16), (x + 0.06, y - 0.16), stroke: 1.1pt + cgnd)
    content((x + 0.28, y - 0.08), anchor: "west", lbl("GND", size: 5.6pt))
  }
  let resh(x0, x1, y, name, val) = {
    let m = (x0 + x1) / 2
    line((x0, y), (x1, y), stroke: 1.1pt + cph)
    rect((m - 0.38, y - 0.14), (m + 0.38, y + 0.14), stroke: 0.8pt + ink, fill: white)
    content((m, y + 0.34), lbl([*#name* · #val], size: 6.3pt))
  }
  let resv(x, ytop, ybot, name, val) = {
    let m = (ytop + ybot) / 2
    line((x, ytop), (x, ybot), stroke: 1.1pt + ink)
    rect((x - 0.14, m - 0.32), (x + 0.14, m + 0.32), stroke: 0.8pt + ink, fill: white)
    content((x + 0.26, m), anchor: "west", lbl([*#name* · #val], size: 6.3pt))
  }
  // diodo horizontal: corriente de izquierda a derecha, barra = banda del componente
  let diodo(x, y, name) = {
    line((x - 0.2, y + 0.18), (x - 0.2, y - 0.18), (x + 0.14, y), close: true, stroke: 0.8pt + ink, fill: white)
    line((x + 0.16, y + 0.2), (x + 0.16, y - 0.2), stroke: 1.6pt + ink)
    content((x, y + 0.42), lbl([*#name* · 1N5819], size: 6.3pt))
    content((x + 0.22, y - 0.36), lbl("banda", size: 6pt))
  }
  // bandera de H1 (hilo hacia la TTGO); la punta izquierda toca el cable
  let h1(x, y, pin, c) = {
    line((x, y), (x + 0.2, y + 0.19), (x + 1.55, y + 0.19), (x + 1.55, y - 0.19), (x + 0.2, y - 0.19), close: true,
      stroke: 0.7pt + ink, fill: rgb("#E9E9E6"))
    circle((x + 0.3, y), radius: 0.07, fill: c, stroke: none)
    content((x + 0.45, y), anchor: "west", mono("H1·" + pin, size: 6pt))
  }
  let riel(x, y, name, c) = {
    rect((x, y - 0.17), (x + 0.68, y + 0.17), stroke: 0.8pt + c, fill: white, radius: 0.08)
    content((x + 0.34, y), lbl(name, size: 6pt, fill: c, weight: "bold"))
  }
  let bloque(x0, y0, x1, y1, title) = {
    rect((x0, y0), (x1, y1), stroke: 0.5pt + rule-color, radius: 0.1)
    content((x0 + 0.18, y1 - 0.26), anchor: "west", lbl(title, size: 6.8pt, weight: "bold"))
  }
  // bornera o conector vertical con los pines al borde derecho
  let conector(x, w, ys, names, title, fill: rgb("#DDEFE3")) = {
    let top = calc.max(..ys) + 0.28
    let bot = calc.min(..ys) - 0.28
    rect((x, bot), (x + w, top), stroke: 0.8pt + ink, fill: fill)
    content((x + w / 2, top + 0.2), lbl(title, size: 6.3pt, weight: "bold"))
    for (y, n) in ys.zip(names) { content((x + w - 0.08, y), anchor: "east", lbl(n, size: 5.8pt)) }
  }

  // --- 1. Alimentación -------------------------------------------------------
  bloque(0, 5.0, 14.15, 8.15, "1 · Alimentación")
  let yp = 7.0
  let yn = 5.75
  conector(0.25, 1.1, (yp, yn), ([*+*], [*−*]), "J2 · 12 V")
  wire(((1.35, yp), (6.0, yp)), c12v)
  diodo(2.6, yp, "D2")
  dot((4.2, yp), c12v)
  wire(((4.2, yp), (4.2, 6.55)), c12v)
  riel(3.86, 6.38, "12V", c12v)
  wire(((1.35, yn), (6.0, yn)), cgnd)
  dot((4.2, yn), cgnd); wire(((4.2, yn), (4.2, 5.45)), cgnd); gnd(4.2, 5.45)
  rect((6.0, 5.4), (8.5, 7.35), stroke: 0.8pt + ink, fill: rgb("#DCE6F5"))
  content((7.25, 6.52), lbl("Reductor", size: 6.8pt, weight: "bold"))
  content((7.25, 6.22), lbl("ajustar a 5.2 V", size: 5.8pt, fill: ink-soft))
  content((6.08, yp), anchor: "west", mono("IN+", size: 5.8pt)); content((6.08, yn), anchor: "west", mono("IN−", size: 5.8pt))
  content((8.42, yp), anchor: "east", mono("OUT+", size: 5.8pt)); content((8.42, yn), anchor: "east", mono("OUT−", size: 5.8pt))
  wire(((8.5, yp), (12.4, yp)), c5v)
  diodo(9.7, yp, "D1")
  content((11.5, yp + 0.24), lbl("riel 5V", size: 6pt, fill: c5v, weight: "bold"))
  h1(12.4, yp, "5V", c5v)
  wire(((8.5, yn), (12.4, yn)), cgnd)
  dot((10.4, yn), cgnd); wire(((10.4, yn), (10.4, 5.45)), cgnd); gnd(10.4, 5.45)
  h1(12.4, yn, "GND", cgnd)

  // --- 2. pH -----------------------------------------------------------------
  bloque(0, 0, 7.0, 4.75, "2 · pH")
  conector(0.25, 1.75, (3.45, 2.7, 1.95, 0.75), ([marrón · *+V*], [negro · *GND*], [amarillo · *SIG*], [azul · *SIG−*]), "J1 · pH")
  wire(((2.0, 3.45), (3.0, 3.45)), c12v); riel(3.0, 3.45, "12V", c12v)
  wire(((2.0, 2.7), (2.5, 2.7), (2.5, 2.62)), cgnd); gnd(2.5, 2.62)
  wire(((2.0, 1.95), (3.0, 1.95)), cph)
  resh(3.0, 4.6, 1.95, "R2", "10 kΩ")
  wire(((4.6, 1.95), (5.3, 1.95)), cph)
  dot((4.6, 1.95), cph)
  resv(4.6, 1.95, 0.55, "R3", "15 kΩ"); gnd(4.6, 0.55)
  h1(5.3, 1.95, "IO39", cph)
  wire(((2.0, 0.75), (2.5, 0.75), (2.5, 0.55)), cgnd); gnd(2.5, 0.55)

  // --- 3. Temperatura --------------------------------------------------------
  bloque(7.3, 1.9, 14.15, 4.75, "3 · Temperatura")
  conector(7.55, 1.75, (3.65, 2.95, 2.35), ([rojo · *VDD*], [amarillo · *DQ*], [negro · *GND*]), "J3 · Temp.")
  wire(((9.3, 3.65), (12.4, 3.65)), c3v)
  wire(((9.3, 2.95), (12.4, 2.95)), cdq)
  dot((10.4, 3.65), c3v); dot((10.4, 2.95), cdq)
  // R1 vertical entre 3V3 y DQ
  line((10.4, 3.65), (10.4, 2.95), stroke: 1.1pt + ink)
  rect((10.27, 3.1), (10.53, 3.5), stroke: 0.8pt + ink, fill: white)
  content((10.64, 3.3), anchor: "west", lbl([*R1* · 4.7 kΩ], size: 6.3pt))
  h1(12.4, 3.65, "3V3", c3v)
  h1(12.4, 2.95, "IO4", cdq)
  wire(((9.3, 2.35), (9.8, 2.35), (9.8, 2.24)), cgnd); gnd(9.8, 2.24)

  // --- 4. Humedad ------------------------------------------------------------
  bloque(7.3, -1.0, 14.15, 1.75, "4 · Humedad")
  conector(7.55, 1.75, (0.7, 0.1, -0.5), ([*VCC*], [*GND*], [*AO*]), "H2 → YL-38", fill: rgb("#E9E9E6"))
  wire(((9.3, 0.7), (12.4, 0.7)), csw); h1(12.4, 0.7, "IO12", csw)
  wire(((9.3, 0.1), (9.8, 0.1), (9.8, -0.02)), cgnd); gnd(9.8, -0.02)
  wire(((9.3, -0.5), (12.4, -0.5)), chum); h1(12.4, -0.5, "IO36", chum)
  content((10.95, 0.1), anchor: "west", lbl("el pin DO del YL-38 no se usa", size: 5.8pt, fill: ink-soft))

  content((0.05, -0.28), anchor: "west", lbl("12V y GND: todos los puntos con ese nombre van unidos.", size: 6pt, fill: ink-soft))
  content((0.05, -0.58), anchor: "west", lbl("H1·x: hilo Dupont al pin x de la TTGO; la línea lleva su color.", size: 6pt, fill: ink-soft))
})

// ---------------------------------------------------------------------------
// Primera energización: pruebas en orden (estado, dónde medir, valor esperado).
// Fuente única: la guía las muestra con tabla(); los valores salen del esquema de arriba.
// ---------------------------------------------------------------------------
#let pruebas-sin-energia = (
  ([12V – GND · 5V – GND · 3V3 – GND], [ohmios], [No pita. En 12V y 5V la lectura puede arrancar baja y subir: son los condensadores del reductor.]),
  ([H1·IO39 – GND], [ohmios], [≈ 15 kΩ (R3)]),
  ([H1·IO39 – J1 SIG], [ohmios], [≈ 10 kΩ (R2)]),
  ([H1·IO4 – H1·3V3], [ohmios], [≈ 4.7 kΩ (R1)]),
  ([J1 GND y J1 SIG− – GND], [continuidad], [Pita]),
  ([D2: roja en J2 +, negra en riel 12V], [diodo], [0.1–0.4 V; con las puntas al revés, «OL»]),
  ([D1: roja en OUT+, negra en riel 5V], [diodo], [0.1–0.4 V; con las puntas al revés, «OL»]),
)
#let pruebas-con-energia = (
  ([1 · Adaptador solo], [roja en +, negra en −], [11.4–12.6 V, sin signo menos]),
  ([2 · Adaptador en J2, sin sensores ni TTGO], [riel 12V], [11.0–12.5 V]),
  ([2 · igual], [OUT+ del reductor], [5.15–5.25 V]),
  ([2 · igual], [hilo 5V de H1], [4.9–5.2 V]),
  ([2 · igual], [hilos 3V3, IO4, IO12, IO36 e IO39 de H1], [0 V en los cinco]),
  ([3 · Más el sensor de pH], [J1 SIG], [0–5 V]),
  ([3 · igual], [hilo IO39 de H1], [0.6 veces lo anterior; nunca más de 3.1 V]),
  ([4 · Todo, con antena], [riel 5V], [4.7–5.1 V]),
  ([4 · igual], [H1·3V3], [3.2–3.4 V]),
)

// ---------------------------------------------------------------------------
// Instalación en campo (vista lateral, sin escala)
// ---------------------------------------------------------------------------
#let instalacion() = canvas(length: 0.9cm, {
  import draw: *
  let hoja(p, q) = line(p, q, stroke: 0.4pt + ink-soft)
  // suelo y pila
  line((-0.6, 0), (13.6, 0), stroke: 1pt + ink)
  for i in range(0, 28) { line((-0.4 + i * 0.5, 0), (-0.65 + i * 0.5, -0.25), stroke: 0.5pt + ink-soft) }
  bezier((5.2, 0), (13.2, 0), (7.2, 5.6), (11.4, 5.6), stroke: 1pt + ink, fill: rgb("#EFE8DA"))
  content((10.15, 3.15), lbl("pila de compost", size: 7pt, fill: ink-soft))
  // estaca y caja de perfil, con el frente a la derecha
  rect((0.8, -0.9), (1.15, 6.2), stroke: 0.8pt + ink, fill: rgb("#E6D7BF"))
  rect((1.15, 2.2), (1.95, 5.2), stroke: 1pt + ink, fill: rgb("#DCE8E0"))
  line((1.15, 5.2), (2.45, 5.2), stroke: 1.6pt + ink)
  content((2.55, 5.2), anchor: "west", lbl("alero", size: 6.5pt))
  content((2.15, 3.7), anchor: "west", lbl("Nodo Emisor", size: 6.5pt, weight: "bold"))
  rect((1.7, 1.25), (1.86, 2.2), stroke: 0.6pt + ink, fill: ink)
  hoja((1.92, 1.75), (2.45, 1.75))
  content((2.52, 1.75), anchor: "west", lbl("antena", size: 6.5pt))
  hoja((0.12, 2.2), (0.74, 2.2))
  line((0.3, 0), (0.3, 2.2), stroke: 0.5pt + ink-soft, mark: (start: ">", end: ">"))
  content((0.2, 1.1), anchor: "east", lbl("40–60 cm", size: 6.5pt))
  // tres cables, uno por sonda: bajan de la caja antes de subir a la pila
  let cable(c, ..p) = hobby(..p, stroke: 1.1pt + c)
  cable(cph, (1.26, 2.2), (1.36, 1.2), (2.2, 0.5), (3.6, 0.55), (5.0, 1.45), (6.6, 2.2))
  cable(cdq, (1.36, 2.2), (1.48, 1.22), (2.25, 0.62), (3.7, 0.62), (5.6, 1.15), (8.3, 1.55))
  cable(chum, (1.46, 2.2), (1.6, 1.0), (2.3, 0.74), (3.6, 0.95), (5.4, 2.55), (7.2, 4.6), (8.25, 5.1), (8.6, 4.7))
  content((2.9, 0.24), lbl("curva de goteo", size: 6.3pt))
  // sensor de pH: bajo la superficie, lejos del núcleo
  for y in (2.08, 2.34) { line((7.4, y), (8.0, y), stroke: 1.2pt + luma(120)) }
  rect((6.6, 1.95), (7.4, 2.47), stroke: 0.6pt + ink, fill: luma(60))
  content((8.12, 2.34), anchor: "west", lbl([*pH*, en la capa exterior], size: 6.3pt))
  content((8.12, 2.06), anchor: "west", lbl("a 15–20 cm, menos de 60 °C", size: 5.8pt, fill: ink-soft))
  // temperatura: en el núcleo
  rect((8.3, 1.46), (9.9, 1.64), stroke: 0.6pt + ink, fill: luma(200))
  content((9.1, 1.15), lbl([*DS18B20*, en el núcleo], size: 6.3pt))
  content((9.1, 0.87), lbl("a 40 cm o más del borde", size: 5.8pt, fill: ink-soft))
  // humedad: horquilla vertical con el capuchón afuera
  for x in (8.44, 8.66) { rect((x, 2.8), (x + 0.1, 4.15), stroke: 0.5pt + ink, fill: rgb("#BFD8C4")) }
  rect((8.4, 4.15), (8.8, 4.7), stroke: 0.6pt + ink, fill: luma(225))
  hoja((8.86, 4.55), (9.3, 4.85))
  content((9.38, 4.9), anchor: "west", lbl([*Horquilla*, con el capuchón afuera], size: 6.3pt))
})

// ---------------------------------------------------------------------------
// Variante con batería: 2 × 18650 en paralelo -> protección 1S -> PTC -> JST de la TTGO
// ---------------------------------------------------------------------------
#let cbat = rgb("#C62828")
#let esquema_bateria() = canvas(length: 0.86cm, {
  import draw: *
  let wire(pts, c, w: 1.1pt) = line(..pts, stroke: w + c)
  let dot(p, c) = circle(p, radius: 0.065, fill: c, stroke: none)
  // celda: rectángulo con borne + a la derecha
  let celda(x, y, name) = {
    rect((x, y - 0.32), (x + 2.6, y + 0.32), stroke: 0.8pt + ink, fill: rgb("#D9EEDF"), radius: 0.12)
    rect((x + 2.6, y - 0.12), (x + 2.75, y + 0.12), stroke: 0.6pt + ink, fill: luma(200))
    content((x + 1.3, y), lbl([*#name* · 18650], size: 6.2pt))
    content((x + 2.45, y + 0.5), mono("+", size: 6pt))
    content((x + 0.15, y + 0.5), mono("−", size: 6pt))
  }
  celda(0.4, 3.2, "BT1")
  celda(0.4, 1.8, "BT2")
  content((0.1, 4.1), anchor: "west", lbl("Portapilas individuales, en PARALELO (+ con +, − con −)", size: 6pt, fill: ink-soft))
  // paralelo
  wire(((3.15, 3.2), (3.6, 3.2), (3.6, 1.8), (3.15, 1.8)), cbat); dot((3.6, 2.5), cbat)
  wire(((0.4, 3.2), (0.1, 3.2), (0.1, 1.8), (0.4, 1.8)), cgnd); dot((0.1, 1.8), cgnd)
  wire(((0.1, 1.8), (0.1, 0.85), (4.6, 0.85)), cgnd)
  // BMS
  rect((4.6, 0.3), (7.0, 3.0), stroke: 0.8pt + ink, fill: rgb("#DCE6F5"))
  content((5.8, 2.55), lbl([*Protección 1S*], size: 6.2pt))
  content((5.8, 2.2), lbl("DW01A + FS8205A", size: 5.2pt, fill: ink-soft))
  content((4.85, 1.75), mono("B+", size: 5.2pt)); content((4.85, 0.85), mono("B−", size: 5.2pt))
  content((6.75, 1.75), mono("P+", size: 5.2pt)); content((6.75, 0.85), mono("P−", size: 5.2pt))
  wire(((3.6, 2.5), (4.2, 2.5), (4.2, 1.75), (4.6, 1.75)), cbat)
  // PTC
  wire(((7.0, 1.75), (7.4, 1.75)), cbat)
  rect((7.4, 1.55), (8.2, 1.95), stroke: 0.8pt + ink, fill: white)
  content((7.8, 1.75), mono("PTC", size: 5pt))
  content((7.8, 2.2), lbl("1.1 A", size: 5.4pt, fill: ink-soft))
  wire(((8.2, 1.75), (9.2, 1.75)), cbat)
  wire(((7.0, 0.85), (9.2, 0.85)), cgnd)
  // JST
  rect((9.2, 0.55), (10.0, 2.05), stroke: 0.8pt + ink, fill: luma(235))
  content((9.6, 2.6), lbl([*JST PH 2.0*], size: 6pt)); content((9.6, 2.3), lbl("al zócalo P2", size: 5.6pt))
  content((9.6, 1.75), mono("+", size: 6pt)); content((9.6, 0.85), mono("−", size: 6pt))
  // TTGO
  rect((10.7, 0.0), (14.1, 3.6), stroke: 0.9pt + ink, fill: rgb("#F5F5F3"), radius: 0.12)
  content((12.4, 3.25), lbl([*TTGO T3 V1.6.1*], size: 6.4pt))
  line((10.0, 1.75), (10.7, 1.75), stroke: 1.1pt + cbat)
  line((10.0, 0.85), (10.7, 0.85), stroke: 1.1pt + cgnd)
  content((10.9, 1.75), anchor: "west", lbl("BAT (P2)", size: 5.6pt))
  content((10.9, 0.85), anchor: "west", lbl("GND", size: 5.6pt))
  content((12.4, 2.75), lbl("interruptor ON/OFF", size: 5.2pt, fill: ink-soft))
  content((12.4, 2.45), lbl("carga USB 500 mA", size: 5.2pt, fill: ink-soft))
  // Avisos
  content((0.1, -0.5), anchor: "west", lbl([*H1-5V sin conectar* · J2 (12 V) libre · sin reductor, D1 ni D2], size: 6pt, fill: rgb("#B42318")))
  content((0.1, -0.95), anchor: "west", lbl([*Antes de enchufar el JST*: el hilo negro del cable debe pitar con el pin GND de la TTGO; el rojo, no], size: 6pt, fill: rgb("#B42318")))
  content((0.1, -1.4), anchor: "west", lbl("La caja del emisor lleva tapones TPU en los pasos de pH y 12V", size: 6pt, fill: ink-soft))
})

// ---------------------------------------------------------------------------
// Distribución de la placa perforada de 24 × 10 agujeros. Los datos están en
// assets/placa_conexiones.json y placa_check.py comprueba que cumplan el esquema.
// ---------------------------------------------------------------------------
#let placa-datos = json("assets/placa_conexiones.json")
#let placa-conexiones(cara: "componentes") = {
  let d = placa-datos
  let atras = cara == "soldadura"
  let red-color = ("12V": c12v, "12V_ENT": rgb("#B45309"), "GND": cgnd, "SIG": cph.lighten(35%), "IO39": cph,
    "3V3": c3v, "IO4": cdq, "OUT+": c5v.lighten(30%), "5V": c5v, "IO12": csw, "IO36": chum)
  let e = 1.55 // escala sobre el tamaño real
  let paso = d.paso * e
  let (an, al) = (d.largo * e, d.ancho * e)
  let x0 = (an - (d.columnas - 1) * paso) / 2
  let y0 = (al - (d.filas - 1) * paso) / 2
  let letras = "ABCDEFGHIJ"
  canvas(length: 1mm, {
    import draw: *
    // Posición de un agujero; por la cara de soldadura la placa se ve volteada de izquierda a derecha
    let xy(h) = {
      let f = letras.position(h.first())
      let c = int(h.slice(1)) - 1
      let x = x0 + c * paso
      (if atras { an - x } else { x }, al - y0 - f * paso)
    }
    let etq(p, body, size: 5.4pt, fill: ink, anchor: "center", weight: "bold") = content(p, anchor: anchor, lbl(body, size: size, fill: fill, weight: weight))
    rect((0, 0), (an, al), radius: 1.6, stroke: 0.9pt + ink, fill: rgb("#F4F7F3"))
    for cx in (2 * e, an - 2 * e) { for cy in (2 * e, al - 2 * e) { circle((cx, cy), radius: 1 * e, stroke: 0.7pt + ink, fill: white) } }
    for f in range(d.filas) {
      let h = letras.at(f) + "1"
      etq((-2.4, xy(h).at(1)), letras.at(f), size: 5.6pt, fill: ink-soft, weight: "regular")
      for c in range(d.columnas) { circle(xy(letras.at(f) + str(c + 1)), radius: 0.62, stroke: 0.35pt + luma(150), fill: white) }
    }
    for c in range(d.columnas) { etq((xy("A" + str(c + 1)).at(0), -2.0), str(c + 1), size: 5pt, fill: ink-soft, weight: "regular") }

    if atras {
      for p in d.pistas { line(..p.puntos.map(xy), stroke: (paint: red-color.at(p.red), thickness: 2.4pt, cap: "round", join: "round")) }
      let marca(h, r) = circle(xy(h), radius: 1.05, fill: red-color.at(r), stroke: 0.4pt + white)
      for g in d.borneras + d.pines { for p in g.pines { marca(p.at(0), p.at(2)) } }
      for q in d.componentes { marca(..q.a); marca(..q.k) }
      for h in d.hilos { marca(h.at(0), h.at(2)) }
      for g in d.borneras {
        let (a, b) = (xy(g.pines.first().at(0)), xy(g.pines.last().at(0)))
        etq(((a.at(0) + b.at(0)) / 2, -5.0), g.ref + " · " + g.titulo, size: 6.4pt)
      }
      let h1 = d.pines.at(0)
      for p in h1.pines { etq((-5.2, xy(p.at(0)).at(1)), p.at(1), anchor: "east", fill: red-color.at(p.at(2))) }
      let a = xy("C18"); etq((a.at(0) + 1.5, a.at(1)), "H2", anchor: "west", size: 6pt)
    } else {
      // borneras
      for g in d.borneras {
        let P = g.pines.map(p => xy(p.at(0)))
        rect((P.first().at(0) - paso, P.first().at(1) - 3.8 * e), (P.last().at(0) + paso, P.first().at(1) + 3.8 * e), stroke: 0.8pt + ink, fill: rgb("#CFE5D7"))
        for (i, p) in g.pines.enumerate() {
          circle(P.at(i), radius: 1.7 * e, stroke: 0.6pt + ink, fill: white)
          etq((P.at(i).at(0), P.at(i).at(1) - 0.02), text(fill: red-color.at(p.at(2)))[#p.at(1).replace("-", "−")], size: 5pt)
        }
        etq(((P.first().at(0) + P.last().at(0)) / 2, -5.0), g.ref + " · " + g.titulo, size: 6.4pt)
      }
      // pines
      for g in d.pines {
        for p in g.pines {
          let (x, y) = xy(p.at(0))
          rect((x - paso / 2, y - paso / 2), (x + paso / 2, y + paso / 2), stroke: 0.6pt + ink, fill: rgb("#DEDEDA"))
          rect((x - 0.6, y - 0.6), (x + 0.6, y + 0.6), stroke: none, fill: red-color.at(p.at(2)))
          if g.ref == "H1" { etq((an + 1.6, y), p.at(1), anchor: "west", fill: red-color.at(p.at(2)), size: 6pt) }
          else { rect((x - paso / 2, y - paso * 1.3), (x + paso / 2, y - paso * 0.62), stroke: none, fill: rgb("#F4F7F3")); etq((x, y - paso * 0.95), p.at(1), fill: red-color.at(p.at(2)), size: 4.6pt) }
        }
      }
      let (hx, hy) = xy("A24"); etq((an + 1.6, al + 2.2), "H1 · TTGO", anchor: "west", size: 6.4pt)
      let (qx, qy) = xy("C20"); rect((qx - 6, qy + paso * 0.62), (qx + 6, qy + paso * 1.38), stroke: none, fill: rgb("#F4F7F3")); etq((qx, qy + paso * 1.0), "H2 · YL-38", size: 6pt)
      // diodos, resistencias y puente
      for q in d.componentes {
        let (a, b) = (xy(q.a.at(0)), xy(q.k.at(0)))
        let horiz = calc.abs(a.at(1) - b.at(1)) < 0.01
        let m = ((a.at(0) + b.at(0)) / 2, (a.at(1) + b.at(1)) / 2)
        if q.tipo == "puente" {
          line(a, b, stroke: (paint: cgnd, thickness: 1.8pt, cap: "round"))
        } else {
          line(a, b, stroke: 1pt + luma(110))
          let (l, w) = if q.tipo == "diodo" { (2.7 * e, 1.35 * e) } else { (3.2 * e, 1.15 * e) }
          let caja(u0, u1, fill) = if horiz { rect((m.at(0) + u0, m.at(1) - w), (m.at(0) + u1, m.at(1) + w), stroke: 0.7pt + ink, fill: fill) } else { rect((m.at(0) - w, m.at(1) + u0), (m.at(0) + w, m.at(1) + u1), stroke: 0.7pt + ink, fill: fill) }
          caja(-l, l, if q.tipo == "diodo" { rgb("#3A3F3C") } else { rgb("#EADFC4") })
          if q.tipo == "diodo" { // la banda va del lado del cátodo
            let s = if horiz { if b.at(0) > a.at(0) { 1 } else { -1 } } else { if b.at(1) > a.at(1) { 1 } else { -1 } }
            let (u, v) = (s * l * 0.55, s * l * 0.82)
            caja(calc.min(u, v), calc.max(u, v), rgb("#E4E6E4"))
          }
          let col = if q.tipo == "diodo" { white } else { ink }
          let desp = if q.tipo == "diodo" { let s = if horiz { if b.at(0) > a.at(0) { 1 } else { -1 } } else { if b.at(1) > a.at(1) { 1 } else { -1 } }; -s * l * 0.25 } else { 0 }
          content(if horiz { (m.at(0) + desp, m.at(1)) } else { (m.at(0), m.at(1) + desp) }, angle: if horiz { 0deg } else { 90deg }, lbl(q.ref, size: 5.6pt, weight: "bold", fill: col))
        }
        for h in (q.a, q.k) { circle(xy(h.at(0)), radius: 0.8, fill: red-color.at(h.at(1)), stroke: 0.4pt + white) }
      }
      // hilos hacia el reductor
      for h in d.hilos {
        let (x, y) = xy(h.at(0))
        line((x, y), (x, al + 2.2), stroke: 1.3pt + red-color.at(h.at(2)))
        circle((x, y), radius: 0.85, fill: red-color.at(h.at(2)), stroke: 0.4pt + white)
        etq((x, al + 3.7), h.at(1).replace("-", "−"), size: 5.2pt, fill: red-color.at(h.at(2)))
      }
      etq(((xy("A2").at(0) + xy("A8").at(0)) / 2, al + 6.4), "al reductor", size: 6pt)
    }
  })
}
