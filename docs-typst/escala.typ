// Dibujos a escala 1:1 (1 unidad = 1 mm en papel si se imprime al 100 %).
#import "@preview/cetz:0.4.2": canvas, draw
#import "guia.typ": ink, ink-soft, rule-color, sans, mono

#let steel = rgb("#A9AEB3")
#let steel-dark = rgb("#6E757C")
#let t(x, size: 6.5pt, fill: ink, weight: "regular", font: sans) = text(font: font, size: size, fill: fill, weight: weight)[#x]

// Tornillo de cabeza redonda (ISO 7045) visto de lado, cabeza a la izquierda.
#let tornillo(d, L, dk: none, kh: none, pitch: none) = {
  let dk = if dk == none { d * 1.87 } else { dk }
  let kh = if kh == none { d * 0.8 } else { kh }
  let pitch = if pitch == none { if d >= 3 { 0.5 } else { 0.4 } } else { pitch }
  canvas(length: 1mm, {
    import draw: *
    // cabeza
    rect((-kh, -dk / 2), (0, dk / 2), radius: (west: kh * 0.55), fill: steel, stroke: 0.4pt + steel-dark)
    line((-kh * 0.45, -dk * 0.18), (-kh * 0.45, dk * 0.18), stroke: 0.5pt + steel-dark)
    // vástago con rosca
    rect((0, -d / 2), (L, d / 2), fill: steel.lighten(25%), stroke: 0.4pt + steel-dark)
    let n = calc.floor((L - 0.6) / pitch)
    for i in range(1, n + 1) {
      let x = i * pitch
      line((x - pitch * 0.5, -d / 2), (x, d / 2), stroke: 0.18pt + steel-dark)
    }
    // cota
    let y = -dk / 2 - 2.2
    line((0, y), (L, y), stroke: 0.35pt + ink, mark: (start: "|", end: "|", scale: 0.4))
    content((L / 2, y - 1.9), t(str(L), size: 5.6pt, font: mono))
  })
}

// Barra de control de escala: 50 mm en tramos de 5 mm
#let barra-control() = canvas(length: 1mm, {
  import draw: *
  for i in range(10) {
    rect((i * 5, 0), ((i + 1) * 5, 1.8), fill: if calc.even(i) { ink } else { white }, stroke: 0.35pt + ink)
  }
  for i in range(6) {
    line((i * 10, 0), (i * 10, -1.0), stroke: 0.35pt + ink)
    content((i * 10, -2.6), t(str(i * 10), size: 5.4pt, font: mono))
  }
  content((52, 0.9), anchor: "west", t("CONTROL DE ESCALA · 50 mm", size: 5.6pt, fill: ink-soft, font: mono))
})

// Círculo de rosca de un prensaestopas, para comparar la pieza real
#let rosca(d, label) = canvas(length: 1mm, {
  import draw: *
  circle((0, 0), radius: d / 2, stroke: 0.5pt + ink, fill: rgb("#F1F2F0"))
  line((-d / 2 - 1.5, 0), (d / 2 + 1.5, 0), stroke: 0.25pt + ink-soft)
  line((0, -d / 2 - 1.5), (0, d / 2 + 1.5), stroke: 0.25pt + ink-soft)
  content((0, -d / 2 - 3.6), t(label, size: 6pt, font: mono))
})

// ---------------------------------------------------------------------------
// Plantillas
// ---------------------------------------------------------------------------
#let esquinas(x0, y0, x1, y1, s: 3) = {
  import draw: *
  for (x, y, dx, dy) in ((x0, y0, -1, -1), (x1, y0, 1, -1), (x0, y1, -1, 1), (x1, y1, 1, 1)) {
    line((x + dx * 1, y), (x + dx * (1 + s), y), stroke: 0.35pt + ink)
    line((x, y + dy * 1), (x, y + dy * (1 + s)), stroke: 0.35pt + ink)
  }
}

#let cota-h(x0, x1, y, txt) = {
  import draw: *
  line((x0, y), (x1, y), stroke: 0.3pt + ink-soft, mark: (start: "|", end: "|", scale: 0.4))
  content(((x0 + x1) / 2, y - 2.2), t(txt, size: 5.6pt, font: mono, fill: ink-soft))
}
#let cota-v(x, y0, y1, txt) = {
  import draw: *
  line((x, y0), (x, y1), stroke: 0.3pt + ink-soft, mark: (start: "|", end: "|", scale: 0.4))
  content((x + 1.6, (y0 + y1) / 2), anchor: "west", t(txt, size: 5.6pt, font: mono, fill: ink-soft))
}

// Ventana de acrílico 30 × 19 mm (plantilla de corte)
#let plantilla-acrilico() = canvas(length: 1mm, {
  import draw: *
  rect((0, 0), (30, 19), stroke: (paint: ink, thickness: 0.5pt, dash: "dashed"), fill: rgb("#EAF3F8"))
  esquinas(0, 0, 30, 19)
  content((15, 9.5), t("cortar por la línea", size: 5.6pt, fill: ink-soft))
  cota-h(0, 30, -4, "30")
  cota-v(33.5, 0, 19, "19")
})

// Placa perforada 70 × 30 con los 4 agujeros que esperan los separadores
#let plantilla-perfboard(holes) = canvas(length: 1mm, {
  import draw: *
  rect((0, 0), (70, 30), stroke: 0.5pt + ink, fill: rgb("#EEF5EF"))
  for (dx, dy) in holes {
    let (x, y) = (35 + dx, 15 + dy)
    circle((x, y), radius: 1.0, stroke: 0.5pt + ink, fill: white)
    line((x - 2.2, y), (x + 2.2, y), stroke: 0.2pt + ink-soft)
    line((x, y - 2.2), (x, y + 2.2), stroke: 0.2pt + ink-soft)
  }
  cota-h(0, 70, -4, "70")
  cota-v(73.5, 0, 30, "30")
  cota-h(2, 68, 34, "66 entre centros")
})

// TTGO LoRa32 V2.1_1.6 vista por detrás, para comprobar la placa
#let plantilla-ttgo() = canvas(length: 1mm, {
  import draw: *
  let L = 64.47
  let W = 27.13
  rect((0, 0), (L, W), stroke: 0.5pt + ink, fill: rgb("#ECEDEE"), radius: 1.2)
  // agujeros de montaje: a 2.56 mm del extremo opuesto al USB, a 3.44 y 25.59 mm del borde del SMA
  for y in (3.44, 25.59) {
    circle((L - 2.56, W - y), radius: 1.0, stroke: 0.5pt + ink, fill: white)
  }
  // cabeceras: 13 pines a 2.54 mm, entre y_s = -4.7 y 25.8 mm (desde el centro)
  for row in (2.01, W - 2.26) {
    for i in range(13) {
      circle((L / 2 - 4.7 + i * 2.54, row), radius: 0.45, stroke: 0.3pt + ink-soft)
    }
  }
  // SMA (borde superior en esta vista) y micro-USB (extremo izquierdo)
  rect((L / 2 - 17.73 - 3.2, W), (L / 2 - 17.73 + 3.2, W + 6.47), stroke: 0.4pt + ink, fill: rgb("#E8D9A8"))
  content((L / 2 - 17.73, W + 8.4), t("SMA", size: 5.4pt, font: mono))
  rect((-1.0, W / 2 - 10.55), (5.5, W / 2 - 2.65), stroke: 0.4pt + ink, fill: white)
  content((2.3, W / 2 - 6.6), t("USB", size: 5.0pt, font: mono))
  cota-h(0, L, -4, "64.5")
  cota-v(L + 3.5, 0, W, "27.1")
  content((L - 2.56, W / 2), t("Ø2", size: 5.4pt, font: mono, fill: ink-soft))
})

// Comparador YL-38 (LM393) y reductor LM2596, contornos de referencia
#let plantilla-modulo(L, W, hole: none, label: "") = canvas(length: 1mm, {
  import draw: *
  rect((0, 0), (L, W), stroke: 0.5pt + ink, fill: rgb("#E9EEF6"))
  if hole != none {
    let (hx, hy, hd) = hole
    circle((hx, hy), radius: hd / 2, stroke: 0.5pt + ink, fill: white)
  }
  content((L / 2, W / 2), t(label, size: 5.8pt, fill: ink-soft))
  cota-h(0, L, -4, str(L))
  cota-v(L + 3.5, 0, W, str(W))
})
