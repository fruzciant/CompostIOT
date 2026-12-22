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
// Esquema de la placa de conexiones 7×3 cm
// ---------------------------------------------------------------------------
#let esquema() = canvas(length: 1cm, {
  import draw: *
  let wire(pts, c) = line(..pts, stroke: 1.1pt + c)
  let dot(p, c) = circle(p, radius: 0.065, fill: c, stroke: none)
  let resv(x, ytop, ybot, name, val, side: "east") = {
    let m = (ytop + ybot) / 2
    line((x, ytop), (x, m + 0.36), stroke: 0.9pt + ink)
    rect((x - 0.13, m - 0.36), (x + 0.13, m + 0.36), stroke: 0.8pt + ink, fill: white)
    line((x, m - 0.36), (x, ybot), stroke: 0.9pt + ink)
    let dx = if side == "east" { 0.2 } else { -0.2 }
    content((x + dx, m), anchor: if side == "east" { "west" } else { "east" }, lbl([*#name* #val], size: 6pt))
  }
  let resh(x0, x1, y, name, val) = {
    let m = (x0 + x1) / 2
    line((x0, y), (m - 0.36, y), stroke: 0.9pt + ink)
    rect((m - 0.36, y - 0.13), (m + 0.36, y + 0.13), stroke: 0.8pt + ink, fill: white)
    line((m + 0.36, y), (x1, y), stroke: 0.9pt + ink)
    content((m, y + 0.32), lbl([*#name* #val], size: 6pt))
  }
  let term(x, y, title, pins, fill: rgb("#DDEFE3")) = {
    let w = pins.len() * 0.55
    rect((x, y), (x + w, y + 0.62), stroke: 0.8pt + ink, fill: fill)
    content((x + w / 2, y - 0.3), lbl(title, size: 6.2pt, weight: "bold"))
    for (i, p) in pins.enumerate() {
      content((x + 0.275 + i * 0.55, y + 0.31), mono(p, size: 5.2pt))
    }
  }
  let px(x0, i) = x0 + 0.275 + i * 0.55
  // rieles
  let y12 = 5.6
  let y5 = 5.0
  let y3 = 4.4
  let yg = 0.0
  let xe = 12.3
  wire(((0.1, y12), (xe - 0.6, y12)), c12v)
  wire(((0.1, y5), (xe, y5)), c5v)
  wire(((0.1, y3), (xe - 0.15, y3)), c3v)
  wire(((0.1, yg), (xe + 0.3, yg)), cgnd)
  content((-0.05, y12), anchor: "east", lbl("12V", fill: c12v, weight: "bold"))
  content((-0.05, y5), anchor: "east", lbl("5V", fill: c5v, weight: "bold"))
  content((-0.05, y3), anchor: "east", lbl("3V3", fill: c3v, weight: "bold"))
  content((-0.05, yg), anchor: "east", lbl("GND", weight: "bold"))

  let yt = 1.6   // fila de borneras
  let ytt = yt + 0.62
  // J1 · sensor de pH CWT (4 hilos)
  let x1 = 0.3
  term(x1, yt, "J1 · pH", ("+V", "GND", "SIG", "SIG−"))
  wire(((px(x1, 0), ytt), (px(x1, 0), y12)), c12v); dot((px(x1, 0), y12), c12v)
  wire(((px(x1, 1), yt), (px(x1, 1), yg)), cgnd); dot((px(x1, 1), yg), cgnd)
  wire(((px(x1, 3), yt), (px(x1, 3), yg)), cgnd); dot((px(x1, 3), yg), cgnd)
  // J2 · entrada 12 V
  let x2 = 2.85
  term(x2, yt, "J2 · 12 V", ("+", "−"))
  wire(((px(x2, 0), ytt), (px(x2, 0), 2.85)), c12v)
  // D2 contra polaridad invertida: ánodo en J2 +, banda hacia el riel
  let xd = px(x2, 0)
  line((xd - 0.17, 2.85), (xd + 0.17, 2.85), (xd, 3.13), close: true, stroke: 0.8pt + ink, fill: white)
  line((xd - 0.17, 3.15), (xd + 0.17, 3.15), stroke: 1pt + ink)
  content((xd + 0.25, 3.0), anchor: "west", lbl([*D2* 1N5819], size: 5.6pt))
  wire(((xd, 3.15), (xd, y12)), c12v); dot((xd, y12), c12v)
  wire(((px(x2, 1), yt), (px(x2, 1), yg)), cgnd); dot((px(x2, 1), yg), cgnd)
  // J3 · DS18B20
  let x3 = 4.3
  term(x3, yt, "J3 · Temp.", ("VDD", "DQ", "GND"))
  wire(((px(x3, 0), ytt), (px(x3, 0), y3)), c3v); dot((px(x3, 0), y3), c3v)
  wire(((px(x3, 2), yt), (px(x3, 2), yg)), cgnd); dot((px(x3, 2), yg), cgnd)

  // H1 hacia la TTGO
  let hx = 12.6
  let pins = (("5V", 4.7, c5v), ("3V3", 4.2, c3v), ("IO39", 3.75, cph), ("IO36", 3.2, chum),
    ("IO12", 2.65, csw), ("IO4", 2.1, cdq), ("GND", 0.7, cgnd))
  rect((hx, 0.4), (hx + 0.75, 5.0), stroke: 0.8pt + ink, fill: rgb("#E9E9E6"))
  content((hx + 0.37, 5.25), lbl("H1 → TTGO", size: 6.2pt, weight: "bold"))
  for (nm, y, c) in pins {
    circle((hx + 0.16, y), radius: 0.07, fill: c, stroke: none)
    content((hx + 0.29, y), anchor: "west", mono(nm, size: 5pt))
  }
  wire(((xe, y5), (xe, 4.7), (hx + 0.16, 4.7)), c5v); dot((xe, y5), c5v)
  wire(((xe - 0.15, y3), (xe - 0.15, 4.2), (hx + 0.16, 4.2)), c3v); dot((xe - 0.15, y3), c3v)
  wire(((xe + 0.3, yg), (xe + 0.3, 0.7), (hx + 0.16, 0.7)), cgnd); dot((xe + 0.3, yg), cgnd)

  // pH: SIG -> R2 10k -> nodo -> IO39 ; nodo -> R3 15k -> GND
  wire(((px(x1, 2), ytt), (px(x1, 2), 3.75), (9.9, 3.75)), cph)
  resh(9.9, 10.95, 3.75, "R2", "10 kΩ")
  wire(((10.95, 3.75), (hx + 0.16, 3.75)), cph)
  dot((11.3, 3.75), cph)
  wire(((11.3, 3.75), (11.3, 1.45)), cph)
  resv(11.3, 1.45, yg, "R3", "15 kΩ")
  dot((11.3, yg), cgnd)

  // DS18B20: DQ con R1 4.7k a 3V3 -> IO4
  wire(((px(x3, 1), ytt), (px(x3, 1), 2.9), (11.9, 2.9), (11.9, 2.1), (hx + 0.16, 2.1)), cdq)
  resv(6.3, y3, 2.9, "R1", "4.7 kΩ")
  dot((6.3, y3), c3v); dot((6.3, 2.9), cdq)

  // Reductor 12 -> 5 V con diodo D1
  rect((6.95, 0.35), (8.75, 1.45), stroke: 0.8pt + ink, fill: rgb("#DCE6F5"))
  content((7.85, 1.05), lbl("Reductor", size: 6pt, weight: "bold"))
  content((7.85, 0.68), lbl("ajustar a 5.2 V", size: 5.4pt, fill: ink-soft))
  content((7.12, 1.62), mono("IN+", size: 4.8pt)); content((8.55, 1.62), mono("OUT+", size: 4.8pt))
  wire(((7.15, 1.45), (7.15, y12)), c12v); dot((7.15, y12), c12v)
  wire(((7.15, 0.35), (7.15, yg)), cgnd); dot((7.15, yg), cgnd)
  wire(((8.55, 0.35), (8.55, yg)), cgnd); dot((8.55, yg), cgnd)
  wire(((8.55, 1.45), (8.55, 3.22)), c5v)
  // diodo Schottky (triángulo + barra), ánodo abajo
  line((8.38, 3.22), (8.72, 3.22), (8.55, 3.5), close: true, stroke: 0.8pt + ink, fill: white)
  line((8.38, 3.52), (8.72, 3.52), stroke: 1pt + ink)
  content((8.8, 3.37), anchor: "west", lbl([*D1* 1N5819], size: 5.6pt))
  wire(((8.55, 3.52), (8.55, y5)), c5v); dot((8.55, y5), c5v)

  // H2 hacia el comparador LM393 del higrómetro
  let x4 = 9.25
  term(x4, 0.35, "", ("VCC", "GND", "AO"), fill: rgb("#E9E9E6"))
  content((x4 + 0.82, 1.2), lbl("H2 → LM393", size: 6.2pt, weight: "bold"))
  wire(((px(x4, 1), 0.35), (px(x4, 1), yg)), cgnd); dot((px(x4, 1), yg), cgnd)
  wire(((px(x4, 0), 0.97), (px(x4, 0), 2.65), (hx + 0.16, 2.65)), csw)
  wire(((px(x4, 2), 0.97), (px(x4, 2), 3.2), (hx + 0.16, 3.2)), chum)
})

// ---------------------------------------------------------------------------
// Instalación en campo (vista lateral, sin escala)
// ---------------------------------------------------------------------------
#let instalacion() = canvas(length: 1cm, {
  import draw: *
  // suelo
  line((-0.5, 0), (13.5, 0), stroke: 1pt + ink)
  for i in range(0, 28) {
    line((-0.4 + i * 0.5, 0), (-0.65 + i * 0.5, -0.25), stroke: 0.5pt + ink-soft)
  }
  // pila de compost
  bezier((5.2, 0), (13.2, 0), (7.2, 5.6), (11.4, 5.6), stroke: 1pt + ink, fill: rgb("#EFE8DA"))
  content((9.3, 3.15), lbl("pila de compost", size: 7pt, fill: ink-soft))
  // estaca
  rect((0.8, -0.9), (1.15, 6.2), stroke: 0.8pt + ink, fill: rgb("#E6D7BF"))
  // caja (vista lateral): frente a la derecha
  rect((1.15, 2.2), (1.75, 5.2), stroke: 1pt + ink, fill: rgb("#DCE8E0"))
  line((1.15, 5.2), (2.25, 5.2), stroke: 1.6pt + ink)
  content((2.35, 5.5), anchor: "west", lbl("alero", size: 6.5pt))
  // antena hacia abajo
  rect((1.38, 1.15), (1.55, 2.2), stroke: 0.6pt + ink, fill: ink)
  line((1.55, 1.5), (2.3, 3.2), stroke: 0.4pt + ink-soft)
  content((2.35, 3.3), anchor: "west", lbl("antena 433 MHz hacia abajo", size: 6.5pt))
  // cota altura
  line((0.3, 0), (0.3, 2.2), stroke: 0.5pt + ink-soft, mark: (start: ">", end: ">"))
  content((0.2, 1.1), anchor: "east", lbl("40–60 cm", size: 6.5pt))
  // cables con curva de goteo
  let cab(y_end, x_end, c) = {
    bezier((1.6, 2.2), (x_end, y_end), (1.7, 0.6), (3.2, 0.25), stroke: 1pt + c)
  }
  bezier((1.62, 2.2), (4.6, 0.9), (1.6, 0.55), (3.0, 0.55), stroke: 1.1pt + cgnd)
  content((2.55, 0.32), lbl("curva de goteo", size: 6.3pt))
  // sondas dentro de la pila
  bezier((4.6, 0.9), (7.6, 1.6), (5.6, 1.0), (6.6, 1.6), stroke: 1pt + cdq)
  rect((7.6, 1.5), (9.3, 1.7), stroke: 0.6pt + ink, fill: luma(200))
  content((8.45, 2.25), lbl("DS18B20 en el núcleo", size: 6.3pt))
  content((8.45, 1.97), lbl("≥ 40 cm desde el borde", size: 5.8pt, fill: ink-soft))
  bezier((4.6, 0.9), (6.55, 3.65), (5.2, 2.6), (6.0, 3.65), stroke: 1pt + chum)
  rect((6.55, 2.0), (6.75, 3.65), stroke: 0.6pt + ink, fill: rgb("#BFD8C4"))
  rect((6.5, 3.65), (6.8, 4.15), stroke: 0.6pt + ink, fill: luma(225))
  line((6.8, 4.1), (7.0, 4.75), stroke: 0.4pt + ink-soft)
  content((7.05, 4.85), anchor: "west", lbl("horquilla: capuchón fuera del compost", size: 6.3pt))
  // sonda de pH en la capa exterior (ladera derecha)
  bezier((4.6, 0.9), (11.0, 2.6), (7.0, 0.4), (10.2, 1.2), stroke: 1pt + cph)
  rect((10.85, 2.6), (11.75, 3.3), stroke: 0.6pt + ink, fill: luma(60))
  line((11.15, 2.6), (11.15, 1.75), stroke: 1pt + luma(120))
  line((11.45, 2.6), (11.45, 1.75), stroke: 1pt + luma(120))
  content((11.95, 3.5), anchor: "west", lbl("pH: capa exterior,", size: 6.3pt))
  content((11.95, 3.15), anchor: "west", lbl("15–20 cm, < 60 °C", size: 5.8pt, fill: ink-soft))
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
  wire(((0.4, 3.2), (0.1, 3.2), (0.1, 1.8), (0.4, 1.8)), cgnd)
  wire(((0.1, 1.8), (0.1, 0.6), (4.6, 0.6)), cgnd)
  // BMS
  rect((4.6, 0.3), (7.0, 3.0), stroke: 0.8pt + ink, fill: rgb("#DCE6F5"))
  content((5.8, 2.55), lbl([*Protección 1S*], size: 6.2pt))
  content((5.8, 2.2), lbl("DW01A + FS8205A", size: 5.2pt, fill: ink-soft))
  content((4.85, 1.75), mono("B+", size: 5.2pt)); content((4.85, 0.85), mono("B−", size: 5.2pt))
  content((6.75, 1.75), mono("P+", size: 5.2pt)); content((6.75, 0.85), mono("P−", size: 5.2pt))
  wire(((3.6, 2.5), (4.2, 2.5), (4.2, 1.75), (4.6, 1.75)), cbat)
  wire(((4.6, 0.6), (4.6, 0.85)), cgnd)
  // PTC
  wire(((7.0, 1.75), (7.4, 1.75)), cbat)
  rect((7.4, 1.55), (8.2, 1.95), stroke: 0.8pt + ink, fill: white)
  content((7.8, 1.75), mono("PTC", size: 5pt))
  content((7.8, 2.2), lbl("1.1 A", size: 5.4pt, fill: ink-soft))
  wire(((8.2, 1.75), (9.2, 1.75)), cbat)
  wire(((7.0, 0.85), (9.2, 0.85)), cgnd)
  // JST
  rect((9.2, 0.55), (10.0, 2.05), stroke: 0.8pt + ink, fill: luma(235))
  content((9.6, 2.35), lbl([*JST PH 2.0*], size: 6pt))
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
  content((0.1, -0.95), anchor: "west", lbl("La caja del emisor lleva tapones TPU en los pasos de pH y 12V", size: 6pt, fill: ink-soft))
})
